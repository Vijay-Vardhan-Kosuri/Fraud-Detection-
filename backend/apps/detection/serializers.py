from rest_framework import serializers
from apps.detection.models import (
    FraudAlert,
    FraudDetectionRule,
    FraudRiskAssessment,
    ModelConfiguration,
    ModelEvaluationResult,
    ModelTrainingRun,
)


class FraudDetectionRuleSerializer(serializers.ModelSerializer):
    institution_name = serializers.CharField(source="institution.name", read_only=True, default="Global Platform")

    class Meta:
        model = FraudDetectionRule
        fields = [
            "id",
            "institution",
            "institution_name",
            "name",
            "rule_type",
            "description",
            "condition_config",
            "threshold_value",
            "min_global_limit",
            "max_global_limit",
            "severity",
            "weight_points",
            "is_enabled",
            "created_at",
            "updated_at",
        ]


class FraudRiskAssessmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = FraudRiskAssessment
        fields = "__all__"


class FraudAlertSerializer(serializers.ModelSerializer):
    transaction_code = serializers.CharField(source="transaction.transaction_id", read_only=True)
    transaction_amount = serializers.DecimalField(source="transaction.amount", max_digits=14, decimal_places=2, read_only=True)
    transaction_currency = serializers.CharField(source="transaction.currency", read_only=True)
    transaction_timestamp = serializers.DateTimeField(source="transaction.timestamp", read_only=True)
    origin_location = serializers.CharField(source="transaction.origin_location", read_only=True)
    customer_code = serializers.CharField(source="customer.customer_id", read_only=True)
    customer_name = serializers.CharField(source="customer.full_name", read_only=True)
    assigned_to_name = serializers.CharField(source="assigned_to.full_name", read_only=True, default="")
    assigned_to_email = serializers.CharField(source="assigned_to.email", read_only=True, default="")
    institution_name = serializers.CharField(source="institution.name", read_only=True)
    investigation_id = serializers.SerializerMethodField()
    investigation_status = serializers.SerializerMethodField()
    risk_assessment_detail = FraudRiskAssessmentSerializer(source="risk_assessment", read_only=True)

    class Meta:
        model = FraudAlert
        fields = [
            "id",
            "alert_code",
            "institution",
            "institution_name",
            "transaction",
            "transaction_code",
            "transaction_amount",
            "transaction_currency",
            "transaction_timestamp",
            "origin_location",
            "customer",
            "customer_code",
            "customer_name",
            "risk_score",
            "severity",
            "status",
            "detection_reason",
            "assigned_to",
            "assigned_to_name",
            "assigned_to_email",
            "recommended_action",
            "analyst_comment",
            "reviewed_at",
            "investigation_id",
            "investigation_status",
            "risk_assessment_detail",
            "created_at",
        ]

    def get_investigation_id(self, obj):
        inv = getattr(obj, "investigation", None)
        return str(inv.id) if inv else None

    def get_investigation_status(self, obj):
        inv = getattr(obj, "investigation", None)
        return inv.status if inv else None


class ModelConfigurationSerializer(serializers.ModelSerializer):
    class Meta:
        model = ModelConfiguration
        fields = "__all__"


class ModelEvaluationResultSerializer(serializers.ModelSerializer):
    model_version = serializers.CharField(source="training_run.model_version", read_only=True)
    dataset_size = serializers.IntegerField(source="training_run.dataset_size", read_only=True)
    labeled_count = serializers.IntegerField(source="training_run.labeled_count", read_only=True)
    fraud_count = serializers.IntegerField(source="training_run.fraud_count", read_only=True)
    split_strategy = serializers.CharField(source="training_run.split_strategy", read_only=True)
    smote_applied = serializers.BooleanField(source="training_run.smote_applied_on_train_only", read_only=True)

    class Meta:
        model = ModelEvaluationResult
        fields = [
            "id",
            "training_run",
            "model_version",
            "model_type",
            "split_type",
            "dataset_size",
            "labeled_count",
            "fraud_count",
            "split_strategy",
            "smote_applied",
            "sample_count",
            "accuracy",
            "precision",
            "recall",
            "f1_score",
            "roc_auc",
            "pr_auc",
            "false_positive_rate",
            "false_negative_rate",
            "confusion_matrix",
            "roc_curve",
            "pr_curve",
            "feature_importance",
            "shap_summary",
            "created_at",
        ]


class ModelTrainingRunSerializer(serializers.ModelSerializer):
    trained_by_email = serializers.CharField(source="trained_by.email", read_only=True, default="")
    evaluation_results = ModelEvaluationResultSerializer(many=True, read_only=True)

    class Meta:
        model = ModelTrainingRun
        fields = [
            "id",
            "model_type",
            "model_version",
            "status",
            "dataset_size",
            "labeled_count",
            "fraud_count",
            "split_strategy",
            "smote_applied_on_train_only",
            "feature_names",
            "notes",
            "trained_by_email",
            "evaluation_results",
            "created_at",
        ]

# ModelEvaluationResultSerializer exposes precision, recall, F1, PR-AUC, ROC-AUC, and curves
