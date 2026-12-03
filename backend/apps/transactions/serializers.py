from rest_framework import serializers
from apps.transactions.models import Customer, Transaction, TransactionImport


class CustomerSerializer(serializers.ModelSerializer):
    institution_name = serializers.CharField(source="institution.name", read_only=True)
    alert_count = serializers.SerializerMethodField()

    class Meta:
        model = Customer
        fields = [
            "id",
            "institution",
            "institution_name",
            "customer_id",
            "full_name",
            "email",
            "segment",
            "home_location",
            "account_age_days",
            "avg_transaction_amount",
            "max_transaction_amount",
            "min_transaction_amount",
            "std_transaction_amount",
            "total_transactions",
            "preferred_locations",
            "preferred_merchants",
            "preferred_payment_methods",
            "known_devices",
            "risk_tier",
            "is_flagged",
            "is_synthetic",
            "alert_count",
            "created_at",
        ]

    def get_alert_count(self, obj):
        return obj.fraud_alerts.count()


class TransactionImportSerializer(serializers.ModelSerializer):
    uploaded_by_email = serializers.CharField(source="uploaded_by.email", read_only=True, default="")
    institution_name = serializers.CharField(source="institution.name", read_only=True)

    class Meta:
        model = TransactionImport
        fields = [
            "id",
            "institution",
            "institution_name",
            "uploaded_by_email",
            "file_name",
            "file_format",
            "total_rows",
            "imported_rows",
            "duplicate_rows",
            "invalid_rows",
            "alerts_generated",
            "column_mapping",
            "validation_errors",
            "status",
            "is_synthetic",
            "created_at",
        ]


class TransactionSerializer(serializers.ModelSerializer):
    customer_code = serializers.CharField(source="customer.customer_id", read_only=True)
    customer_name = serializers.CharField(source="customer.full_name", read_only=True)
    institution_name = serializers.CharField(source="institution.name", read_only=True)
    institution_code = serializers.CharField(source="institution.code", read_only=True)
    risk_assessment = serializers.SerializerMethodField()
    alert_id = serializers.SerializerMethodField()

    class Meta:
        model = Transaction
        fields = [
            "id",
            "institution",
            "institution_name",
            "institution_code",
            "customer",
            "customer_code",
            "customer_name",
            "transaction_id",
            "amount",
            "currency",
            "timestamp",
            "transaction_type",
            "payment_method",
            "merchant_category",
            "merchant_name",
            "origin_location",
            "destination_location",
            "device_id",
            "ip_address",
            "account_age_days",
            "customer_historical_avg",
            "status",
            "is_failed_attempt",
            "fraud_risk_score",
            "risk_level",
            "fraud_classification",
            "ground_truth_label",
            "is_synthetic",
            "alert_id",
            "risk_assessment",
            "created_at",
        ]

    def get_risk_assessment(self, obj):
        ra = getattr(obj, "risk_assessment", None)
        if not ra:
            return None
        return {
            "overall_score": ra.overall_score,
            "risk_classification": ra.risk_classification,
            "rule_score": ra.rule_score,
            "isolation_forest_score": ra.isolation_forest_score,
            "isolation_forest_is_anomaly": ra.isolation_forest_is_anomaly,
            "random_forest_prob": ra.random_forest_prob,
            "xgboost_prob": ra.xgboost_prob,
            "aggregation_method": ra.aggregation_method,
            "triggered_rules": ra.triggered_rules,
            "suspicious_indicators": ra.suspicious_indicators,
            "shap_contributions": ra.shap_contributions,
            "explanation_text": ra.explanation_text,
            "model_version": ra.model_version,
        }

    def get_alert_id(self, obj):
        alert = getattr(obj, "fraud_alert", None)
        return str(alert.id) if alert else None

# TransactionSerializer embeds explainable FraudRiskAssessment and alert reference
