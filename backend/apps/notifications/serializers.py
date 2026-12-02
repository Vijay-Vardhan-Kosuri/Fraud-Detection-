from rest_framework import serializers
from apps.notifications.models import Notification


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = [
            "id",
            "category",
            "severity",
            "title",
            "message",
            "link",
            "is_read",
            "read_at",
            "created_at",
        ]
