from django.db import connection
from django.db.models import Avg, Count, Q, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import LoginActivity, User
from apps.analytics.reports import (
    REPORT_CATALOG,
    export_csv_response,
    export_excel_response,
    export_pdf_response,
    generate_report_rows,
)
from apps.audit.models import AuditLog
from apps.audit.utils import record_audit_log
from apps.compliance.models import ComplianceReview
from apps.core.constants import (
    ROLE_AUDITOR,
    ROLE_COMPLIANCE_OFFICER,
    ROLE_FRAUD_ANALYST,
    ROLE_INSTITUTION_ADMIN,
    ROLE_INVESTIGATION_OFFICER,
    ROLE_SUPER_ADMIN,
)
from apps.core.models import SystemSetting
from apps.core.permissions import HasRBACPermission, IsSuperAdmin, scope_queryset_by_institution
from apps.detection.models import FraudAlert, ModelConfiguration, ModelEvaluationResult
from apps.institutions.models import Institution
from apps.investigations.models import Investigation
from apps.transactions.models import Customer, Transaction


class DashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        role = user.primary_role

        tx_qs = scope_queryset_by_institution(Transaction.objects.all(), user)
        alert_qs = scope_queryset_by_institution(FraudAlert.objects.all(), user)
        inv_qs = scope_queryset_by_institution(Investigation.objects.all(), user)
        cust_qs = scope_queryset_by_institution(Customer.objects.all(), user)
        comp_qs = scope_queryset_by_institution(ComplianceReview.objects.all(), user)

        total_tx = tx_qs.count()
        suspicious_tx = tx_qs.filter(risk_level__in=["MEDIUM", "HIGH", "CRITICAL"]).count()
        high_risk_tx = tx_qs.filter(risk_level__in=["HIGH", "CRITICAL"]).count()
        confirmed_fraud = tx_qs.filter(fraud_classification=Transaction.CLASS_CONFIRMED_FRAUD).count()
        pending_invs = inv_qs.exclude(status=Investigation.STATUS_RESOLVED).count()
        total_volume = float(tx_qs.aggregate(s=Sum("amount"))["s"] or 0)

        trends = list(
            tx_qs.annotate(date=TruncDate("timestamp"))
            .values("date")
            .annotate(
                total=Count("id"),
                suspicious=Count("id", filter=Q(risk_level__in=["HIGH", "CRITICAL"])),
                volume=Sum("amount"),
            )
            .order_by("date")[:30]
        )
        trend_series = [
            {
                "date": r["date"].isoformat() if r["date"] else "",
                "total": r["total"],
                "suspicious": r["suspicious"],
                "volume": round(float(r["volume"] or 0), 2),
            }
            for r in trends
        ]

        risk_dist = list(tx_qs.values("risk_level").annotate(count=Count("id")))
        risk_distribution = {r["risk_level"]: r["count"] for r in risk_dist}

        base = {
            "role": role,
            "institution_name": user.institution.name if user.institution else "Global Platform",
            "trend_series": trend_series,
            "risk_distribution": risk_distribution,
        }

        if role == ROLE_SUPER_ADMIN or user.is_superuser:
            inst_stats = []
            for inst in Institution.objects.all():
                itx = Transaction.objects.filter(institution=inst)
                inst_stats.append({
                    "id": str(inst.id),
                    "code": inst.code,
                    "name": inst.name,
                    "transactions": itx.count(),
                    "suspicious": itx.filter(risk_level__in=["HIGH", "CRITICAL"]).count(),
                    "confirmed_fraud": itx.filter(fraud_classification=Transaction.CLASS_CONFIRMED_FRAUD).count(),
                    "volume": round(float(itx.aggregate(s=Sum("amount"))["s"] or 0), 2),
                })

            model_perf = []
            for m_type in ["RULE_ENGINE", "ISOLATION_FOREST", "RANDOM_FOREST", "XGBOOST", "COMBINED_ENSEMBLE"]:
                ev = ModelEvaluationResult.objects.filter(model_type=m_type, split_type="TEST").order_by("-created_at").first()
                if ev:
                    model_perf.append({
                        "model_type": m_type,
                        "precision": ev.precision,
                        "recall": ev.recall,
                        "f1_score": ev.f1_score,
                        "pr_auc": ev.pr_auc,
                    })

            recent_audit = list(
                AuditLog.objects.values("id", "actor_email", "actor_role", "action", "resource", "status", "created_at")[:8]
            )
            base["kpis"] = {
                "total_institutions": Institution.objects.count(),
                "total_users": User.objects.count(),
                "total_transactions": total_tx,
                "suspicious_transactions": suspicious_tx,
                "confirmed_fraud_cases": confirmed_fraud,
                "pending_investigations": pending_invs,
                "fraud_detection_rate": round((suspicious_tx / total_tx) * 100, 2) if total_tx else 0.0,
                "system_volume": round(total_volume, 2),
            }
            base["institution_stats"] = inst_stats
            base["model_performance"] = model_perf
            base["recent_activities"] = recent_audit

        elif role == ROLE_INSTITUTION_ADMIN:
            analysts = User.objects.filter(
                institution=user.institution,
                primary_role__in=[ROLE_FRAUD_ANALYST, ROLE_INVESTIGATION_OFFICER],
            )
            analyst_perf = []
            for a in analysts:
                analyst_perf.append({
                    "name": a.full_name,
                    "role": a.primary_role,
                    "assigned_alerts": alert_qs.filter(assigned_to=a).count(),
                    "resolved_cases": inv_qs.filter(assigned_officer=a, status=Investigation.STATUS_RESOLVED).count(),
                })
            recent_alerts = list(
                alert_qs.values("id", "alert_code", "risk_score", "severity", "status", "detection_reason", "created_at")[:8]
            )
            base["kpis"] = {
                "institution_volume": round(total_volume, 2),
                "total_transactions": total_tx,
                "suspicious_transactions": suspicious_tx,
                "high_risk_transactions": high_risk_tx,
                "active_investigations": pending_invs,
                "confirmed_fraud_cases": confirmed_fraud,
            }
            base["analyst_performance"] = analyst_perf
            base["recent_alerts"] = recent_alerts

        elif role == ROLE_FRAUD_ANALYST:
            my_alerts = alert_qs.filter(Q(assigned_to=user) | Q(status="NEW"))
            recent_suspicious = list(
                tx_qs.filter(risk_level__in=["HIGH", "CRITICAL"]).values(
                    "id", "transaction_id", "amount", "currency", "origin_location", "fraud_risk_score", "risk_level", "timestamp"
                )[:8]
            )
            base["kpis"] = {
                "assigned_transactions": my_alerts.count(),
                "high_risk_alerts": alert_qs.filter(severity__in=["HIGH", "CRITICAL"]).exclude(status="RESOLVED").count(),
                "pending_investigations": pending_invs,
                "investigations_completed": inv_qs.filter(status=Investigation.STATUS_RESOLVED).count(),
            }
            base["recent_suspicious"] = recent_suspicious

        elif role == ROLE_INVESTIGATION_OFFICER:
            my_cases = inv_qs.filter(assigned_officer=user)
            base["kpis"] = {
                "assigned_cases": my_cases.count(),
                "under_investigation": my_cases.filter(status=Investigation.STATUS_UNDER_INVESTIGATION).count(),
                "escalated_cases": my_cases.filter(status=Investigation.STATUS_ESCALATED).count(),
                "resolved_cases": my_cases.filter(status=Investigation.STATUS_RESOLVED).count(),
            }
            base["recent_cases"] = list(
                inv_qs.values("id", "case_number", "priority", "status", "outcome", "created_at")[:8]
            )

        elif role == ROLE_COMPLIANCE_OFFICER:
            base["kpis"] = {
                "escalated_cases": inv_qs.filter(status=Investigation.STATUS_ESCALATED).count(),
                "pending_compliance_reviews": comp_qs.filter(decision=ComplianceReview.DECISION_PENDING).count(),
                "high_risk_customers": cust_qs.filter(risk_tier__in=["HIGH", "CRITICAL"]).count(),
                "sar_finalized": comp_qs.filter(decision=ComplianceReview.DECISION_SAR_FILED).count(),
            }
            base["pending_reviews"] = list(
                comp_qs.values("id", "review_code", "aml_risk_rating", "decision", "regulatory_reference", "created_at")[:8]
            )

        else:  # AUDITOR
            audit_qs = AuditLog.objects.all() if not user.institution_id else AuditLog.objects.filter(institution_id=user.institution_id)
            login_qs = LoginActivity.objects.all() if not user.institution_id else LoginActivity.objects.filter(user__institution_id=user.institution_id)
            base["kpis"] = {
                "total_audit_events": audit_qs.count(),
                "failed_logins": login_qs.filter(success=False).count(),
                "total_investigations": inv_qs.count(),
                "compliance_reviews": comp_qs.count(),
            }
            base["recent_activities"] = list(
                audit_qs.values("id", "actor_email", "actor_role", "action", "resource", "status", "created_at")[:10]
            )

        return Response(base)


