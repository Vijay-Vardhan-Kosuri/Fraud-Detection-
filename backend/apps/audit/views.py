from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from apps.audit.models import AuditLog
from apps.audit.serializers import AuditLogSerializer
from apps.core.constants import ROLE_SUPER_ADMIN
from apps.core.permissions import HasRBACPermission


class AuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = AuditLogSerializer
    permission_classes = [IsAuthenticated, HasRBACPermission]
    required_permission = "audit.view"
    filterset_fields = ["action", "resource", "actor_role", "status", "institution"]
    search_fields = ["actor_email", "action", "resource", "resource_id"]

    def get_queryset(self):
        user = self.request.user
        qs = AuditLog.objects.select_related("institution", "actor").all()
        if user.primary_role == ROLE_SUPER_ADMIN or user.is_superuser:
            return qs
        if user.institution_id:
            return qs.filter(institution_id=user.institution_id)
        return qs.filter(actor=user)

# AuditLogViewSet is ReadOnlyModelViewSet to guarantee immutable compliance logs
