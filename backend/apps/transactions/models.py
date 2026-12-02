from django.db import models
from apps.core.models import TimeStampedModel


class Customer(TimeStampedModel):
    RISK_LOW = "LOW"
    RISK_MEDIUM = "MEDIUM"
    RISK_HIGH = "HIGH"
    RISK_CRITICAL = "CRITICAL"

    RISK_TIERS = [
        (RISK_LOW, "Low Risk"),
        (RISK_MEDIUM, "Medium Risk"),
        (RISK_HIGH, "High Risk"),
        (RISK_CRITICAL, "Critical Risk"),
    ]

    institution = models.ForeignKey(
        "institutions.Institution",
        on_delete=models.CASCADE,
        related_name="customers",
    )
    customer_id = models.CharField(max_length=64, db_index=True)
    full_name = models.CharField(max_length=150, blank=True)
    email = models.EmailField(blank=True)
    segment = models.CharField(max_length=64, default="RETAIL")
    home_location = models.CharField(max_length=120, default="Mumbai, IN")
    account_age_days = models.PositiveIntegerField(default=365)

    # Computed behavioral baseline metrics
    avg_transaction_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    max_transaction_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    min_transaction_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    std_transaction_amount = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    total_transactions = models.PositiveIntegerField(default=0)
    preferred_locations = models.JSONField(default=list)
    preferred_merchants = models.JSONField(default=list)
    preferred_payment_methods = models.JSONField(default=list)
    known_devices = models.JSONField(default=list)
    risk_tier = models.CharField(max_length=16, choices=RISK_TIERS, default=RISK_LOW, db_index=True)
    is_flagged = models.BooleanField(default=False, db_index=True)
    is_synthetic = models.BooleanField(default=False, db_index=True)

    class Meta:
        db_table = "customers"
        unique_together = ("institution", "customer_id")
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.customer_id} ({self.institution.code})"


class BankAccount(TimeStampedModel):
    ACCOUNT_CHECKING = "CHECKING"
    ACCOUNT_SAVINGS = "SAVINGS"
    ACCOUNT_BUSINESS = "BUSINESS"
    ACCOUNT_WALLET = "WALLET"

    ACCOUNT_TYPES = [
        (ACCOUNT_CHECKING, "Checking"),
        (ACCOUNT_SAVINGS, "Savings"),
        (ACCOUNT_BUSINESS, "Business"),
        (ACCOUNT_WALLET, "Digital Wallet"),
    ]

    institution = models.ForeignKey(
        "institutions.Institution",
        on_delete=models.CASCADE,
        related_name="bank_accounts",
    )
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name="bank_accounts")
    account_number_masked = models.CharField(max_length=32)
    account_type = models.CharField(max_length=24, choices=ACCOUNT_TYPES, default=ACCOUNT_SAVINGS)
    currency = models.CharField(max_length=8, default="INR")
    opened_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=24, default="ACTIVE")

    class Meta:
        db_table = "bank_accounts"
        unique_together = ("institution", "customer", "account_number_masked")


class TransactionImport(TimeStampedModel):
    STATUS_PROCESSING = "PROCESSING"
    STATUS_COMPLETED = "COMPLETED"
    STATUS_PARTIAL = "PARTIAL"
    STATUS_FAILED = "FAILED"

    institution = models.ForeignKey(
        "institutions.Institution",
        on_delete=models.CASCADE,
        related_name="transaction_imports",
    )
    uploaded_by = models.ForeignKey(
        "accounts.User",
        null=True,
        on_delete=models.SET_NULL,
        related_name="transaction_imports",
    )
    file_name = models.CharField(max_length=255)
    file_format = models.CharField(max_length=16, default="CSV")
    total_rows = models.PositiveIntegerField(default=0)
    imported_rows = models.PositiveIntegerField(default=0)
    duplicate_rows = models.PositiveIntegerField(default=0)
    invalid_rows = models.PositiveIntegerField(default=0)
    alerts_generated = models.PositiveIntegerField(default=0)
    column_mapping = models.JSONField(default=dict)
    validation_errors = models.JSONField(default=list)
    status = models.CharField(max_length=24, default=STATUS_COMPLETED)
    is_synthetic = models.BooleanField(default=False)

    class Meta:
        db_table = "transaction_imports"
        ordering = ["-created_at"]


