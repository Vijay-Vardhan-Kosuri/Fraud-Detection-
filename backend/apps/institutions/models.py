from django.db import models
from apps.core.models import TimeStampedModel


class Institution(TimeStampedModel):
    TYPE_BANK = "BANK"
    TYPE_FINTECH = "FINTECH"
    TYPE_PSP = "PSP"
    TYPE_NBFC = "NBFC"

    INSTITUTION_TYPES = [
        (TYPE_BANK, "Commercial Bank"),
        (TYPE_FINTECH, "Fintech"),
        (TYPE_PSP, "Payment Service Provider"),
        (TYPE_NBFC, "NBFC / Credit Institution"),
    ]

    STATUS_ACTIVE = "ACTIVE"
    STATUS_SUSPENDED = "SUSPENDED"
    STATUS_ONBOARDING = "ONBOARDING"

    STATUS_CHOICES = [
        (STATUS_ACTIVE, "Active"),
        (STATUS_SUSPENDED, "Suspended"),
        (STATUS_ONBOARDING, "Onboarding"),
    ]

    name = models.CharField(max_length=160, unique=True)
    code = models.CharField(max_length=32, unique=True, db_index=True)
    institution_type = models.CharField(max_length=24, choices=INSTITUTION_TYPES, default=TYPE_BANK)
    country = models.CharField(max_length=64, default="India")
    regulatory_license = models.CharField(max_length=100, blank=True)
    contact_email = models.EmailField()
    contact_phone = models.CharField(max_length=32, blank=True)
    default_currency = models.CharField(max_length=8, default="INR")
    risk_threshold_medium = models.IntegerField(default=30)
    risk_threshold_high = models.IntegerField(default=60)
    risk_threshold_critical = models.IntegerField(default=80)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_ACTIVE, db_index=True)

    class Meta:
        db_table = "institutions"
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.code})"

# Tenant boundary root entity: risk_threshold_medium < high < critical
