from django.db import models
from apps.core.models import TimeStampedModel


class FraudDetectionRule(TimeStampedModel):
    RULE_HIGH_AMOUNT = "HIGH_AMOUNT_RATIO"
    RULE_VELOCITY = "HIGH_VELOCITY"
    RULE_UNUSUAL_LOCATION = "UNUSUAL_LOCATION"
    RULE_SUDDEN_SPIKE = "SUDDEN_SPENDING_SPIKE"
    RULE_FAILED_ATTEMPTS = "MULTIPLE_FAILED_ATTEMPTS"
    RULE_FLAGGED_ACCOUNT = "FLAGGED_ACCOUNT"
    RULE_NEW_DEVICE_IP = "UNUSUAL_DEVICE_OR_IP"
    RULE_NIGHT_HIGH_VALUE = "OFF_HOURS_HIGH_VALUE"

    RULE_TYPES = [
        (RULE_HIGH_AMOUNT, "Amount Exceeds Customer Baseline Ratio"),
        (RULE_VELOCITY, "Multiple Transactions Within Short Window"),
        (RULE_UNUSUAL_LOCATION, "Unusual Geographic Location"),
        (RULE_SUDDEN_SPIKE, "Sudden Z-Score Spending Increase"),
        (RULE_FAILED_ATTEMPTS, "Multiple Failed Payment Attempts"),
        (RULE_FLAGGED_ACCOUNT, "Previously Flagged Account / Customer"),
        (RULE_NEW_DEVICE_IP, "Unrecognized Device or IP Change"),
        (RULE_NIGHT_HIGH_VALUE, "Off-Hours High-Value Transfer"),
    ]

    SEVERITY_LOW = "LOW"
    SEVERITY_MEDIUM = "MEDIUM"
    SEVERITY_HIGH = "HIGH"
    SEVERITY_CRITICAL = "CRITICAL"

    SEVERITIES = [
        (SEVERITY_LOW, "Low"),
        (SEVERITY_MEDIUM, "Medium"),
        (SEVERITY_HIGH, "High"),
        (SEVERITY_CRITICAL, "Critical"),
    ]

    institution = models.ForeignKey(
        "institutions.Institution",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="detection_rules",
        help_text="Null means global platform rule.",
    )
    name = models.CharField(max_length=140)
    rule_type = models.CharField(max_length=48, choices=RULE_TYPES, db_index=True)
    description = models.TextField()
    condition_config = models.JSONField(default=dict)
    threshold_value = models.FloatField(default=3.0)
    min_global_limit = models.FloatField(default=1.0)
    max_global_limit = models.FloatField(default=100.0)
    severity = models.CharField(max_length=16, choices=SEVERITIES, default=SEVERITY_HIGH)
    weight_points = models.FloatField(default=20.0)
    is_enabled = models.BooleanField(default=True, db_index=True)
    created_by = models.ForeignKey(
        "accounts.User",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )

    class Meta:
        db_table = "fraud_detection_rules"
        ordering = ["-severity", "name"]

    def __str__(self):
        scope = self.institution.code if self.institution else "GLOBAL"
        return f"[{scope}] {self.name}"


class ModelConfiguration(TimeStampedModel):
    MODEL_ISOLATION_FOREST = "ISOLATION_FOREST"
    MODEL_RANDOM_FOREST = "RANDOM_FOREST"
    MODEL_XGBOOST = "XGBOOST"
    MODEL_COMBINED = "COMBINED_ENSEMBLE"

    MODEL_TYPES = [
        (MODEL_ISOLATION_FOREST, "Isolation Forest (Unsupervised)"),
        (MODEL_RANDOM_FOREST, "Random Forest (Supervised)"),
        (MODEL_XGBOOST, "XGBoost (Supervised)"),
        (MODEL_COMBINED, "Combined Fraud Detection Engine"),
    ]

    name = models.CharField(max_length=120, unique=True)
    model_type = models.CharField(max_length=32, choices=MODEL_TYPES, unique=True)
    is_active = models.BooleanField(default=True, db_index=True)
    requires_labeled_data = models.BooleanField(default=False)
    hyperparameters = models.JSONField(default=dict)
    aggregation_weights = models.JSONField(
        default=dict,
        help_text="Weights for rule_engine, isolation_forest, random_forest, xgboost",
    )
    aggregation_method = models.CharField(
        max_length=64,
        default="CALIBRATED_WEIGHTED_MAX_BOOST",
    )
    use_smote = models.BooleanField(default=True)
    class_weight = models.CharField(max_length=32, default="balanced")
    threshold_medium = models.FloatField(default=30.0)
    threshold_high = models.FloatField(default=60.0)
    threshold_critical = models.FloatField(default=80.0)
    updated_by = models.ForeignKey(
        "accounts.User",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )

    class Meta:
        db_table = "model_configurations"
        ordering = ["model_type"]


class ModelTrainingRun(TimeStampedModel):
    STATUS_RUNNING = "RUNNING"
    STATUS_COMPLETED = "COMPLETED"
    STATUS_FAILED = "FAILED"
    STATUS_NO_LABELED_DATA = "NO_LABELED_DATA"

    model_type = models.CharField(max_length=32, db_index=True)
    model_version = models.CharField(max_length=64)
    status = models.CharField(max_length=24, default=STATUS_COMPLETED, db_index=True)
    dataset_size = models.PositiveIntegerField(default=0)
    labeled_count = models.PositiveIntegerField(default=0)
    fraud_count = models.PositiveIntegerField(default=0)
    split_strategy = models.CharField(max_length=120, default="Stratified 70/15/15 Train/Val/Test")
    smote_applied_on_train_only = models.BooleanField(default=False)
    artifact_path = models.CharField(max_length=255, blank=True)
    feature_names = models.JSONField(default=list)
    notes = models.TextField(blank=True)
    trained_by = models.ForeignKey(
        "accounts.User",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="training_runs",
    )

    class Meta:
        db_table = "model_training_runs"
        ordering = ["-created_at"]