class ReportSummaryView(APIView):
    permission_classes = [IsAuthenticated, HasRBACPermission]
    required_permission = "reports.view"

    def get(self, request):
        report_type = request.query_params.get("report_type", "suspicious_transactions")
        date_from = request.query_params.get("date_from")
        date_to = request.query_params.get("date_to")
        title, headers, data = generate_report_rows(report_type, request.user, date_from, date_to)
        return Response({
            "catalog": REPORT_CATALOG,
            "report_type": report_type,
            "title": title,
            "headers": headers,
            "rows": data[:100],
            "total_rows": len(data),
        })


class ReportExportView(APIView):
    permission_classes = [IsAuthenticated, HasRBACPermission]
    required_permission = "reports.export"
    allow_auditor_write = True

    def post(self, request):
        report_type = request.data.get("report_type", "suspicious_transactions")
        fmt = str(request.data.get("format", "csv")).lower()
        date_from = request.data.get("date_from")
        date_to = request.data.get("date_to")

        title, headers, data = generate_report_rows(report_type, request.user, date_from, date_to)
        filename = f"fraudguard_{report_type}_{timezone.now().strftime('%Y%m%d_%H%M')}"

        record_audit_log(
            request=request,
            action="REPORT_EXPORTED",
            resource="Report",
            resource_id=report_type,
            metadata={"format": fmt, "rows": len(data)},
        )

        if fmt == "excel" or fmt == "xlsx":
            return export_excel_response(title, headers, data, filename)
        if fmt == "pdf":
            return export_pdf_response(title, headers, data, filename)
        return export_csv_response(title, headers, data, filename)


