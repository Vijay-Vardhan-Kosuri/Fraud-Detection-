import io
import math
from decimal import Decimal, InvalidOperation
from pathlib import Path

import numpy as np
import pandas as pd
from django.db import transaction as db_transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from apps.detection.ml_engine import score_transaction
from apps.notifications.utils import create_notification
from apps.transactions.models import BankAccount, Customer, Transaction, TransactionImport

REQUIRED_FIELDS = ["transaction_id", "customer_id", "amount", "timestamp"]

DEFAULT_COLUMN_ALIASES = {
    "transaction_id": ["transaction_id", "tx_id", "txn_id", "id", "reference_id"],
    "customer_id": ["customer_id", "cust_id", "account_holder", "user_id"],
    "amount": ["amount", "tx_amount", "transaction_amount", "value"],
    "currency": ["currency", "ccy"],
    "timestamp": ["timestamp", "tx_time", "created_at", "date", "transaction_date"],
    "transaction_type": ["transaction_type", "type", "tx_type"],
    "payment_method": ["payment_method", "method", "channel"],
    "merchant_category": ["merchant_category", "mcc", "category"],
    "merchant_name": ["merchant_name", "merchant"],
    "origin_location": ["origin_location", "location", "city", "origin"],
    "destination_location": ["destination_location", "dest_location", "destination"],
    "device_id": ["device_id", "device"],
    "ip_address": ["ip_address", "ip"],
    "account_age_days": ["account_age_days", "account_age"],
    "customer_historical_avg": ["customer_historical_avg", "historical_avg", "avg_spending"],
    "status": ["status", "tx_status"],
    "is_failed_attempt": ["is_failed_attempt", "failed_attempt"],
    "ground_truth_label": ["ground_truth_label", "is_fraud", "fraud_label", "label"],
}


def sanitize_cell_text(val) -> str:
    if val is None or (isinstance(val, float) and math.isnan(val)):
        return ""
    s = str(val).strip()
    if s.startswith(("=", "+", "-", "@", "\t", "\r")):
        s = "'" + s
    return s[:250]


def read_tabular_upload(uploaded_file) -> tuple[pd.DataFrame, str]:
    ext = Path(uploaded_file.name).suffix.lower()
    if ext not in (".csv", ".xlsx", ".xls"):
        raise ValueError("Unsupported file format. Only CSV (.csv) and Excel (.xlsx, .xls) files are allowed.")

    content = uploaded_file.read()
    uploaded_file.seek(0)
    if len(content) > 25 * 1024 * 1024:
        raise ValueError("File exceeds maximum allowed size of 25 MB.")

    if ext == ".csv":
        df = pd.read_csv(io.BytesIO(content))
        fmt = "CSV"
    else:
        df = pd.read_excel(io.BytesIO(content))
        fmt = "EXCEL"

    df.columns = [str(c).strip() for c in df.columns]
    return df, fmt


def infer_column_mapping(columns: list[str]) -> dict:
    lower_map = {c.lower().strip(): c for c in columns}
    mapping = {}
    for target_field, aliases in DEFAULT_COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in lower_map:
                mapping[target_field] = lower_map[alias]
                break
    return mapping


def preview_upload_dataset(uploaded_file) -> dict:
    df, fmt = read_tabular_upload(uploaded_file)
    columns = list(df.columns)
    suggested_mapping = infer_column_mapping(columns)
    missing_values = {col: int(df[col].isna().sum()) for col in columns if int(df[col].isna().sum()) > 0}
    sample_rows = df.head(10).fillna("").to_dict(orient="records")
    # Convert any Timestamp objects to ISO strings for safe JSON
    clean_rows = []
    for row in sample_rows:
        clean_rows.append({k: (v.isoformat() if hasattr(v, "isoformat") else v) for k, v in row.items()})

    return {
        "file_name": uploaded_file.name,
        "file_format": fmt,
        "total_rows": int(len(df)),
        "columns": columns,
        "suggested_mapping": suggested_mapping,
        "missing_values": missing_values,
        "preview_rows": clean_rows,
    }


