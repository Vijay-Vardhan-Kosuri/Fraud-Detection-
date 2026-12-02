import csv
import random
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.accounts.models import Permission, Role, RolePermission, User, UserRole
from apps.audit.utils import record_audit_log
from apps.compliance.models import ComplianceReview
from apps.core.constants import (
    PERMISSIONS,
    ROLE_AUDITOR,
    ROLE_CHOICES,
    ROLE_COMPLIANCE_OFFICER,
    ROLE_DEFAULT_PERMISSIONS,
    ROLE_FRAUD_ANALYST,
    ROLE_INSTITUTION_ADMIN,
    ROLE_INVESTIGATION_OFFICER,
    ROLE_SUPER_ADMIN,
)
from apps.core.models import SystemSetting
from apps.detection.ml_engine import score_transaction, train_models
from apps.detection.models import FraudAlert, FraudDetectionRule, ModelConfiguration
from apps.institutions.models import Institution
from apps.investigations.models import Investigation, InvestigationHistory, InvestigationNote
from apps.transactions.models import BankAccount, Customer, Transaction
from apps.transactions.services import recalculate_customer_baseline


class Command(BaseCommand):
    help = "Seeds FraudGuard with RBAC roles, permissions, institutions, 6 role accounts, rules, ML configs, and synthetic demo dataset."

    def handle(self, *args, **options):
        self.stdout.write("Seeding FraudGuard RBAC permissions and roles...")
        perm_map = {}
        for codename, desc, cat in PERMISSIONS:
            perm, _ = Permission.objects.update_or_create(
                codename=codename,
                defaults={"description": desc, "category": cat},
            )
            perm_map[codename] = perm

        role_map = {}
        for code, name in ROLE_CHOICES:
            role, _ = Role.objects.update_or_create(
                code=code,
                defaults={"name": name, "description": f"Enterprise role: {name}", "is_system_role": True},
            )
            role_map[code] = role
            RolePermission.objects.filter(role=role).delete()
            for p_code in ROLE_DEFAULT_PERMISSIONS.get(code, []):
                if p_code in perm_map:
                    RolePermission.objects.create(role=role, permission=perm_map[p_code])

        self.stdout.write("Seeding institutions...")
        apex, _ = Institution.objects.update_or_create(
            code="APEXBANK",
            defaults={
                "name": "Apex Horizon Bank Ltd.",
                "institution_type": Institution.TYPE_BANK,
                "country": "India",
                "regulatory_license": "RBI-LIC-2024-8841",
                "contact_email": "compliance@apexbank.io",
                "contact_phone": "+91-22-4890-1100",
                "default_currency": "INR",
            },
        )
        finpulse, _ = Institution.objects.update_or_create(
            code="FINPULSE",
            defaults={
                "name": "FinPulse Payments & Fintech",
                "institution_type": Institution.TYPE_FINTECH,
                "country": "India",
                "regulatory_license": "PPI-FIN-2025-3310",
                "contact_email": "risk@finpulse.io",
                "contact_phone": "+91-80-4122-9000",
                "default_currency": "INR",
            },
        )

        self.stdout.write("Seeding 6 role demonstration users...")
        demo_users = [
            ("superadmin@fraudguard.io", "superadmin", "Arjun Mehta", ROLE_SUPER_ADMIN, None, "Platform Governance"),
            ("admin@apexbank.io", "apex_admin", "Priya Nair", ROLE_INSTITUTION_ADMIN, apex, "Risk Operations"),
            ("admin@finpulse.io", "finpulse_admin", "Rohan Kulkarni", ROLE_INSTITUTION_ADMIN, finpulse, "Risk Operations"),
            ("analyst@apexbank.io", "apex_analyst", "Sneha Verma", ROLE_FRAUD_ANALYST, apex, "Transaction Monitoring"),
            ("investigator@apexbank.io", "apex_investigator", "Vikram Malhotra", ROLE_INVESTIGATION_OFFICER, apex, "Special Investigations"),
            ("compliance@apexbank.io", "apex_compliance", "Meera Deshmukh", ROLE_COMPLIANCE_OFFICER, apex, "AML & Regulatory"),
            ("auditor@apexbank.io", "apex_auditor", "Siddharth Rao", ROLE_AUDITOR, apex, "Internal Audit"),
        ]
        user_objs = {}
        for email, uname, full_name, role_code, inst, dept in demo_users:
            u, created = User.objects.get_or_create(
                email=email,
                defaults={
                    "username": uname,
                    "full_name": full_name,
                    "primary_role": role_code,
                    "institution": inst,
                    "department": dept,
                    "is_superuser": role_code == ROLE_SUPER_ADMIN,
                    "is_staff": role_code == ROLE_SUPER_ADMIN,
                },
            )
            if created:
                u.set_password("FraudGuard@2026")
                u.save()
            UserRole.objects.get_or_create(user=u, role=role_map[role_code])
            user_objs[email] = u

        self.stdout.write("Seeding global system settings, detection rules, and ML model configs...")
        default_settings = [
            ("DATA_RETENTION_DAYS", {"days": 365}, "Number of days to retain raw transaction telemetry and audit archives."),
            ("GLOBAL_RISK_THRESHOLDS", {"medium": 30, "high": 60, "critical": 80}, "Platform baseline risk tier boundaries."),
            ("SECURITY_LOCKOUT_POLICY", {"max_attempts": 5, "lockout_minutes": 15}, "Brute-force login protection policy."),
            ("SYNTHETIC_DEMO_BANNER", {"enabled": True}, "Displays clear synthetic demo labeling for seeded records."),
        ]
        for k, v, desc in default_settings:
            SystemSetting.objects.get_or_create(key=k, defaults={"value": v, "description": desc})

        rules_seed = [
            ("Excessive Amount vs Customer Baseline", FraudDetectionRule.RULE_HIGH_AMOUNT, "Flags transactions exceeding N times the customer's historical average.", 5.0, 2.0, 50.0, "HIGH", 30.0),
            ("High-Frequency Burst Velocity (1h)", FraudDetectionRule.RULE_VELOCITY, "Flags >= N transactions executed by the same customer within 60 minutes.", 3.0, 2.0, 20.0, "HIGH", 25.0),
            ("Unfamiliar Origin Geography", FraudDetectionRule.RULE_UNUSUAL_LOCATION, "Flags origin locations outside the customer's established locations.", 1.0, 1.0, 5.0, "MEDIUM", 22.0),
            ("Sudden Spending Z-Score Spike", FraudDetectionRule.RULE_SUDDEN_SPIKE, "Flags statistical spending outliers exceeding N standard deviations.", 3.5, 2.0, 20.0, "HIGH", 25.0),
            ("Repeated Failed Payment Attempts", FraudDetectionRule.RULE_FAILED_ATTEMPTS, "Flags accounts with >= N failed payment attempts in the trailing 24 hours.", 2.0, 1.0, 15.0, "MEDIUM", 20.0),
            ("Previously Flagged Account Activity", FraudDetectionRule.RULE_FLAGGED_ACCOUNT, "Elevates risk when customer or account carries an active fraud/AML flag.", 1.0, 1.0, 1.0, "CRITICAL", 35.0),
            ("Unrecognized Device Fingerprint", FraudDetectionRule.RULE_NEW_DEVICE_IP, "Flags transactions initiated from an unrecognized device ID.", 1.0, 1.0, 5.0, "MEDIUM", 18.0),
            ("Off-Hours High-Value Transfer", FraudDetectionRule.RULE_NIGHT_HIGH_VALUE, "Flags high-value transactions between 00:00 and 05:00 local time.", 25000.0, 5000.0, 500000.0, "HIGH", 24.0),
        ]
        for name, rtype, desc, thresh, min_l, max_l, sev, pts in rules_seed:
            FraudDetectionRule.objects.get_or_create(
                institution=None,
                rule_type=rtype,
                defaults={
                    "name": name,
                    "description": desc,
                    "threshold_value": thresh,
                    "min_global_limit": min_l,
                    "max_global_limit": max_l,
                    "severity": sev,
                    "weight_points": pts,
                    "is_enabled": True,
                },
            )

        model_configs = [
            (ModelConfiguration.MODEL_ISOLATION_FOREST, "Isolation Forest Anomaly Detector", False, {"n_estimators": 150, "contamination": 0.10}),
            (ModelConfiguration.MODEL_RANDOM_FOREST, "Random Forest Classifier", True, {"n_estimators": 180, "max_depth": 10}),
            (ModelConfiguration.MODEL_XGBOOST, "XGBoost Gradient Boosted Fraud Model", True, {"n_estimators": 180, "max_depth": 5, "learning_rate": 0.08}),
            (ModelConfiguration.MODEL_COMBINED, "Combined Calibrated Fraud Engine", False, {"strategy": "weighted_consensus_plus_max_signal_boost"}),
        ]
        for mtype, name, req_lab, hp in model_configs:
            ModelConfiguration.objects.get_or_create(
                model_type=mtype,
                defaults={
                    "name": name,
                    "is_active": True,
                    "requires_labeled_data": req_lab,
                    "hyperparameters": hp,
                    "aggregation_weights": {
                        "rule_engine": 0.30,
                        "isolation_forest": 0.20,
                        "random_forest": 0.25,
                        "xgboost": 0.25,
                    },
                },
            )

        if Transaction.objects.filter(is_synthetic=True).exists():
            self.stdout.write(self.style.WARNING("Synthetic transactions already exist; skipping re-generation."))
            return

        self.stdout.write("Generating realistic synthetic demonstration dataset...")
        rng = random.Random(42)
        now = timezone.now()

        # Customers for Apex Bank and FinPulse
        apex_cities = ["Mumbai, IN", "Bengaluru, IN", "Delhi, IN", "Pune, IN", "Hyderabad, IN", "Chennai, IN"]
        unusual_cities = ["Lagos, NG", "Bucharest, RO", "Manila, PH", "Dubai, AE", "Moscow, RU"]
        legit_merchants = [("GROCERIES", "FreshBasket"), ("UTILITIES", "Tata Power"), ("DINING", "Urban Spice"), ("RETAIL", "Reliance Trends"), ("HEALTHCARE", "Apollo Pharmacy")]
        risky_merchants = [("CRYPTO_EXCHANGE", "BitVault Global"), ("LUXURY_GOODS", "Geneva Watches"), ("WIRE_SERVICES", "FastRemit Offshore"), ("ELECTRONICS", "MegaTech Hub")]

        sample_csv_rows = []
        created_txs = []

        def seed_institution_data(inst, cust_prefix, num_customers, tx_prefix, start_idx):
            tx_counter = start_idx
            for c_idx in range(1, num_customers + 1):
                home = apex_cities[c_idx % len(apex_cities)]
                base_avg = rng.uniform(450, 2200)
                cid = f"{cust_prefix}-{1000 + c_idx}"
                cust = Customer.objects.create(
                    institution=inst,
                    customer_id=cid,
                    full_name=f"Synthetic Customer {cid}",
                    email=f"{cid.lower()}@synthetic-demo.local",
                    segment="RETAIL" if c_idx % 4 != 0 else "HNI",
                    home_location=home,
                    account_age_days=rng.randint(180, 1800),
                    avg_transaction_amount=Decimal(f"{base_avg:.2f}"),
                    preferred_locations=[home],
                    preferred_merchants=["GROCERIES", "RETAIL", "UTILITIES"],
                    preferred_payment_methods=["UPI", "CREDIT_CARD"],
                    known_devices=[f"DEV-{cid}-A"],
                    is_synthetic=True,
                )
                BankAccount.objects.create(
                    institution=inst,
                    customer=cust,
                    account_number_masked=f"XXXX-{1000 + c_idx}",
                    currency="INR",
                )

                # 12 normal baseline transactions
                for n_idx in range(12):
                    tx_counter += 1
                    amt = round(max(120.0, rng.gauss(base_avg, base_avg * 0.25)), 2)
                    ts = now - timedelta(days=rng.randint(2, 28), hours=rng.randint(8, 21), minutes=rng.randint(0, 59))
                    m_cat, m_name = rng.choice(legit_merchants)
                    pm = rng.choice(["UPI", "CREDIT_CARD", "DEBIT_CARD", "NET_BANKING"])
                    t_type = "UPI" if pm == "UPI" else "CARD_PAYMENT"
                    tx = Transaction.objects.create(
                        institution=inst,
                        customer=cust,
                        transaction_id=f"{tx_prefix}-{tx_counter:05d}",
                        amount=Decimal(f"{amt:.2f}"),
                        currency="INR",
                        timestamp=ts,
                        transaction_type=t_type,
                        payment_method=pm,
                        merchant_category=m_cat,
                        merchant_name=m_name,
                        origin_location=home,
                        destination_location=home,
                        device_id=f"DEV-{cid}-A",
                        ip_address=f"103.21.{rng.randint(10, 90)}.{rng.randint(2, 240)}",
                        account_age_days=cust.account_age_days,
                        customer_historical_avg=Decimal(f"{base_avg:.2f}"),
                        status=Transaction.STATUS_COMPLETED,
                        ground_truth_label=0,
                        is_synthetic=True,
                    )
                    created_txs.append(tx)
                    sample_csv_rows.append(tx)

                # Inject fraud scenarios for a subset of customers
                if c_idx <= 7:
                    # Scenario A: High-value unfamiliar location (e.g. ₹75,000 vs ₹1,000 avg)
                    tx_counter += 1
                    fraud_amt = round(rng.uniform(45000, 125000), 2)
                    bad_loc = rng.choice(unusual_cities)
                    m_cat, m_name = rng.choice(risky_merchants)
                    ts = now - timedelta(hours=rng.randint(1, 36))
                    ts = ts.replace(hour=rng.choice([1, 2, 3, 23]))
                    tx = Transaction.objects.create(
                        institution=inst,
                        customer=cust,
                        transaction_id=f"{tx_prefix}-{tx_counter:05d}",
                        amount=Decimal(f"{fraud_amt:.2f}"),
                        currency="INR",
                        timestamp=ts,
                        transaction_type="INTERNATIONAL_TRANSFER",
                        payment_method="WIRE",
                        merchant_category=m_cat,
                        merchant_name=m_name,
                        origin_location=bad_loc,
                        destination_location="Cayman Islands, KY",
                        device_id=f"DEV-UNKNOWN-{tx_counter}",
                        ip_address=f"185.220.{rng.randint(10, 99)}.{rng.randint(1, 200)}",
                        account_age_days=cust.account_age_days,
                        customer_historical_avg=Decimal(f"{base_avg:.2f}"),
                        status=Transaction.STATUS_COMPLETED,
                        ground_truth_label=1,
                        is_synthetic=True,
                    )
                    created_txs.append(tx)
                    sample_csv_rows.append(tx)

                    # Scenario B: Velocity + failed attempts burst
                    burst_base = now - timedelta(hours=rng.randint(2, 18))
                    for b in range(4):
                        tx_counter += 1
                        is_fail = b < 2
                        b_amt = round(rng.uniform(12000, 34000), 2)
                        tx = Transaction.objects.create(
                            institution=inst,
                            customer=cust,
                            transaction_id=f"{tx_prefix}-{tx_counter:05d}",
                            amount=Decimal(f"{b_amt:.2f}"),
                            currency="INR",
                            timestamp=burst_base + timedelta(minutes=b * 4),
                            transaction_type="CRYPTO_PURCHASE" if not is_fail else "CARD_PAYMENT",
                            payment_method="CREDIT_CARD",
                            merchant_category="CRYPTO_EXCHANGE",
                            merchant_name="BitVault Global",
                            origin_location=bad_loc if b == 3 else home,
                            destination_location=bad_loc,
                            device_id=f"DEV-BURST-{c_idx}",
                            ip_address=f"45.155.{rng.randint(1, 90)}.{rng.randint(1, 250)}",
                            account_age_days=cust.account_age_days,
                            customer_historical_avg=Decimal(f"{base_avg:.2f}"),
                            status=Transaction.STATUS_FAILED if is_fail else Transaction.STATUS_COMPLETED,
                            is_failed_attempt=is_fail,
                            ground_truth_label=1,
                            is_synthetic=True,
                        )
                        created_txs.append(tx)
                        sample_csv_rows.append(tx)

                recalculate_customer_baseline(cust)
            return tx_counter

        next_id = seed_institution_data(apex, "APX", 15, "TXN-APX", 1000)
        seed_institution_data(finpulse, "FNP", 5, "TXN-FNP", next_id + 100)

        self.stdout.write(f"Created {len(created_txs)} synthetic transactions. Training ML pipeline...")
        train_res = train_models(trained_by=user_objs["superadmin@fraudguard.io"])
        self.stdout.write(f"Training summary: {list(train_res.keys())}")

        self.stdout.write("Scoring all transactions with Combined Fraud Detection Engine...")
        for tx in Transaction.objects.select_related("customer", "institution").order_by("timestamp"):
            score_transaction(tx, create_alert_if_needed=True)
        for cust in Customer.objects.all():
            recalculate_customer_baseline(cust)

        self.stdout.write("Seeding sample investigations and compliance review...")
        top_alerts = list(
            FraudAlert.objects.filter(institution=apex, severity="CRITICAL").order_by("-risk_score")[:3]
        )
        investigator = user_objs["investigator@apexbank.io"]
        analyst = user_objs["analyst@apexbank.io"]
        compliance_officer = user_objs["compliance@apexbank.io"]

        for idx, alert in enumerate(top_alerts):
            inv = Investigation.objects.create(
                case_number=f"CASE-DEMO-{101 + idx}",
                institution=apex,
                alert=alert,
                transaction=alert.transaction,
                customer=alert.customer,
                assigned_officer=investigator,
                created_by=analyst,
                priority="CRITICAL",
                status=Investigation.STATUS_ESCALATED if idx == 0 else (Investigation.STATUS_UNDER_INVESTIGATION if idx == 1 else Investigation.STATUS_ASSIGNED),
                outcome=Investigation.OUTCOME_ESCALATED_COMPLIANCE if idx == 0 else Investigation.OUTCOME_PENDING,
                detection_explanation=alert.risk_assessment.explanation_text,
                findings_summary="Cross-border off-hours transaction deviates >20x from customer historical spend baseline with unrecognized device fingerprint." if idx < 2 else "",
                recommended_action="BLOCK_AND_ESCALATE",
            )
            InvestigationHistory.objects.create(
                investigation=inv,
                actor=analyst,
                action="CASE_OPENED",
                from_status=Investigation.STATUS_NEW_ALERT,
                to_status=Investigation.STATUS_ASSIGNED,
                comment="Flagged during automated transaction monitoring.",
            )
            InvestigationNote.objects.create(
                investigation=inv,
                author=investigator,
                note_type="FINDING",
                content="Verified customer historical spending pattern (avg ~₹1,200). Device ID and IP ASN mismatch observed.",
            )
            if idx == 0:
                alert.status = FraudAlert.STATUS_ESCALATED
                alert.save(update_fields=["status"])
                ComplianceReview.objects.create(
                    review_code=f"CMP-DEMO-{201 + idx}",
                    institution=apex,
                    investigation=inv,
                    compliance_officer=compliance_officer,
                    aml_indicators=["Cross-Border High-Value Anomaly", "Unrecognized Offshore IP", "Velocity Burst Preceding Transfer"],
                    aml_risk_rating="CRITICAL",
                    decision=ComplianceReview.DECISION_PENDING,
                )
            else:
                alert.status = FraudAlert.STATUS_ASSIGNED
                alert.assigned_to = analyst
                alert.save(update_fields=["status", "assigned_to"])

        # Write downloadable sample CSV & template in sample_data/
        sample_dir = Path(settings.BASE_DIR).parent / "sample_data"
        sample_dir.mkdir(parents=True, exist_ok=True)
        csv_path = sample_dir / "fraudguard_synthetic_transactions.csv"
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow([
                "transaction_id", "customer_id", "amount", "currency", "timestamp",
                "transaction_type", "payment_method", "merchant_category", "merchant_name",
                "origin_location", "destination_location", "device_id", "ip_address",
                "account_age_days", "customer_historical_avg", "status", "is_failed_attempt", "ground_truth_label",
            ])
            for t in sample_csv_rows[:120]:
                writer.writerow([
                    f"IMP-{t.transaction_id}", t.customer.customer_id, f"{float(t.amount):.2f}", t.currency,
                    t.timestamp.isoformat(), t.transaction_type, t.payment_method, t.merchant_category,
                    t.merchant_name, t.origin_location, t.destination_location, t.device_id,
                    t.ip_address or "", t.account_age_days, f"{float(t.customer_historical_avg):.2f}",
                    t.status, "true" if t.is_failed_attempt else "false", t.ground_truth_label if t.ground_truth_label is not None else "",
                ])

        record_audit_log(
            actor=user_objs["superadmin@fraudguard.io"],
            action="PLATFORM_SEEDED",
            resource="System",
            metadata={"synthetic_transactions": len(created_txs)},
        )
        self.stdout.write(self.style.SUCCESS("FraudGuard seeding complete!"))

# Synthetic demo data marker: all seeded customers/transactions carry is_synthetic=True
