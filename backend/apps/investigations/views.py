from pathlib import Path
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.models import User
from apps.audit.utils import record_audit_log
from apps.compliance.models import ComplianceReview
from apps.core.constants import ROLE_INVESTIGATION_OFFICER, ROLE_SUPER_ADMIN
from apps.core.permissions import HasRBACPermission, scope_queryset_by_institution
from apps.detection.models import FraudAlert
from apps.investigations.models import (
    Investigation,
    InvestigationEvidence,
    InvestigationHistory,
    InvestigationNote,
)
from apps.investigations.serializers import (
    InvestigationEvidenceSerializer,
    InvestigationNoteSerializer,
    InvestigationSerializer,
)
from apps.notifications.utils import create_notification
from apps.transactions.models import Transaction

ALLOWED_EVIDENCE_EXTS = {".pdf", ".png", ".jpg", ".jpeg", ".csv", ".txt", ".json", ".xlsx"}


class InvestigationViewSet(viewsets.ModelViewSet):
    serializer_class = InvestigationSerializer
    permission_classes = [IsAuthenticated, HasRBACPermission]
    permission_map = {
        "list": "investigations.view",
        "retrieve": "investigations.view",
        "create": "investigations.create",
        "update": "investigations.work",
        "partial_update": "investigations.work",
        "assign": "investigations.create",
        "update_status": "investigations.work",
        "add_note": "investigations.work",
        "upload_evidence": "investigations.work",
        "submit_decision": "investigations.work",
        "escalate": "investigations.escalate",
    }
    filterset_fields = ["institution", "priority", "status", "outcome", "assigned_officer"]
    search_fields = ["case_number", "transaction__transaction_id", "customer__customer_id", "findings_summary"]
    parser_classes = [JSONParser, MultiPartParser, FormParser]
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_queryset(self):
        qs = (
            Investigation.objects.select_related(
                "institution", "alert", "transaction", "customer", "assigned_officer", "created_by", "compliance_review"
            )
            .prefetch_related("notes__author", "evidence_items__uploaded_by", "history__actor")
            .all()
        )
        return scope_queryset_by_institution(qs, self.request.user)

    @action(detail=True, methods=["post"])
    def assign(self, request, pk=None):
        inv = self.get_object()
        officer_id = request.data.get("assigned_officer")
        officer = User.objects.filter(id=officer_id, is_active=True).first()
        if not officer:
            return Response({"detail": "Investigation officer not found."}, status=status.HTTP_404_NOT_FOUND)
        if officer.institution_id and officer.institution_id != inv.institution_id and request.user.primary_role != ROLE_SUPER_ADMIN:
            return Response({"detail": "Cannot assign across institutions."}, status=status.HTTP_403_FORBIDDEN)

        old_status = inv.status
        inv.assigned_officer = officer
        if inv.status == Investigation.STATUS_NEW_ALERT:
            inv.status = Investigation.STATUS_ASSIGNED
        inv.save()
        InvestigationHistory.objects.create(
            investigation=inv,
            actor=request.user,
            action="OFFICER_ASSIGNED",
            from_status=old_status,
            to_status=inv.status,
            comment=f"Assigned to {officer.full_name} ({officer.primary_role}).",
        )
        record_audit_log(
            request=request,
            action="INVESTIGATION_ASSIGNED",
            resource="Investigation",
            resource_id=str(inv.id),
            institution=inv.institution,
            metadata={"officer": officer.email},
        )
        create_notification(
            recipient=officer,
            institution=inv.institution,
            category="INVESTIGATION_ASSIGNMENT",
            severity="WARNING",
            title=f"Case {inv.case_number} Assigned",
            message=f"Investigation case {inv.case_number} has been assigned to you.",
            link=f"/investigations?case={inv.id}",
        )
        return Response(InvestigationSerializer(inv).data)

    @action(detail=True, methods=["post"])
    def update_status(self, request, pk=None):
        inv = self.get_object()
        new_status = request.data.get("status")
        valid_statuses = {c[0] for c in Investigation.STATUS_CHOICES}
        if new_status not in valid_statuses:
            return Response({"detail": "Invalid investigation status."}, status=status.HTTP_400_BAD_REQUEST)

        old_status = inv.status
        inv.status = new_status
        if request.data.get("priority"):
            inv.priority = request.data["priority"]
        if new_status == Investigation.STATUS_RESOLVED and not inv.resolved_at:
            inv.resolved_at = timezone.now()
        inv.save()

        InvestigationHistory.objects.create(
            investigation=inv,
            actor=request.user,
            action="STATUS_UPDATED",
            from_status=old_status,
            to_status=new_status,
            comment=request.data.get("comment", f"Status moved from {old_status} to {new_status}."),
        )
        record_audit_log(
            request=request,
            action="INVESTIGATION_STATUS_CHANGED",
            resource="Investigation",
            resource_id=str(inv.id),
            institution=inv.institution,
            metadata={"from": old_status, "to": new_status},
        )
        return Response(InvestigationSerializer(inv).data)

    @action(detail=True, methods=["post"])
    def add_note(self, request, pk=None):
        inv = self.get_object()
        content = str(request.data.get("content", "")).strip()
        if not content:
            return Response({"detail": "Note content cannot be empty."}, status=status.HTTP_400_BAD_REQUEST)
        note_type = str(request.data.get("note_type", "FINDING")).upper()
        note = InvestigationNote.objects.create(
            investigation=inv,
            author=request.user,
            note_type=note_type,
            content=content,
        )
        if inv.status in (Investigation.STATUS_NEW_ALERT, Investigation.STATUS_ASSIGNED):
            old_status = inv.status
            inv.status = Investigation.STATUS_UNDER_INVESTIGATION
            inv.save(update_fields=["status", "updated_at"])
            InvestigationHistory.objects.create(
                investigation=inv,
                actor=request.user,
                action="INVESTIGATION_STARTED",
                from_status=old_status,
                to_status=inv.status,
                comment="Investigation moved to Under Investigation upon note entry.",
            )
        return Response(InvestigationNoteSerializer(note).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def upload_evidence(self, request, pk=None):
        inv = self.get_object()
        title = str(request.data.get("title", "")).strip() or "Supporting Evidence"
        description = str(request.data.get("description", "")).strip()
        file_obj = request.FILES.get("file")

        file_name = ""
        file_size = 0
        if file_obj:
            ext = Path(file_obj.name).suffix.lower()
            if ext not in ALLOWED_EVIDENCE_EXTS:
                return Response({"detail": f"Disallowed evidence file extension '{ext}'."}, status=status.HTTP_400_BAD_REQUEST)
            if file_obj.size > 10 * 1024 * 1024:
                return Response({"detail": "Evidence file exceeds 10 MB limit."}, status=status.HTTP_400_BAD_REQUEST)
            file_name = file_obj.name[:255]
            file_size = file_obj.size

        ev = InvestigationEvidence.objects.create(
            investigation=inv,
            uploaded_by=request.user,
            title=title,
            description=description,
            file=file_obj,
            file_name=file_name,
            file_size=file_size,
        )
        InvestigationHistory.objects.create(
            investigation=inv,
            actor=request.user,
            action="EVIDENCE_ATTACHED",
            from_status=inv.status,
            to_status=inv.status,
            comment=f"Attached evidence: {title}" + (f" ({file_name})" if file_name else ""),
        )
        record_audit_log(
            request=request,
            action="INVESTIGATION_EVIDENCE_UPLOADED",
            resource="InvestigationEvidence",
            resource_id=str(ev.id),
            institution=inv.institution,
        )
        return Response(InvestigationEvidenceSerializer(ev).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def escalate(self, request, pk=None):
        inv = self.get_object()
        reason = str(request.data.get("reason", "")).strip() or "Escalated for Compliance / AML regulatory review."
        old_status = inv.status
        inv.status = Investigation.STATUS_ESCALATED
        inv.outcome = Investigation.OUTCOME_ESCALATED_COMPLIANCE
        if request.data.get("findings_summary"):
            inv.findings_summary = request.data["findings_summary"]
        inv.save()

        review, created = ComplianceReview.objects.get_or_create(
            investigation=inv,
            defaults={
                "review_code": f"CMP-{str(inv.id)[:8].upper()}",
                "institution": inv.institution,
                "aml_indicators": request.data.get("aml_indicators", ["Escalated Fraud Investigation", "Unusual Transaction Pattern"]),
                "aml_risk_rating": inv.priority,
            },
        )
        if inv.alert:
            inv.alert.status = FraudAlert.STATUS_ESCALATED
            inv.alert.save(update_fields=["status", "updated_at"])

        InvestigationHistory.objects.create(
            investigation=inv,
            actor=request.user,
            action="ESCALATED_TO_COMPLIANCE",
            from_status=old_status,
            to_status=inv.status,
            comment=reason,
        )
        record_audit_log(
            request=request,
            action="INVESTIGATION_ESCALATED",
            resource="Investigation",
            resource_id=str(inv.id),
            institution=inv.institution,
            metadata={"compliance_review_code": review.review_code},
        )
        create_notification(
            institution=inv.institution,
            roles=["COMPLIANCE_OFFICER"],
            category="ESCALATION",
            severity="CRITICAL",
            title=f"Escalated Case {inv.case_number} Requires AML Review",
            message=f"{reason} (Amount: ₹{float(inv.transaction.amount):,.2f}).",
            link="/compliance",
        )
        return Response(InvestigationSerializer(inv).data)

    @action(detail=True, methods=["post"])
    def submit_decision(self, request, pk=None):
        inv = self.get_object()
        outcome = request.data.get("outcome")
        valid_outcomes = {c[0] for c in Investigation.OUTCOME_CHOICES}
        if outcome not in valid_outcomes or outcome == Investigation.OUTCOME_PENDING:
            return Response({"detail": "Please provide a valid investigation outcome."}, status=status.HTTP_400_BAD_REQUEST)

        if outcome == Investigation.OUTCOME_ESCALATED_COMPLIANCE:
            return self.escalate(request, pk=pk)

        old_status = inv.status
        inv.outcome = outcome
        inv.findings_summary = request.data.get("findings_summary", inv.findings_summary)
        inv.final_report = request.data.get("final_report", inv.final_report)
        inv.status = Investigation.STATUS_RESOLVED
        inv.resolved_at = timezone.now()
        inv.save()

        tx = inv.transaction
        if outcome == Investigation.OUTCOME_CONFIRMED_FRAUD:
            tx.fraud_classification = Transaction.CLASS_CONFIRMED_FRAUD
            tx.status = Transaction.STATUS_BLOCKED
            tx.ground_truth_label = 1
            tx.save(update_fields=["fraud_classification", "status", "ground_truth_label", "updated_at"])
            inv.customer.is_flagged = True
            inv.customer.risk_tier = "CRITICAL"
            inv.customer.save(update_fields=["is_flagged", "risk_tier", "updated_at"])
        elif outcome == Investigation.OUTCOME_LEGITIMATE:
            tx.fraud_classification = Transaction.CLASS_LEGITIMATE
            tx.status = Transaction.STATUS_COMPLETED
            tx.ground_truth_label = 0
            tx.save(update_fields=["fraud_classification", "status", "ground_truth_label", "updated_at"])

        if inv.alert:
            inv.alert.status = FraudAlert.STATUS_RESOLVED
            inv.alert.reviewed_by = request.user
            inv.alert.reviewed_at = timezone.now()
            inv.alert.save(update_fields=["status", "reviewed_by", "reviewed_at", "updated_at"])

        InvestigationHistory.objects.create(
            investigation=inv,
            actor=request.user,
            action="DECISION_SUBMITTED",
            from_status=old_status,
            to_status=inv.status,
            comment=f"Outcome: {outcome}. {inv.findings_summary[:180]}",
        )
        record_audit_log(
            request=request,
            action="INVESTIGATION_DECISION",
            resource="Investigation",
            resource_id=str(inv.id),
            institution=inv.institution,
            metadata={"outcome": outcome, "case_number": inv.case_number},
        )
        return Response(InvestigationSerializer(inv).data)

# InvestigationViewSet syncs ground_truth_label and customer.is_flagged on final decision