class ModelEvaluationResult(TimeStampedModel):
    SPLIT_TRAIN = "TRAIN"
    SPLIT_VAL = "VALIDATION"
    SPLIT_TEST = "TEST"
    SPLIT_LIVE = "LIVE"

    SPLIT_TYPES = [
        (SPLIT_TRAIN, "Training Set"),
        (SPLIT_VAL, "Validation Set"),
        (SPLIT_TEST, "Held-out Test Set"),
        (SPLIT_LIVE, "Live Monitoring"),
    ]

    training_run = models.ForeignKey(
        ModelTrainingRun,
        on_delete=models.CASCADE,
        related_name="evaluation_results",
    )
    model_type = models.CharField(max_length=32, db_index=True)
    split_type = models.CharField(max_length=16, choices=SPLIT_TYPES, default=SPLIT_TEST)
    sample_count = models.PositiveIntegerField(default=0)
    accuracy = models.FloatField(null=True, blank=True)
    precision = models.FloatField(null=True, blank=True)
    recall = models.FloatField(null=True, blank=True)
    f1_score = models.FloatField(null=True, blank=True)
    roc_auc = models.FloatField(null=True, blank=True)
    pr_auc = models.FloatField(null=True, blank=True)
    false_positive_rate = models.FloatField(null=True, blank=True)
    false_negative_rate = models.FloatField(null=True, blank=True)
    confusion_matrix = models.JSONField(default=dict)
    roc_curve = models.JSONField(default=list)
    pr_curve = models.JSONField(default=list)
    feature_importance = models.JSONField(default=list)
    shap_summary = models.JSONField(default=list)

    class Meta:
        db_table = "model_evaluation_results"
        ordering = ["-created_at"]


class FraudRiskAssessment(TimeStampedModel):
    transaction = models.OneToOneField(
        "transactions.Transaction",
        on_delete=models.CASCADE,
        related_name="risk_assessment",
    )
    overall_score = models.FloatField(db_index=True)
    risk_classification = models.CharField(max_length=16, db_index=True)
    rule_score = models.FloatField(default=0.0)
    isolation_forest_score = models.FloatField(default=0.0)
    isolation_forest_is_anomaly = models.BooleanField(default=False)
    random_forest_prob = models.FloatField(null=True, blank=True)
    xgboost_prob = models.FloatField(null=True, blank=True)
    aggregation_method = models.CharField(max_length=64, default="CALIBRATED_WEIGHTED_MAX_BOOST")
    triggered_rules = models.JSONField(default=list)
    suspicious_indicators = models.JSONField(default=list)
    shap_contributions = models.JSONField(default=list)
    explanation_text = models.TextField()
    model_version = models.CharField(max_length=64, default="v1.0")

    class Meta:
        db_table = "fraud_risk_assessments"
        ordering = ["-created_at"]


class FraudAlert(TimeStampedModel):
    STATUS_NEW = "NEW"
    STATUS_ASSIGNED = "ASSIGNED"
    STATUS_REVIEWED = "REVIEWED"
    STATUS_ESCALATED = "ESCALATED"
    STATUS_RESOLVED = "RESOLVED"

    STATUS_CHOICES = [
        (STATUS_NEW, "New"),
        (STATUS_ASSIGNED, "Assigned"),
        (STATUS_REVIEWED, "Reviewed"),
        (STATUS_ESCALATED, "Escalated"),
        (STATUS_RESOLVED, "Resolved"),
    ]

    SEVERITY_CHOICES = [
        ("LOW", "Low"),
        ("MEDIUM", "Medium"),
        ("HIGH", "High"),
        ("CRITICAL", "Critical"),
    ]

    alert_code = models.CharField(max_length=40, unique=True, db_index=True)
    institution = models.ForeignKey(
        "institutions.Institution",
        on_delete=models.CASCADE,
        related_name="fraud_alerts",
    )
    transaction = models.OneToOneField(
        "transactions.Transaction",
        on_delete=models.CASCADE,
        related_name="fraud_alert",
    )
    customer = models.ForeignKey(
        "transactions.Customer",
        on_delete=models.CASCADE,
        related_name="fraud_alerts",
    )
    risk_assessment = models.ForeignKey(
        FraudRiskAssessment,
        on_delete=models.CASCADE,
        related_name="alerts",
    )
    risk_score = models.FloatField(db_index=True)
    severity = models.CharField(max_length=16, choices=SEVERITY_CHOICES, db_index=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_NEW, db_index=True)
    detection_reason = models.TextField()
    assigned_to = models.ForeignKey(
        "accounts.User",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="assigned_alerts",
    )
    recommended_action = models.CharField(max_length=80, default="MANUAL_REVIEW")
    analyst_comment = models.TextField(blank=True)
    reviewed_by = models.ForeignKey(
        "accounts.User",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="reviewed_alerts",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "fraud_alerts"
        ordering = ["-created_at"]

# Detection rules and risk assessment models store explainable scoring payloads