def recalculate_customer_baseline(customer: Customer):
    txs = list(
        Transaction.objects.filter(customer=customer)
        .exclude(status=Transaction.STATUS_FAILED)
        .order_by("timestamp")
    )
    if not txs:
        return
    amounts = [float(t.amount) for t in txs]
    locs = [t.origin_location for t in txs if t.origin_location]
    merchs = [t.merchant_category for t in txs if t.merchant_category]
    pms = [t.payment_method for t in txs if t.payment_method]
    devs = [t.device_id for t in txs if t.device_id]

    def top_items(seq, limit=5):
        counts = {}
        for item in seq:
            counts[item] = counts.get(item, 0) + 1
        return [k for k, _ in sorted(counts.items(), key=lambda x: x[1], reverse=True)[:limit]]

    customer.avg_transaction_amount = Decimal(f"{np.mean(amounts):.2f}")
    customer.max_transaction_amount = Decimal(f"{np.max(amounts):.2f}")
    customer.min_transaction_amount = Decimal(f"{np.min(amounts):.2f}")
    customer.std_transaction_amount = Decimal(f"{np.std(amounts):.2f}")
    customer.total_transactions = len(txs)
    customer.preferred_locations = top_items(locs)
    customer.preferred_merchants = top_items(merchs)
    customer.preferred_payment_methods = top_items(pms)
    customer.known_devices = top_items(devs, limit=6)

    max_risk = max((t.fraud_risk_score for t in txs), default=0.0)
    if customer.is_flagged or max_risk >= 80:
        customer.risk_tier = Customer.RISK_CRITICAL
    elif max_risk >= 60:
        customer.risk_tier = Customer.RISK_HIGH
    elif max_risk >= 30:
        customer.risk_tier = Customer.RISK_MEDIUM
    else:
        customer.risk_tier = Customer.RISK_LOW

    customer.save()


