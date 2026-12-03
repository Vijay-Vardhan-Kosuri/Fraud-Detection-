from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from apps.audit.utils import record_audit_log
from apps.core.constants import ROLE_SUPER_ADMIN
from apps.core.permissions import HasRBACPermission
from apps.institutions.models import Institution
from apps.institutions.serializers import InstitutionSerializer


class InstitutionViewSet(viewsets.ModelViewSet):
    serializer_class = InstitutionSerializer
    permission_classes = [IsAuthenticated, HasRBACPermission]
    permission_map = {
        "list": "institutions.view",
        "retrieve": "institutions.view",
        "create": "institutions.manage",
        "update": "institutions.manage",
        "partial_update": ["institutions.manage", "rules.manage_institution"],
        "destroy": "institutions.manage",
    }
    search_fields = ["name", "code", "country"]
    filterset_fields = ["institution_type", "status"]

    def get_queryset(self):
        user = self.request.user
        qs = Institution.objects.all()
        if user.primary_role == ROLE_SUPER_ADMIN or user.is_superuser:
            return qs
        if user.institution_id:
            return qs.filter(id=user.institution_id)
        return qs.none()

    def perform_create(self, serializer):
        inst = serializer.save()
        record_audit_log(
            request=self.request,
            action="INSTITUTION_CREATED",
            resource="Institution",
            resource_id=str(inst.id),
            institution=inst,
            metadata={"name": inst.name, "code": inst.code},
        )

    def perform_update(self, serializer):
        actor = self.request.user
        # Non-Super-Admin may only tune risk thresholds within safe bounds (20-95)
        if actor.primary_role != ROLE_SUPER_ADMIN and not actor.is_superuser:
            allowed_keys = {"risk_threshold_medium", "risk_threshold_high", "risk_threshold_critical", "contact_phone"}
            data = {k: v for k, v in serializer.validated_data.items() if k in allowed_keys}
            inst = serializer.instance
            for k, v in data.items():
                setattr(inst, k, v)
            inst.save()
        else:
            inst = serializer.save()
        record_audit_log(
            request=self.request,
            action="INSTITUTION_UPDATED",
            resource="Institution",
            resource_id=str(inst.id),
            institution=inst,
        )

# InstitutionViewSet enforces tenant isolation and threshold-only updates for Institution Admins