class SystemHealthView(APIView):
    permission_classes = [IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        db_ok = True
        db_vendor = connection.vendor
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
        except Exception:
            db_ok = False

        active_models = list(ModelConfiguration.objects.values("model_type", "name", "is_active"))
        recent_failures = LoginActivity.objects.filter(success=False).count()
        return Response({
            "status": "HEALTHY" if db_ok else "DEGRADED",
            "database": {"connected": db_ok, "engine": db_vendor},
            "models": active_models,
            "security": {
                "total_failed_logins": recent_failures,
                "locked_accounts": User.objects.filter(locked_until__gt=timezone.now()).count(),
            },
            "counts": {
                "institutions": Institution.objects.count(),
                "users": User.objects.count(),
                "transactions": Transaction.objects.count(),
                "alerts": FraudAlert.objects.count(),
                "investigations": Investigation.objects.count(),
                "audit_logs": AuditLog.objects.count(),
            },
        })


class SystemSettingsView(APIView):
    permission_classes = [IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        items = list(SystemSetting.objects.values("id", "key", "value", "description", "updated_at"))
        return Response(items)

    def patch(self, request):
        key = request.data.get("key")
        value = request.data.get("value")
        if not key:
            return Response({"detail": "Setting key is required."}, status=status.HTTP_400_BAD_REQUEST)
        setting, _ = SystemSetting.objects.update_or_create(
            key=key,
            defaults={
                "value": value,
                "description": request.data.get("description", ""),
                "updated_by": request.user,
            },
        )
        record_audit_log(
            request=request,
            action="SYSTEM_SETTING_UPDATED",
            resource="SystemSetting",
            resource_id=setting.key,
            metadata={"value": value},
        )
        return Response({"id": str(setting.id), "key": setting.key, "value": setting.value, "description": setting.description})

# ReportExportView sets allow_auditor_write=True exclusively for read-only report downloads
