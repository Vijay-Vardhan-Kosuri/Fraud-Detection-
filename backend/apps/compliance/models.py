from django.db import models
from apps.core.models import TimeStampedModel


class ComplianceReview(TimeStampedModel):
    DECISION_PENDING = "PENDING"
    DECISION_APPROVED = "APPROVED"
    DECISION_REJECTED = "REJECTED"
    DECISION_SAR_FILED = "SAR_FILED"

    DECISIONS = [
        (DECISION_PENDING, "Pending Compliance Review"),
        (DECISION_APPROVED, "Approved Investigation Outcome"),
        (DECISION_REJECTED, "Rejected — Re-investigation Required"),
        (DECISION_SAR_FILED, "Suspicious Activity Report (SAR) Finalized"),
    ]

    review_code = models.CharField(max_length=40, unique=True, db_index=True)
    institution = models.ForeignKey(
        "institutions.Institution",
        on_delete=models.CASCADE,
        related_name="compliance_reviews",
    )
    investigation = models.OneToOneField(
        "investigations.Investigation",
        on_delete=models.CASCADE,
        related_name="compliance_review",
    )
    compliance_officer = models.ForeignKey(
        "accounts.User",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="compliance_reviews",
    )
    aml_indicators = models.JSONField(default=list)
    aml_risk_rating = models.CharField(max_length=24, default="HIGH")
    decision = models.CharField(max_length=24, choices=DECISIONS, default=DECISION_PENDING, db_index=True)
    decision_notes = models.TextField(blank=True)
    regulatory_reference = models.CharField(max_length=100, blank=True)
    is_finalized = models.BooleanField(default=False, db_index=True)
    decided_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "compliance_reviews"
        ordering = ["-created_at"]

# SAR regulatory record linked 1:1 with escalated Investigation
