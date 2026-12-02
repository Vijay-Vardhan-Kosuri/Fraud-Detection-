from rest_framework import serializers
from apps.audit.models import AuditLog


class AuditLogSerializer(serializers.ModelSerializer):
    institution_name = serializers.CharField(source="institution.name", read_only=True, default="Platform")

    class Meta:
        model = AuditLog
        fields = [
            "id",
            "actor",
            "actor_email",
            "actor_role",
            "institution",
            "institution_name",
            "action",
            "resource",
            "resource_id",
            "ip_address",
            "status",
            "metadata",
            "created_at",
        ]
