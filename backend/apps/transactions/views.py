import csv
import io
import json
from datetime import timedelta
from decimal import Decimal

import django_filters
from django.db.models import Avg, Count, Max, Min, Sum
from django.db.models.functions import TruncDate, TruncMonth, TruncWeek
from django.http import HttpResponse
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle

from apps.audit.utils import record_audit_log
from apps.core.constants import ROLE_SUPER_ADMIN
from apps.core.permissions import HasRBACPermission, scope_queryset_by_institution
from apps.detection.ml_engine import score_transaction
from apps.institutions.models import Institution
from apps.transactions.models import Customer, Transaction, TransactionImport
from apps.transactions.serializers import (
    CustomerSerializer,
    TransactionImportSerializer,
    TransactionSerializer,
)
from apps.transactions.services import (
    import_transactions_dataset,
    preview_upload_dataset,
    recalculate_customer_baseline,
)


class ImportRateThrottle(ScopedRateThrottle):
    scope = "import_upload"


class TransactionFilter(django_filters.FilterSet):
    date_from = django_filters.IsoDateTimeFilter(field_name="timestamp", lookup_expr="gte")
    date_to = django_filters.IsoDateTimeFilter(field_name="timestamp", lookup_expr="lte")
    min_amount = django_filters.NumberFilter(field_name="amount", lookup_expr="gte")
    max_amount = django_filters.NumberFilter(field_name="amount", lookup_expr="lte")
    customer_id = django_filters.CharFilter(field_name="customer__customer_id", lookup_expr="icontains")
    location = django_filters.CharFilter(field_name="origin_location", lookup_expr="icontains")

    class Meta:
        model = Transaction
        fields = [
            "institution",
            "transaction_type",
            "payment_method",
            "risk_level",
            "status",
            "fraud_classification",
            "is_synthetic",
        ]


