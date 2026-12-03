import csv
import io
from datetime import datetime

import openpyxl
from openpyxl.styles import Font, PatternFill
from django.db.models import Count, Sum
from django.db.models.functions import TruncDate, TruncMonth
from django.http import HttpResponse
from django.utils import timezone
from django.utils.dateparse import parse_date
from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from apps.accounts.models import User
from apps.audit.models import AuditLog
from apps.compliance.models import ComplianceReview
from apps.core.constants import ROLE_SUPER_ADMIN
from apps.core.permissions import scope_queryset_by_institution
from apps.detection.models import ModelEvaluationResult
from apps.institutions.models import Institution
from apps.investigations.models import Investigation
from apps.transactions.models import Customer, Transaction

REPORT_CATALOG = [
    {"id": "daily_transactions", "name": "Daily Transaction Report", "category": "Transactions"},
    {"id": "monthly_transactions", "name": "Monthly Transaction Report", "category": "Transactions"},
    {"id": "suspicious_transactions", "name": "Suspicious Transaction Report", "category": "Fraud Monitoring"},
    {"id": "confirmed_fraud", "name": "Confirmed Fraud Report", "category": "Fraud Monitoring"},
    {"id": "investigations", "name": "Investigation Case Report", "category": "Investigations"},
    {"id": "customer_risk", "name": "Customer Risk Profile Report", "category": "Risk Analytics"},
    {"id": "institution_performance", "name": "Institution Performance Report", "category": "Executive"},
    {"id": "model_performance", "name": "Model Performance Report", "category": "Data Science"},
    {"id": "compliance_activity", "name": "Compliance & AML Activity Report", "category": "Compliance"},
    {"id": "audit_activity", "name": "Audit Activity Report", "category": "Security & Audit"},
]


def _apply_date_range(qs, field: str, date_from: str | None, date_to: str | None):
    if date_from:
        d = parse_date(date_from)
        if d:
            qs = qs.filter(**{f"{field}__date__gte": d})
    if date_to:
        d = parse_date(date_to)
        if d:
            qs = qs.filter(**{f"{field}__date__lte": d})
    return qs


