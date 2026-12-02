from django.db import models
from apps.core.models import TimeStampedModel


class Notification(TimeStampedModel):
    CATEGORY_ALERT = "CRITICAL_ALERT"
    CATEGORY_ASSIGNMENT = "INVESTIGATION_ASSIGNMENT"
    CATEGORY_ESCALATION = "ESCALATION"
    CATEGORY_COMPLIANCE = "COMPLIANCE_REVIEW"
    CATEGORY_IMPORT = "IMPORT_COMPLETED"
    CATEGORY_MODEL = "MODEL_TRAINING"
    CATEGORY_ADMIN = "ADMIN_CHANGE"

    CATEGORY_CHOICES = [
        (CATEGORY_ALERT, "Critical Fraud Alert"),
        (CATEGORY_ASSIGNMENT, "Investigation Assignment"),
        (CATEGORY_ESCALATION, "Case Escalation"),
        (CATEGORY_COMPLIANCE, "Compliance Review Request"),
        (CATEGORY_IMPORT, "Transaction Import"),
        (CATEGORY_MODEL, "Model Training"),
        (CATEGORY_ADMIN, "Administrative Change"),
    ]

    SEVERITY_INFO = "INFO"
    SEVERITY_WARNING = "WARNING"
    SEVERITY_CRITICAL = "CRITICAL"

    recipient = models.ForeignKey(
        "accounts.User",
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    institution = models.ForeignKey(
        "institutions.Institution",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    category = models.CharField(max_length=40, choices=CATEGORY_CHOICES, db_index=True)
    severity = models.CharField(max_length=16, default=SEVERITY_INFO)
    title = models.CharField(max_length=180)
    message = models.TextField()
    link = models.CharField(max_length=255, blank=True)
    is_read = models.BooleanField(default=False, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "notifications"
        ordering = ["-created_at"]

# Per-user notification status tracks unread counts and read_at timestamps
