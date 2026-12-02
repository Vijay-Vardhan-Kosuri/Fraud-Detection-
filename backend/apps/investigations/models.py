from django.db import models
from apps.core.models import TimeStampedModel


class Investigation(TimeStampedModel):
    STATUS_NEW_ALERT = "NEW_ALERT"
    STATUS_ASSIGNED = "ASSIGNED"
    STATUS_UNDER_INVESTIGATION = "UNDER_INVESTIGATION"
    STATUS_ESCALATED = "ESCALATED"
    STATUS_REVIEWED = "REVIEWED"
    STATUS_RESOLVED = "RESOLVED"

    STATUS_CHOICES = [
        (STATUS_NEW_ALERT, "New Alert"),
        (STATUS_ASSIGNED, "Assigned"),
        (STATUS_UNDER_INVESTIGATION, "Under Investigation"),
        (STATUS_ESCALATED, "Escalated"),
        (STATUS_REVIEWED, "Reviewed"),
        (STATUS_RESOLVED, "Resolved"),
    ]

    OUTCOME_PENDING = "PENDING"
    OUTCOME_CONFIRMED_FRAUD = "CONFIRMED_FRAUD"
    OUTCOME_LEGITIMATE = "LEGITIMATE_TRANSACTION"
    OUTCOME_INCONCLUSIVE = "INCONCLUSIVE"
    OUTCOME_ESCALATED_COMPLIANCE = "ESCALATED_COMPLIANCE"

    OUTCOME_CHOICES = [
        (OUTCOME_PENDING, "Pending Decision"),
        (OUTCOME_CONFIRMED_FRAUD, "Confirmed Fraud"),
        (OUTCOME_LEGITIMATE, "Legitimate Transaction"),
        (OUTCOME_INCONCLUSIVE, "Inconclusive"),
        (OUTCOME_ESCALATED_COMPLIANCE, "Escalated for Compliance Review"),
    ]

    PRIORITY_LOW = "LOW"
    PRIORITY_MEDIUM = "MEDIUM"
    PRIORITY_HIGH = "HIGH"
    PRIORITY_CRITICAL = "CRITICAL"

    PRIORITY_CHOICES = [
        (PRIORITY_LOW, "Low"),
        (PRIORITY_MEDIUM, "Medium"),
        (PRIORITY_HIGH, "High"),
        (PRIORITY_CRITICAL, "Critical"),
    ]

    case_number = models.CharField(max_length=40, unique=True, db_index=True)
    institution = models.ForeignKey(
        "institutions.Institution",
        on_delete=models.CASCADE,
        related_name="investigations",
    )
    alert = models.OneToOneField(
        "detection.FraudAlert",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="investigation",
    )
    transaction = models.ForeignKey(
        "transactions.Transaction",
        on_delete=models.CASCADE,
        related_name="investigations",
    )
    customer = models.ForeignKey(
        "transactions.Customer",
        on_delete=models.CASCADE,
        related_name="investigations",
    )
    assigned_officer = models.ForeignKey(
        "accounts.User",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="assigned_investigations",
    )
    created_by = models.ForeignKey(
        "accounts.User",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="created_investigations",
    )
    priority = models.CharField(max_length=16, choices=PRIORITY_CHOICES, default=PRIORITY_HIGH, db_index=True)
    status = models.CharField(max_length=32, choices=STATUS_CHOICES, default=STATUS_ASSIGNED, db_index=True)
    outcome = models.CharField(max_length=32, choices=OUTCOME_CHOICES, default=OUTCOME_PENDING, db_index=True)
    detection_explanation = models.TextField(blank=True)
    findings_summary = models.TextField(blank=True)
    recommended_action = models.CharField(max_length=80, blank=True)
    final_report = models.TextField(blank=True)
    due_date = models.DateTimeField(null=True, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "investigations"
        ordering = ["-created_at"]


class InvestigationNote(TimeStampedModel):
    investigation = models.ForeignKey(
        Investigation,
        on_delete=models.CASCADE,
        related_name="notes",
    )
    author = models.ForeignKey(
        "accounts.User",
        null=True,
        on_delete=models.SET_NULL,
        related_name="investigation_notes",
    )
    note_type = models.CharField(max_length=32, default="FINDING")
    content = models.TextField()

    class Meta:
        db_table = "investigation_notes"
        ordering = ["-created_at"]


class InvestigationEvidence(TimeStampedModel):
    investigation = models.ForeignKey(
        Investigation,
        on_delete=models.CASCADE,
        related_name="evidence_items",
    )
    uploaded_by = models.ForeignKey(
        "accounts.User",
        null=True,
        on_delete=models.SET_NULL,
        related_name="uploaded_evidence",
    )
    title = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    file = models.FileField(upload_to="evidence/%Y/%m/", null=True, blank=True)
    file_name = models.CharField(max_length=255, blank=True)
    file_size = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "investigation_evidence"
        ordering = ["-created_at"]


class InvestigationHistory(TimeStampedModel):
    investigation = models.ForeignKey(
        Investigation,
        on_delete=models.CASCADE,
        related_name="history",
    )
    actor = models.ForeignKey(
        "accounts.User",
        null=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )
    action = models.CharField(max_length=80)
    from_status = models.CharField(max_length=32, blank=True)
    to_status = models.CharField(max_length=32, blank=True)
    comment = models.TextField(blank=True)

    class Meta:
        db_table = "investigation_history"
        ordering = ["created_at"]

# Immutable case timeline tracked via InvestigationHistory