def generate_report_rows(report_type: str, user, date_from: str | None = None, date_to: str | None = None) -> tuple[str, list[str], list[list]]:
    tx_qs = scope_queryset_by_institution(Transaction.objects.select_related("institution", "customer"), user)
    inv_qs = scope_queryset_by_institution(Investigation.objects.select_related("institution", "transaction", "customer", "assigned_officer"), user)
    cust_qs = scope_queryset_by_institution(Customer.objects.select_related("institution"), user)
    comp_qs = scope_queryset_by_institution(ComplianceReview.objects.select_related("institution", "investigation", "compliance_officer"), user)

    if report_type == "daily_transactions":
        qs = _apply_date_range(tx_qs, "timestamp", date_from, date_to)
        rows = list(
            qs.annotate(day=TruncDate("timestamp"))
            .values("day", "institution__code")
            .annotate(tx_count=Count("id"), total_amount=Sum("amount"))
            .order_by("-day")[:200]
        )
        headers = ["Date", "Institution", "Transactions", "Total Volume (INR)"]
        data = [[str(r["day"]), r["institution__code"], r["tx_count"], f"{float(r['total_amount'] or 0):.2f}"] for r in rows]
        return "Daily Transaction Report", headers, data

    if report_type == "monthly_transactions":
        qs = _apply_date_range(tx_qs, "timestamp", date_from, date_to)
        rows = list(
            qs.annotate(month=TruncMonth("timestamp"))
            .values("month", "institution__code")
            .annotate(tx_count=Count("id"), total_amount=Sum("amount"))
            .order_by("-month")[:100]
        )
        headers = ["Month", "Institution", "Transactions", "Total Volume (INR)"]
        data = [[r["month"].strftime("%Y-%m") if r["month"] else "", r["institution__code"], r["tx_count"], f"{float(r['total_amount'] or 0):.2f}"] for r in rows]
        return "Monthly Transaction Report", headers, data

    if report_type == "suspicious_transactions":
        qs = _apply_date_range(tx_qs.filter(risk_level__in=["MEDIUM", "HIGH", "CRITICAL"]), "timestamp", date_from, date_to).order_by("-fraud_risk_score")[:300]
        headers = ["Transaction ID", "Customer", "Institution", "Amount", "Currency", "Location", "Risk Score", "Risk Level", "Status", "Synthetic"]
        data = [
            [t.transaction_id, t.customer.customer_id, t.institution.code, f"{float(t.amount):.2f}", t.currency, t.origin_location, f"{t.fraud_risk_score:.1f}", t.risk_level, t.status, "Yes" if t.is_synthetic else "No"]
            for t in qs
        ]
        return "Suspicious Transaction Report", headers, data

    if report_type == "confirmed_fraud":
        qs = _apply_date_range(tx_qs.filter(fraud_classification=Transaction.CLASS_CONFIRMED_FRAUD), "timestamp", date_from, date_to).order_by("-timestamp")[:300]
        headers = ["Transaction ID", "Customer", "Institution", "Amount", "Timestamp", "Location", "Risk Score", "Status"]
        data = [
            [t.transaction_id, t.customer.customer_id, t.institution.code, f"{float(t.amount):.2f}", t.timestamp.strftime("%Y-%m-%d %H:%M"), t.origin_location, f"{t.fraud_risk_score:.1f}", t.status]
            for t in qs
        ]
        return "Confirmed Fraud Report", headers, data

    if report_type == "investigations":
        qs = _apply_date_range(inv_qs, "created_at", date_from, date_to).order_by("-created_at")[:300]
        headers = ["Case #", "Institution", "Transaction", "Customer", "Priority", "Status", "Outcome", "Assigned Officer", "Created"]
        data = [
            [i.case_number, i.institution.code, i.transaction.transaction_id, i.customer.customer_id, i.priority, i.status, i.outcome, i.assigned_officer.full_name if i.assigned_officer else "Unassigned", i.created_at.strftime("%Y-%m-%d")]
            for i in qs
        ]
        return "Investigation Case Report", headers, data

    if report_type == "customer_risk":
        qs = cust_qs.order_by("-avg_transaction_amount")[:300]
        headers = ["Customer ID", "Name", "Institution", "Risk Tier", "Flagged", "Avg Amount", "Max Amount", "Tx Count", "Home Location"]
        data = [
            [c.customer_id, c.full_name, c.institution.code, c.risk_tier, "Yes" if c.is_flagged else "No", f"{float(c.avg_transaction_amount):.2f}", f"{float(c.max_transaction_amount):.2f}", c.total_transactions, c.home_location]
            for c in qs
        ]
        return "Customer Risk Profile Report", headers, data

    if report_type == "institution_performance":
        inst_qs = Institution.objects.all() if (user.primary_role == ROLE_SUPER_ADMIN or user.is_superuser) else Institution.objects.filter(id=user.institution_id)
        headers = ["Code", "Institution Name", "Type", "Status", "Total Tx", "High/Critical Tx", "Open Cases", "Confirmed Fraud"]
        data = []
        for inst in inst_qs:
            t_qs = Transaction.objects.filter(institution=inst)
            data.append([
                inst.code,
                inst.name,
                inst.institution_type,
                inst.status,
                t_qs.count(),
                t_qs.filter(risk_level__in=["HIGH", "CRITICAL"]).count(),
                Investigation.objects.filter(institution=inst).exclude(status="RESOLVED").count(),
                t_qs.filter(fraud_classification=Transaction.CLASS_CONFIRMED_FRAUD).count(),
            ])
        return "Institution Performance Report", headers, data

    if report_type == "model_performance":
        evs = ModelEvaluationResult.objects.select_related("training_run").order_by("-created_at")[:50]
        headers = ["Model Type", "Version", "Split", "Samples", "Accuracy", "Precision", "Recall", "F1-Score", "ROC-AUC", "PR-AUC"]
        data = [
            [
                e.model_type,
                e.training_run.model_version,
                e.split_type,
                e.sample_count,
                f"{e.accuracy:.4f}" if e.accuracy is not None else "N/A",
                f"{e.precision:.4f}" if e.precision is not None else "N/A",
                f"{e.recall:.4f}" if e.recall is not None else "N/A",
                f"{e.f1_score:.4f}" if e.f1_score is not None else "N/A",
                f"{e.roc_auc:.4f}" if e.roc_auc is not None else "N/A",
                f"{e.pr_auc:.4f}" if e.pr_auc is not None else "N/A",
            ]
            for e in evs
        ]
        return "Model Performance Report", headers, data

    if report_type == "compliance_activity":
        qs = _apply_date_range(comp_qs, "created_at", date_from, date_to).order_by("-created_at")[:300]
        headers = ["Review Code", "Case #", "Institution", "AML Rating", "Decision", "Reg Reference", "Finalized", "Officer"]
        data = [
            [c.review_code, c.investigation.case_number, c.institution.code, c.aml_risk_rating, c.decision, c.regulatory_reference or "-", "Yes" if c.is_finalized else "No", c.compliance_officer.full_name if c.compliance_officer else "Pending"]
            for c in qs
        ]
        return "Compliance & AML Activity Report", headers, data

    # audit_activity
    audit_qs = AuditLog.objects.select_related("institution").all()
    if user.primary_role != ROLE_SUPER_ADMIN and not user.is_superuser:
        audit_qs = audit_qs.filter(institution_id=user.institution_id) if user.institution_id else audit_qs.filter(actor=user)
    audit_qs = _apply_date_range(audit_qs, "created_at", date_from, date_to).order_by("-created_at")[:300]
    headers = ["Timestamp", "Actor Email", "Role", "Action", "Resource", "Status", "IP Address"]
    data = [
        [a.created_at.strftime("%Y-%m-%d %H:%M:%S"), a.actor_email or "System", a.actor_role or "-", a.action, a.resource, a.status, a.ip_address or "-"]
        for a in audit_qs
    ]
    return "Audit Activity Report", headers, data


