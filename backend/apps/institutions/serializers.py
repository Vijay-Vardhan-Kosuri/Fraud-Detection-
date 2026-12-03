from rest_framework import serializers
from apps.institutions.models import Institution


class InstitutionSerializer(serializers.ModelSerializer):
    user_count = serializers.SerializerMethodField()
    transaction_count = serializers.SerializerMethodField()
    suspicious_count = serializers.SerializerMethodField()

    class Meta:
        model = Institution
        fields = [
            "id",
            "name",
            "code",
            "institution_type",
            "country",
            "regulatory_license",
            "contact_email",
            "contact_phone",
            "default_currency",
            "risk_threshold_medium",
            "risk_threshold_high",
            "risk_threshold_critical",
            "status",
            "created_at",
            "user_count",
            "transaction_count",
            "suspicious_count",
        ]

    def get_user_count(self, obj):
        return obj.users.count()

    def get_transaction_count(self, obj):
        return obj.transactions.count()

    def get_suspicious_count(self, obj):
        return obj.transactions.filter(risk_level__in=["HIGH", "CRITICAL"]).count()

# InstitutionSerializer exposes live user, transaction, and suspicious counts
