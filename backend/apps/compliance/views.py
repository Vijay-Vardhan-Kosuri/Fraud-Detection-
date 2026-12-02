from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.audit.utils import record_audit_log
from apps.compliance.models import ComplianceReview
from apps.compliance.serializers import ComplianceReviewSerializer
from apps.core.permissions import HasRBACPermission, scope_queryset_by_institution
from apps.detection.models import FraudAlert
from apps.investigations.models import Investigation, InvestigationHistory
from apps.notifications.utils import create_notification
from apps.transactions.models import Transaction


class ComplianceReviewViewSet(viewsets.ModelViewSet):
    serializer_class = ComplianceReviewSerializer
    permission_classes = [IsAuthenticated, HasRBACPermission]
    permission_map = {
        "list": "compliance.view",
        "retrieve": "compliance.view",
        "submit_decision": "compliance.decide",
    }
    filterset_fields = ["institution", "decision", "aml_risk_rating", "is_finalized"]
    search_fields = ["review_code", "investigation__case_number", "investigation__customer__customer_id", "regulatory_reference"]
    http_method_names = ["get", "post", "head", "options"]

    def get_queryset(self):
        qs = ComplianceReview.objects.select_related(
            "institution",
            "investigation",
            "investigation__transaction",
            "investigation__customer",
            "compliance_officer",
        ).all()
        return scope_queryset_by_institution(qs, self.request.user)

    @action(detail=True, methods=["post"])
    def submit_decision(self, request, pk=None):
        review = self.get_object()
        decision = request.data.get("decision")
        valid_decisions = {
            ComplianceReview.DECISION_APPROVED,
            ComplianceReview.DECISION_REJECTED,
            ComplianceReview.DECISION_SAR_FILED,
        }
        if decision not in valid_decisions:
            return Response({"detail": "Invalid compliance decision."}, status=status.HTTP_400_BAD_REQUEST)

        review.compliance_officer = request.user
        review.decision = decision
        review.decision_notes = request.data.get("decision_notes", review.decision_notes)
        review.regulatory_reference = request.data.get("regulatory_reference", review.regulatory_reference) or f"SAR-{timezone.now().strftime('%Y%m%d')}-{review.review_code[-4:]}"
        review.is_finalized = decision in (ComplianceReview.DECISION_APPROVED, ComplianceReview.DECISION_SAR_FILED)
        review.decided_at = timezone.now()
        if request.data.get("aml_indicators"):
            review.aml_indicators = request.data["aml_indicators"]
        review.save()

        inv = review.investigation
        old_status = inv.status
        if decision == ComplianceReview.DECISION_SAR_FILED:
            inv.status = Investigation.STATUS_RESOLVED
            inv.outcome = Investigation.OUTCOME_CONFIRMED_FRAUD
            inv.resolved_at = timezone.now()
            inv.transaction.fraud_classification = Transaction.CLASS_CONFIRMED_FRAUD
            inv.transaction.status = Transaction.STATUS_BLOCKED
            inv.transaction.save(update_fields=["fraud_classification", "status", "updated_at"])
            inv.customer.is_flagged = True
            inv.customer.risk_tier = "CRITICAL"
            inv.customer.save(update_fields=["is_flagged", "risk_tier", "updated_at"])
        elif decision == ComplianceReview.DECISION_APPROVED:
            inv.status = Investigation.STATUS_REVIEWED
            inv.resolved_at = timezone.now()
        elif decision == ComplianceReview.DECISION_REJECTED:
            inv.status = Investigation.STATUS_UNDER_INVESTIGATION

        inv.save()
        if inv.alert and decision in (ComplianceReview.DECISION_APPROVED, ComplianceReview.DECISION_SAR_FILED):
            inv.alert.status = FraudAlert.STATUS_RESOLVED
            inv.alert.save(update_fields=["status", "updated_at"])

        InvestigationHistory.objects.create(
            investigation=inv,
            actor=request.user,
            action=f"COMPLIANCE_{decision}",
            from_status=old_status,
            to_status=inv.status,
            comment=f"Compliance decision: {decision}. Ref: {review.regulatory_reference}. {review.decision_notes}",
        )
        record_audit_log(
            request=request,
            action="COMPLIANCE_DECISION",
            resource="ComplianceReview",
            resource_id=str(review.id),
            institution=review.institution,
            metadata={"decision": decision, "regulatory_reference": review.regulatory_reference},
        )
        if inv.assigned_officer:
            create_notification(
                recipient=inv.assigned_officer,
                institution=review.institution,
                category="COMPLIANCE_REVIEW",
                title=f"Compliance Decision Recorded: {review.review_code}",
                message=f"Compliance Officer marked {inv.case_number} as {decision} (Ref: {review.regulatory_reference}).",
                link=f"/investigations?case={inv.id}",
            )
        return Response(ComplianceReviewSerializer(review).data)