def export_csv_response(title: str, headers: list[str], data: list[list], filename: str) -> HttpResponse:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(headers)
    for row in data:
        writer.writerow(row)
    resp = HttpResponse(buf.getvalue(), content_type="text/csv")
    resp["Content-Disposition"] = f'attachment; filename="{filename}.csv"'
    return resp


def export_excel_response(title: str, headers: list[str], data: list[list], filename: str) -> HttpResponse:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Report"
    ws.append([title])
    ws["A1"].font = Font(bold=True, size=13, color="012371")
    ws.append([f"Generated: {timezone.now().strftime('%Y-%m-%d %H:%M:%S %Z')}"])
    ws.append([])
    ws.append(headers)
    header_fill = PatternFill(start_color="084AF3", end_color="084AF3", fill_type="solid")
    for cell in ws[4]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = header_fill
    for row in data:
        ws.append(row)
    for col in ws.columns:
        max_len = max((len(str(c.value or "")) for c in col), default=12)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 40)

    out = io.BytesIO()
    wb.save(out)
    out.seek(0)
    resp = HttpResponse(
        out.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    resp["Content-Disposition"] = f'attachment; filename="{filename}.xlsx"'
    return resp


def export_pdf_response(title: str, headers: list[str], data: list[list], filename: str) -> HttpResponse:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), topMargin=28, bottomMargin=28, leftMargin=24, rightMargin=24)
    styles = getSampleStyleSheet()
    elements = [
        Paragraph(f"<b>FraudGuard Enterprise — {title}</b>", styles["Title"]),
        Paragraph(f"Generated at {timezone.now().strftime('%Y-%m-%d %H:%M:%S')} | Confidential Compliance Output", styles["Normal"]),
        Spacer(1, 12),
    ]

    truncated_rows = [headers] + [[str(c)[:34] for c in row] for row in data[:120]]
    table = Table(truncated_rows, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#012371")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D1D5DB")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F6F7F8")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    elements.append(table)
    doc.build(elements)

    resp = HttpResponse(buf.getvalue(), content_type="application/pdf")
    resp["Content-Disposition"] = f'attachment; filename="{filename}.pdf"'
    return resp

# Exports use csv, openpyxl (styled header row), and reportlab (landscape A4 table)