def import_transactions_dataset(
    *,
    uploaded_file,
    institution,
    uploaded_by,
    column_mapping: dict | None = None,
    run_detection: bool = True,
    is_synthetic: bool = False,
) -> TransactionImport:
    df, fmt = read_tabular_upload(uploaded_file)
    mapping = column_mapping or infer_column_mapping(list(df.columns))

    missing_required = [f for f in REQUIRED_FIELDS if f not in mapping or mapping[f] not in df.columns]
    if missing_required:
        raise ValueError(f"Missing required column mappings: {', '.join(missing_required)}")

    batch = TransactionImport.objects.create(
        institution=institution,
        uploaded_by=uploaded_by,
        file_name=uploaded_file.name[:255],
        file_format=fmt,
        total_rows=len(df),
        column_mapping=mapping,
        status=TransactionImport.STATUS_PROCESSING,
        is_synthetic=is_synthetic,
    )

    existing_tx_ids = set(
        Transaction.objects.filter(institution=institution).values_list("transaction_id", flat=True)
    )
    seen_in_file = set()
    validation_errors = []
    imported_count = 0
    duplicate_count = 0
    invalid_count = 0
    alerts_generated = 0
    touched_customers = set()

    def get_val(row, field, default=None):
        col = mapping.get(field)
        if not col or col not in row:
            return default
        val = row[col]
        if pd.isna(val):
            return default
        return val

    for idx, row in df.iterrows():
        row_num = int(idx) + 2
        tx_id_raw = get_val(row, "transaction_id")
        cust_id_raw = get_val(row, "customer_id")
        amt_raw = get_val(row, "amount")
        ts_raw = get_val(row, "timestamp")

        if not tx_id_raw or not cust_id_raw or amt_raw is None or ts_raw is None:
            invalid_count += 1
            validation_errors.append({"row": row_num, "error": "Missing required value (transaction_id, customer_id, amount, or timestamp)."})
            continue

        tx_id = sanitize_cell_text(tx_id_raw)
        cust_id = sanitize_cell_text(cust_id_raw)

        if tx_id in existing_tx_ids or tx_id in seen_in_file:
            duplicate_count += 1
            validation_errors.append({"row": row_num, "transaction_id": tx_id, "error": "Duplicate transaction_id."})
            continue

        try:
            amount = Decimal(str(amt_raw).replace(",", "").strip())
            if amount <= 0 or amount > Decimal("999999999.99"):
                raise ValueError("Amount out of valid range")
        except (InvalidOperation, ValueError):
            invalid_count += 1
            validation_errors.append({"row": row_num, "transaction_id": tx_id, "error": f"Invalid amount '{amt_raw}'."})
            continue

        parsed_ts = None
        if hasattr(ts_raw, "to_pydatetime"):
            parsed_ts = ts_raw.to_pydatetime()
        else:
            parsed_ts = parse_datetime(str(ts_raw).strip())
            if parsed_ts is None:
                try:
                    parsed_ts = pd.to_datetime(str(ts_raw)).to_pydatetime()
                except Exception:
                    parsed_ts = None
        if parsed_ts is None:
            invalid_count += 1
            validation_errors.append({"row": row_num, "transaction_id": tx_id, "error": f"Invalid timestamp '{ts_raw}'."})
            continue
        if timezone.is_naive(parsed_ts):
            parsed_ts = timezone.make_aware(parsed_ts, timezone.get_current_timezone())

        age_val = get_val(row, "account_age_days", 365)
        try:
            account_age_days = max(1, int(float(age_val)))
        except Exception:
            account_age_days = 365

        hist_avg_val = get_val(row, "customer_historical_avg", None)
        try:
            hist_avg = Decimal(str(round(float(hist_avg_val), 2))) if hist_avg_val is not None else None
        except Exception:
            hist_avg = None

        gt_raw = get_val(row, "ground_truth_label", None)
        ground_truth = None
        if gt_raw is not None and str(gt_raw).strip() != "":
            if str(gt_raw).strip().lower() in ("1", "true", "fraud", "yes"):
                ground_truth = 1
            elif str(gt_raw).strip().lower() in ("0", "false", "legit", "legitimate", "no"):
                ground_truth = 0

        is_failed = str(get_val(row, "is_failed_attempt", "false")).strip().lower() in ("1", "true", "yes")
        status_raw = str(get_val(row, "status", "COMPLETED")).strip().upper()
        if status_raw not in ("PENDING", "COMPLETED", "FAILED", "FLAGGED", "BLOCKED"):
            status_raw = "FAILED" if is_failed else "COMPLETED"

        origin_loc = sanitize_cell_text(get_val(row, "origin_location", "Mumbai, IN")) or "Mumbai, IN"
        dest_loc = sanitize_cell_text(get_val(row, "destination_location", ""))
        device_id = sanitize_cell_text(get_val(row, "device_id", ""))
        ip_raw = get_val(row, "ip_address", None)
        ip_address = str(ip_raw).strip() if ip_raw and str(ip_raw).count(".") == 3 else None

        customer, created_cust = Customer.objects.get_or_create(
            institution=institution,
            customer_id=cust_id,
            defaults={
                "full_name": f"Customer {cust_id}",
                "home_location": origin_loc,
                "account_age_days": account_age_days,
                "avg_transaction_amount": hist_avg or Decimal("0.00"),
                "is_synthetic": is_synthetic,
            },
        )
        BankAccount.objects.get_or_create(
            institution=institution,
            customer=customer,
            account_number_masked=f"XXXX-{cust_id[-4:].zfill(4)}",
            defaults={"currency": str(get_val(row, "currency", institution.default_currency))[:8]},
        )

        tx = Transaction.objects.create(
            institution=institution,
            customer=customer,
            import_batch=batch,
            transaction_id=tx_id,
            amount=amount,
            currency=str(get_val(row, "currency", institution.default_currency))[:8].upper(),
            timestamp=parsed_ts,
            transaction_type=sanitize_cell_text(get_val(row, "transaction_type", "ONLINE_TRANSFER")).upper() or "ONLINE_TRANSFER",
            payment_method=sanitize_cell_text(get_val(row, "payment_method", "NET_BANKING")).upper() or "NET_BANKING",
            merchant_category=sanitize_cell_text(get_val(row, "merchant_category", "RETAIL")).upper() or "RETAIL",
            merchant_name=sanitize_cell_text(get_val(row, "merchant_name", "")),
            origin_location=origin_loc,
            destination_location=dest_loc,
            device_id=device_id,
            ip_address=ip_address,
            account_age_days=account_age_days,
            customer_historical_avg=hist_avg if hist_avg is not None else customer.avg_transaction_amount,
            status=status_raw,
            is_failed_attempt=is_failed,
            ground_truth_label=ground_truth,
            is_synthetic=is_synthetic,
        )
        seen_in_file.add(tx_id)
        imported_count += 1
        touched_customers.add(customer.id)

        if run_detection:
            assessment = score_transaction(tx, create_alert_if_needed=True)
            if assessment.overall_score >= institution.risk_threshold_medium:
                alerts_generated += 1

    # Refresh baselines for touched customers
    for cust in Customer.objects.filter(id__in=touched_customers):
        recalculate_customer_baseline(cust)

    batch.imported_rows = imported_count
    batch.duplicate_rows = duplicate_count
    batch.invalid_rows = invalid_count
    batch.alerts_generated = alerts_generated
    batch.validation_errors = validation_errors[:100]
    batch.status = (
        TransactionImport.STATUS_COMPLETED
        if invalid_count == 0 and duplicate_count == 0
        else (TransactionImport.STATUS_PARTIAL if imported_count > 0 else TransactionImport.STATUS_FAILED)
    )
    batch.save()

    if uploaded_by:
        create_notification(
            recipient=uploaded_by,
            institution=institution,
            category="IMPORT_COMPLETED",
            title=f"Dataset Import Complete: {batch.file_name}",
            message=f"Imported {imported_count}/{batch.total_rows} records ({duplicate_count} duplicates, {invalid_count} invalid). Alerts generated: {alerts_generated}.",
            severity="WARNING" if alerts_generated > 0 else "INFO",
            link="/transactions",
        )
    return batch

# Import pipeline deduplicates transaction_id per institution and updates customer baselines
