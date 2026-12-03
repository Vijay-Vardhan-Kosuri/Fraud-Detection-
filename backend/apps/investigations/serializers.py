from rest_framework import serializers
from apps.investigations.models import (
    Investigation,
    InvestigationEvidence,
    InvestigationHistory,
    InvestigationNote,
)


class InvestigationNoteSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source="author.full_name", read_only=True, default="System")
    author_role = serializers.CharField(source="author.primary_role", read_only=True, default="")

    class Meta:
        model = InvestigationNote
        fields = ["id", "investigation", "author", "author_name", "author_role", "note_type", "content", "created_at"]


class InvestigationEvidenceSerializer(serializers.ModelSerializer):
    uploaded_by_name = serializers.CharField(source="uploaded_by.full_name", read_only=True, default="")

    class Meta:
        model = InvestigationEvidence
        fields = ["id", "investigation", "uploaded_by", "uploaded_by_name", "title", "description", "file", "file_name", "file_size", "created_at"]


class InvestigationHistorySerializer(serializers.ModelSerializer):
    actor_name = serializers.CharField(source="actor.full_name", read_only=True, default="System")
    actor_role = serializers.CharField(source="actor.primary_role", read_only=True, default="")

    class Meta:
        model = InvestigationHistory
        fields = ["id", "action", "from_status", "to_status", "comment", "actor_name", "actor_role", "created_at"]


class InvestigationSerializer(serializers.ModelSerializer):
    institution_name = serializers.CharField(source="institution.name", read_only=True)
    transaction_code = serializers.CharField(source="transaction.transaction_id", read_only=True)
    transaction_amount = serializers.DecimalField(source="transaction.amount", max_digits=14, decimal_places=2, read_only=True)
    transaction_currency = serializers.CharField(source="transaction.currency", read_only=True)
    fraud_risk_score = serializers.FloatField(source="transaction.fraud_risk_score", read_only=True)
    customer_code = serializers.CharField(source="customer.customer_id", read_only=True)
    customer_name = serializers.CharField(source="customer.full_name", read_only=True)
    assigned_officer_name = serializers.CharField(source="assigned_officer.full_name", read_only=True, default="")
    created_by_name = serializers.CharField(source="created_by.full_name", read_only=True, default="")
    alert_code = serializers.CharField(source="alert.alert_code", read_only=True, default="")
    notes = InvestigationNoteSerializer(many=True, read_only=True)
    evidence_items = InvestigationEvidenceSerializer(many=True, read_only=True)
    history = InvestigationHistorySerializer(many=True, read_only=True)
    compliance_review_id = serializers.SerializerMethodField()
    compliance_decision = serializers.SerializerMethodField()

    class Meta:
        model = Investigation
        fields = [
            "id",
            "case_number",
            "institution",
            "institution_name",
            "alert",
            "alert_code",
            "transaction",
            "transaction_code",
            "transaction_amount",
            "transaction_currency",
            "fraud_risk_score",
            "customer",
            "customer_code",
            "customer_name",
            "assigned_officer",
            "assigned_officer_name",
            "created_by",
            "created_by_name",
            "priority",
            "status",
            "outcome",
            "detection_explanation",
            "findings_summary",
            "recommended_action",
            "final_report",
            "due_date",
            "resolved_at",
            "notes",
            "evidence_items",
            "history",
            "compliance_review_id",
            "compliance_decision",
            "created_at",
            "updated_at",
        ]

    def get_compliance_review_id(self, obj):
        cr = getattr(obj, "compliance_review", None)
        return str(cr.id) if cr else None

    def get_compliance_decision(self, obj):
        cr = getattr(obj, "compliance_review", None)
        return cr.decision if cr else None

# InvestigationSerializer nests notes, evidence_items, history timeline, and compliance status