class Transaction(TimeStampedModel):
    STATUS_PENDING = "PENDING"
    STATUS_COMPLETED = "COMPLETED"
    STATUS_FAILED = "FAILED"
    STATUS_FLAGGED = "FLAGGED"
    STATUS_BLOCKED = "BLOCKED"

    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_COMPLETED, "Completed"),
        (STATUS_FAILED, "Failed"),
        (STATUS_FLAGGED, "Flagged"),
        (STATUS_BLOCKED, "Blocked"),
    ]

    CLASS_LEGITIMATE = "LEGITIMATE"
    CLASS_SUSPICIOUS = "SUSPICIOUS"
    CLASS_CONFIRMED_FRAUD = "CONFIRMED_FRAUD"
    CLASS_UNANALYZED = "UNANALYZED"

    FRAUD_CLASSES = [
        (CLASS_UNANALYZED, "Unanalyzed"),
        (CLASS_LEGITIMATE, "Legitimate"),
        (CLASS_SUSPICIOUS, "Suspicious"),
        (CLASS_CONFIRMED_FRAUD, "Confirmed Fraud"),
    ]

    RISK_LOW = "LOW"
    RISK_MEDIUM = "MEDIUM"
    RISK_HIGH = "HIGH"
    RISK_CRITICAL = "CRITICAL"

    RISK_LEVELS = [
        (RISK_LOW, "Low Risk"),
        (RISK_MEDIUM, "Medium Risk"),
        (RISK_HIGH, "High Risk"),
        (RISK_CRITICAL, "Critical Risk"),
    ]

    institution = models.ForeignKey(
        "institutions.Institution",
        on_delete=models.CASCADE,
        related_name="transactions",
    )
    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE,
        related_name="transactions",
    )
    bank_account = models.ForeignKey(
        BankAccount,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="transactions",
    )
    import_batch = models.ForeignKey(
        TransactionImport,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="transactions",
    )

    transaction_id = models.CharField(max_length=80, db_index=True)
    amount = models.DecimalField(max_digits=14, decimal_places=2, db_index=True)
    currency = models.CharField(max_length=8, default="INR")
    timestamp = models.DateTimeField(db_index=True)
    transaction_type = models.CharField(max_length=48, db_index=True)
    payment_method = models.CharField(max_length=48, db_index=True)
    merchant_category = models.CharField(max_length=80, db_index=True)
    merchant_name = models.CharField(max_length=120, blank=True)
    origin_location = models.CharField(max_length=120, db_index=True)
    destination_location = models.CharField(max_length=120, blank=True)
    device_id = models.CharField(max_length=80, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    account_age_days = models.PositiveIntegerField(default=365)
    customer_historical_avg = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    status = models.CharField(max_length=24, choices=STATUS_CHOICES, default=STATUS_COMPLETED, db_index=True)
    is_failed_attempt = models.BooleanField(default=False)

    # Risk & ML outputs
    fraud_risk_score = models.FloatField(default=0.0, db_index=True)
    risk_level = models.CharField(max_length=16, choices=RISK_LEVELS, default=RISK_LOW, db_index=True)
    fraud_classification = models.CharField(
        max_length=24, choices=FRAUD_CLASSES, default=CLASS_UNANALYZED, db_index=True
    )

    # Optional ground-truth label for supervised ML training/evaluation (null for unlabeled production records)
    ground_truth_label = models.SmallIntegerField(null=True, blank=True, db_index=True)
    is_synthetic = models.BooleanField(default=False, db_index=True)

    class Meta:
        db_table = "transactions"
        unique_together = ("institution", "transaction_id")
        ordering = ["-timestamp"]
        indexes = [
            models.Index(fields=["institution", "timestamp"]),
            models.Index(fields=["institution", "risk_level"]),
            models.Index(fields=["customer", "timestamp"]),
        ]

    def __str__(self):
        return f"{self.transaction_id} ({self.amount} {self.currency})"

# Composite indexes for fast ledger filtering and customer baseline lookups