class TransactionViewSet(viewsets.ModelViewSet):
    serializer_class = TransactionSerializer
    permission_classes = [IsAuthenticated, HasRBACPermission]
    permission_map = {
        "list": "transactions.view",
        "retrieve": "transactions.view",
        "create": "transactions.import",
        "preview_import": "transactions.import",
        "import_dataset": "transactions.import",
        "rescore": "transactions.import",
        "download_template": "transactions.view",
        "download_sample_csv": "transactions.view",
    }
    filterset_class = TransactionFilter
    search_fields = ["transaction_id", "customer__customer_id", "customer__full_name", "origin_location", "merchant_name", "merchant_category"]
    ordering_fields = ["timestamp", "amount", "fraud_risk_score", "created_at"]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get_queryset(self):
        qs = Transaction.objects.select_related("institution", "customer", "risk_assessment", "fraud_alert").all()
        return scope_queryset_by_institution(qs, self.request.user)

    def create(self, request, *args, **kwargs):
        user = request.user
        inst_id = request.data.get("institution") if (user.primary_role == ROLE_SUPER_ADMIN or user.is_superuser) else user.institution_id
        institution = Institution.objects.filter(id=inst_id).first() or user.institution
        if not institution:
            return Response({"detail": "Institution context is required."}, status=status.HTTP_400_BAD_REQUEST)

        cust_code = str(request.data.get("customer_id", "")).strip()
        tx_code = str(request.data.get("transaction_id", "")).strip()
        if not cust_code or not tx_code:
            return Response({"detail": "transaction_id and customer_id are required."}, status=status.HTTP_400_BAD_REQUEST)
        if Transaction.objects.filter(institution=institution, transaction_id=tx_code).exists():
            return Response({"detail": f"Duplicate transaction_id '{tx_code}'."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            amount = Decimal(str(request.data.get("amount")))
            if amount <= 0:
                raise ValueError()
        except Exception:
            return Response({"detail": "Valid positive amount is required."}, status=status.HTTP_400_BAD_REQUEST)

        ts_raw = request.data.get("timestamp")
        ts = parse_datetime(ts_raw) if ts_raw else timezone.now()
        if ts is None:
            ts = timezone.now()
        if timezone.is_naive(ts):
            ts = timezone.make_aware(ts, timezone.get_current_timezone())

        origin_loc = str(request.data.get("origin_location", "Mumbai, IN")).strip()
        customer, _ = Customer.objects.get_or_create(
            institution=institution,
            customer_id=cust_code,
            defaults={
                "full_name": request.data.get("customer_name", f"Customer {cust_code}"),
                "home_location": origin_loc,
                "account_age_days": int(request.data.get("account_age_days", 365)),
            },
        )

        tx = Transaction.objects.create(
            institution=institution,
            customer=customer,
            transaction_id=tx_code,
            amount=amount,
            currency=str(request.data.get("currency", institution.default_currency))[:8],
            timestamp=ts,
            transaction_type=str(request.data.get("transaction_type", "ONLINE_TRANSFER")).upper(),
            payment_method=str(request.data.get("payment_method", "NET_BANKING")).upper(),
            merchant_category=str(request.data.get("merchant_category", "RETAIL")).upper(),
            merchant_name=str(request.data.get("merchant_name", "")),
            origin_location=origin_loc,
            destination_location=str(request.data.get("destination_location", "")),
            device_id=str(request.data.get("device_id", "")),
            ip_address=request.data.get("ip_address") or None,
            account_age_days=int(request.data.get("account_age_days", customer.account_age_days)),
            customer_historical_avg=customer.avg_transaction_amount,
            is_failed_attempt=bool(request.data.get("is_failed_attempt", False)),
            is_synthetic=bool(request.data.get("is_synthetic", False)),
        )
        score_transaction(tx, create_alert_if_needed=True)
        recalculate_customer_baseline(customer)
        tx.refresh_from_db()

        record_audit_log(
            request=request,
            action="TRANSACTION_CREATED",
            resource="Transaction",
            resource_id=str(tx.id),
            institution=institution,
            metadata={"transaction_id": tx.transaction_id, "risk_score": tx.fraud_risk_score},
        )
        return Response(TransactionSerializer(tx).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["post"], throttle_classes=[ImportRateThrottle])
    def preview_import(self, request):
        file_obj = request.FILES.get("file")
        if not file_obj:
            return Response({"detail": "Please attach a CSV or Excel file."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            preview = preview_upload_dataset(file_obj)
            return Response(preview)
        except Exception as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=["post"], throttle_classes=[ImportRateThrottle])
    def import_dataset(self, request):
        file_obj = request.FILES.get("file")
        if not file_obj:
            return Response({"detail": "Please attach a CSV or Excel file."}, status=status.HTTP_400_BAD_REQUEST)

        user = request.user
        inst_id = request.data.get("institution") if (user.primary_role == ROLE_SUPER_ADMIN or user.is_superuser) else user.institution_id
        institution = Institution.objects.filter(id=inst_id).first() or user.institution
        if not institution:
            return Response({"detail": "Target institution is required for transaction import."}, status=status.HTTP_400_BAD_REQUEST)

        mapping_raw = request.data.get("column_mapping")
        mapping = None
        if mapping_raw:
            try:
                mapping = json.loads(mapping_raw) if isinstance(mapping_raw, str) else mapping_raw
            except Exception:
                return Response({"detail": "Invalid column_mapping JSON."}, status=status.HTTP_400_BAD_REQUEST)

        is_synthetic = str(request.data.get("is_synthetic", "false")).lower() in ("1", "true", "yes")
        try:
            batch = import_transactions_dataset(
                uploaded_file=file_obj,
                institution=institution,
                uploaded_by=user,
                column_mapping=mapping,
                run_detection=True,
                is_synthetic=is_synthetic,
            )
            record_audit_log(
                request=request,
                action="TRANSACTION_DATASET_IMPORTED",
                resource="TransactionImport",
                resource_id=str(batch.id),
                institution=institution,
                metadata={
                    "file_name": batch.file_name,
                    "imported_rows": batch.imported_rows,
                    "alerts_generated": batch.alerts_generated,
                },
            )
            return Response(TransactionImportSerializer(batch).data, status=status.HTTP_201_CREATED)
        except Exception as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=["post"])
    def rescore(self, request, pk=None):
        tx = self.get_object()
        assessment = score_transaction(tx, create_alert_if_needed=True)
        record_audit_log(
            request=request,
            action="TRANSACTION_RESCORED",
            resource="Transaction",
            resource_id=str(tx.id),
            institution=tx.institution,
            metadata={"score": assessment.overall_score},
        )
        tx.refresh_from_db()
        return Response(TransactionSerializer(tx).data)

    @action(detail=False, methods=["get"])
    def download_template(self, request):
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow([
            "transaction_id",
            "customer_id",
            "amount",
            "currency",
            "timestamp",
            "transaction_type",
            "payment_method",
            "merchant_category",
            "merchant_name",
            "origin_location",
            "destination_location",
            "device_id",
            "ip_address",
            "account_age_days",
            "customer_historical_avg",
            "status",
            "is_failed_attempt",
            "ground_truth_label",
        ])
        writer.writerow([
            "TXN-TEMPLATE-001",
            "CUST-1001",
            "1450.00",
            "INR",
            timezone.now().isoformat(),
            "CARD_PAYMENT",
            "CREDIT_CARD",
            "GROCERIES",
            "FreshMart Retail",
            "Mumbai, IN",
            "Mumbai, IN",
            "DEV-IOS-1001",
            "103.21.58.12",
            "480",
            "1200.00",
            "COMPLETED",
            "false",
            "0",
        ])
        resp = HttpResponse(buf.getvalue(), content_type="text/csv")
        resp["Content-Disposition"] = 'attachment; filename="fraudguard_import_template.csv"'
        return resp

    @action(detail=False, methods=["get"])
    def download_sample_csv(self, request):
        from pathlib import Path
        from django.conf import settings
        sample_path = Path(settings.BASE_DIR).parent / "sample_data" / "fraudguard_synthetic_transactions.csv"
        if not sample_path.exists():
            return Response({"detail": "Sample dataset not generated yet."}, status=status.HTTP_404_NOT_FOUND)
        resp = HttpResponse(sample_path.read_text(encoding="utf-8"), content_type="text/csv")
        resp["Content-Disposition"] = 'attachment; filename="fraudguard_synthetic_transactions.csv"'
        return resp


class TransactionImportViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = TransactionImportSerializer
    permission_classes = [IsAuthenticated, HasRBACPermission]
    required_permission = "transactions.view"

    def get_queryset(self):
        qs = TransactionImport.objects.select_related("institution", "uploaded_by").all()
        return scope_queryset_by_institution(qs, self.request.user)


class CustomerViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = CustomerSerializer
    permission_classes = [IsAuthenticated, HasRBACPermission]
    required_permission = "customers.view"
    filterset_fields = ["institution", "risk_tier", "is_flagged", "segment"]
    search_fields = ["customer_id", "full_name", "email", "home_location"]

    def get_queryset(self):
        qs = Customer.objects.select_related("institution").all()
        return scope_queryset_by_institution(qs, self.request.user)

    @action(detail=True, methods=["get"])
    def behavior_analytics(self, request, pk=None):
        customer = self.get_object()
        tx_qs = Transaction.objects.filter(customer=customer).order_by("-timestamp")

        agg = tx_qs.aggregate(
            avg_amount=Avg("amount"),
            max_amount=Max("amount"),
            min_amount=Min("amount"),
            total_volume=Sum("amount"),
            total_count=Count("id"),
        )

        daily_series = list(
            tx_qs.annotate(period=TruncDate("timestamp"))
            .values("period")
            .annotate(total=Sum("amount"), count=Count("id"), avg_risk=Avg("fraud_risk_score"))
            .order_by("period")[:30]
        )
        weekly_series = list(
            tx_qs.annotate(period=TruncWeek("timestamp"))
            .values("period")
            .annotate(total=Sum("amount"), count=Count("id"))
            .order_by("period")[:16]
        )
        monthly_series = list(
            tx_qs.annotate(period=TruncMonth("timestamp"))
            .values("period")
            .annotate(total=Sum("amount"), count=Count("id"))
            .order_by("period")[:12]
        )

        payment_dist = list(
            tx_qs.values("payment_method").annotate(count=Count("id"), volume=Sum("amount")).order_by("-count")
        )
        location_dist = list(
            tx_qs.values("origin_location").annotate(count=Count("id"), volume=Sum("amount")).order_by("-count")
        )
        merchant_dist = list(
            tx_qs.values("merchant_category").annotate(count=Count("id"), volume=Sum("amount")).order_by("-count")
        )

        recent_anomalies = TransactionSerializer(
            tx_qs.filter(fraud_risk_score__gte=30).select_related("risk_assessment")[:10],
            many=True,
        ).data

        def serialize_period(rows):
            out = []
            for r in rows:
                p = r["period"]
                out.append({
                    "period": p.isoformat() if hasattr(p, "isoformat") else str(p),
                    "total": float(r["total"] or 0),
                    "count": r["count"],
                    "avg_risk": round(float(r.get("avg_risk") or 0), 2),
                })
            return out

        return Response({
            "customer": CustomerSerializer(customer).data,
            "summary": {
                "avg_amount": round(float(agg["avg_amount"] or 0), 2),
                "max_amount": round(float(agg["max_amount"] or 0), 2),
                "min_amount": round(float(agg["min_amount"] or 0), 2),
                "total_volume": round(float(agg["total_volume"] or 0), 2),
                "total_count": agg["total_count"] or 0,
            },
            "daily_spending": serialize_period(daily_series),
            "weekly_spending": serialize_period(weekly_series),
            "monthly_spending": serialize_period(monthly_series),
            "payment_method_distribution": [
                {"name": x["payment_method"], "count": x["count"], "volume": float(x["volume"] or 0)} for x in payment_dist
            ],
            "location_distribution": [
                {"name": x["origin_location"], "count": x["count"], "volume": float(x["volume"] or 0)} for x in location_dist
            ],
            "merchant_distribution": [
                {"name": x["merchant_category"], "count": x["count"], "volume": float(x["volume"] or 0)} for x in merchant_dist
            ],
            "unusual_transactions": recent_anomalies,
        })
