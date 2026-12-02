from rest_framework import serializers
from apps.compliance.models import ComplianceReview


class ComplianceReviewSerializer(serializers.ModelSerializer):
    institution_name = serializers.CharField(source="institution.name", read_only=True)
    case_number = serializers.CharField(source="investigation.case_number", read_only=True)
    investigation_status = serializers.CharField(source="investigation.status", read_only=True)
    investigation_findings = serializers.CharField(source="investigation.findings_summary", read_only=True)
    transaction_code = serializers.CharField(source="investigation.transaction.transaction_id", read_only=True)
    transaction_amount = serializers.DecimalField(
        source="investigation.transaction.amount", max_digits=14, decimal_places=2, read_only=True
    )
    transaction_currency = serializers.CharField(source="investigation.transaction.currency", read_only=True)
    fraud_risk_score = serializers.FloatField(source="investigation.transaction.fraud_risk_score", read_only=True)
    customer_code = serializers.CharField(source="investigation.customer.customer_id", read_only=True)
    customer_name = serializers.CharField(source="investigation.customer.full_name", read_only=True)
    compliance_officer_name = serializers.CharField(source="compliance_officer.full_name", read_only=True, default="")

    class Meta:
        model = ComplianceReview
        fields = [
            "id",
            "review_code",
            "institution",
            "institution_name",
            "investigation",
            "case_number",
            "investigation_status",
            "investigation_findings",
            "transaction_code",
            "transaction_amount",
            "transaction_currency",
            "fraud_risk_score",
            "customer_code",
            "customer_name",
            "compliance_officer",
            "compliance_officer_name",
            "aml_indicators",
            "aml_risk_rating",
            "decision",
            "decision_notes",
            "regulatory_reference",
            "is_finalized",
            "decided_at",
            "created_at",
            "updated_at",
        ]
