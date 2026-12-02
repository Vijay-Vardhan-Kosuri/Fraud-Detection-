from django.db.models import Q
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.models import User
from apps.audit.utils import record_audit_log
from apps.core.constants import ROLE_INSTITUTION_ADMIN, ROLE_SUPER_ADMIN
from apps.core.permissions import HasRBACPermission, scope_queryset_by_institution
from apps.detection.ml_engine import train_models
from apps.detection.models import (
    FraudAlert,
    FraudDetectionRule,
    ModelConfiguration,
    ModelEvaluationResult,
    ModelTrainingRun,
)
from apps.detection.serializers import (
    FraudAlertSerializer,
    FraudDetectionRuleSerializer,
    ModelConfigurationSerializer,
    ModelEvaluationResultSerializer,
    ModelTrainingRunSerializer,
)
from apps.investigations.models import Investigation, InvestigationHistory
from apps.notifications.utils import create_notification
from apps.transactions.models import Transaction


class FraudDetectionRuleViewSet(viewsets.ModelViewSet):
    serializer_class = FraudDetectionRuleSerializer
    permission_classes = [IsAuthenticated, HasRBACPermission]
    permission_map = {
        "list": "rules.view",
        "retrieve": "rules.view",
        "create": ["rules.manage_global", "rules.manage_institution"],
        "update": ["rules.manage_global", "rules.manage_institution"],
        "partial_update": ["rules.manage_global", "rules.manage_institution"],
        "destroy": ["rules.manage_global", "rules.manage_institution"],
    }
    filterset_fields = ["rule_type", "severity", "is_enabled", "institution"]
    search_fields = ["name", "description"]

    def get_queryset(self):
        user = self.request.user
        qs = FraudDetectionRule.objects.select_related("institution").all()
        if user.primary_role == ROLE_SUPER_ADMIN or user.is_superuser:
            return qs
        if user.institution_id:
            return qs.filter(Q(institution_id=user.institution_id) | Q(institution__isnull=True))
        return qs.filter(institution__isnull=True)

    def _validate_rule_limits(self, actor, rule_data, existing=None):
        if actor.primary_role == ROLE_SUPER_ADMIN or actor.is_superuser:
            return
        if existing and existing.institution_id is None:
            raise PermissionDenied("Only Super Admin can modify global platform rules.")
        if existing and existing.institution_id != actor.institution_id:
            raise PermissionDenied("Cannot modify another institution's rule.")

        thresh = float(rule_data.get("threshold_value", existing.threshold_value if existing else 3.0))
        rule_type = rule_data.get("rule_type", existing.rule_type if existing else "")
        global_ref = FraudDetectionRule.objects.filter(institution__isnull=True, rule_type=rule_type).first()
        if global_ref:
            if thresh < global_ref.min_global_limit or thresh > global_ref.max_global_limit:
                raise ValidationError(
                    f"Institution threshold must stay within Super Admin limits [{global_ref.min_global_limit}, {global_ref.max_global_limit}]."
                )

    def perform_create(self, serializer):
        actor = self.request.user
        self._validate_rule_limits(actor, serializer.validated_data)
        inst = serializer.validated_data.get("institution")
        if actor.primary_role != ROLE_SUPER_ADMIN and not actor.is_superuser:
            inst = actor.institution
        rule = serializer.save(institution=inst, created_by=actor)
        record_audit_log(
            request=self.request,
            action="FRAUD_RULE_CREATED",
            resource="FraudDetectionRule",
            resource_id=str(rule.id),
            institution=rule.institution,
            metadata={"name": rule.name, "threshold": rule.threshold_value},
        )

    def perform_update(self, serializer):
        self._validate_rule_limits(self.request.user, serializer.validated_data, existing=serializer.instance)
        rule = serializer.save()
        record_audit_log(
            request=self.request,
            action="FRAUD_RULE_UPDATED",
            resource="FraudDetectionRule",
            resource_id=str(rule.id),
            institution=rule.institution,
            metadata={"name": rule.name, "threshold": rule.threshold_value, "is_enabled": rule.is_enabled},
        )

    def perform_destroy(self, instance):
        self._validate_rule_limits(self.request.user, {}, existing=instance)
        record_audit_log(
            request=self.request,
            action="FRAUD_RULE_DELETED",
            resource="FraudDetectionRule",
            resource_id=str(instance.id),
            institution=instance.institution,
            metadata={"name": instance.name},
        )
        instance.delete()


class FraudAlertViewSet(viewsets.ModelViewSet):
    serializer_class = FraudAlertSerializer
    permission_classes = [IsAuthenticated, HasRBACPermission]
    permission_map = {
        "list": "alerts.view",
        "retrieve": "alerts.view",
        "assign": "alerts.triage",
        "escalate": "alerts.triage",
        "mark_reviewed": "alerts.triage",
        "add_comment": "alerts.triage",
        "create_investigation": "investigations.create",
    }
    filterset_fields = ["institution", "severity", "status", "assigned_to"]
    search_fields = ["alert_code", "transaction__transaction_id", "customer__customer_id", "detection_reason"]
    ordering_fields = ["risk_score", "created_at", "severity"]
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_queryset(self):
        qs = FraudAlert.objects.select_related(
            "institution", "transaction", "customer", "assigned_to", "risk_assessment", "investigation"
        ).all()
        return scope_queryset_by_institution(qs, self.request.user)

    @action(detail=True, methods=["post"])
    def assign(self, request, pk=None):
        alert = self.get_object()
        assignee_id = request.data.get("assigned_to")
        assignee = User.objects.filter(id=assignee_id, is_active=True).first() if assignee_id else request.user
        if not assignee:
            return Response({"detail": "Assignee user not found."}, status=status.HTTP_404_NOT_FOUND)
        if assignee.institution_id and assignee.institution_id != alert.institution_id and request.user.primary_role != ROLE_SUPER_ADMIN:
            return Response({"detail": "Cannot assign alert across institutions."}, status=status.HTTP_403_FORBIDDEN)

        alert.assigned_to = assignee
        if alert.status == FraudAlert.STATUS_NEW:
            alert.status = FraudAlert.STATUS_ASSIGNED
        alert.save(update_fields=["assigned_to", "status", "updated_at"])
        record_audit_log(
            request=request,
            action="ALERT_ASSIGNED",
            resource="FraudAlert",
            resource_id=str(alert.id),
            institution=alert.institution,
            metadata={"assigned_to": assignee.email},
        )
        create_notification(
            recipient=assignee,
            institution=alert.institution,
            category="INVESTIGATION_ASSIGNMENT",
            severity="WARNING",
            title=f"Alert {alert.alert_code} Assigned",
            message=f"You have been assigned alert {alert.alert_code} (Risk {alert.risk_score:.0f}/100).",
            link=f"/alerts?highlight={alert.id}",
        )
        return Response(FraudAlertSerializer(alert).data)

    @action(detail=True, methods=["post"])
    def mark_reviewed(self, request, pk=None):
        alert = self.get_object()
        alert.status = FraudAlert.STATUS_REVIEWED
        alert.reviewed_by = request.user
        alert.reviewed_at = timezone.now()
        if request.data.get("comment"):
            alert.analyst_comment = request.data["comment"]
        alert.save()
        record_audit_log(
            request=request,
            action="ALERT_REVIEWED",
            resource="FraudAlert",
            resource_id=str(alert.id),
            institution=alert.institution,
        )
        return Response(FraudAlertSerializer(alert).data)

    @action(detail=True, methods=["post"])
    def add_comment(self, request, pk=None):
        alert = self.get_object()
        comment = str(request.data.get("comment", "")).strip()
        if not comment:
            return Response({"detail": "Comment cannot be empty."}, status=status.HTTP_400_BAD_REQUEST)
        alert.analyst_comment = comment
        alert.save(update_fields=["analyst_comment", "updated_at"])
        return Response(FraudAlertSerializer(alert).data)

    @action(detail=True, methods=["post"])
    def escalate(self, request, pk=None):
        alert = self.get_object()
        alert.status = FraudAlert.STATUS_ESCALATED
        if request.data.get("comment"):
            alert.analyst_comment = request.data["comment"]
        alert.save()
        inv = getattr(alert, "investigation", None)
        if not inv:
            inv = _create_investigation_from_alert(alert, request.user, request.data.get("officer_id"))
        record_audit_log(
            request=request,
            action="ALERT_ESCALATED",
            resource="FraudAlert",
            resource_id=str(alert.id),
            institution=alert.institution,
        )
        return Response(FraudAlertSerializer(alert).data)

    @action(detail=True, methods=["post"])
    def create_investigation(self, request, pk=None):
        alert = self.get_object()
        if hasattr(alert, "investigation") and alert.investigation:
            return Response({"detail": "Investigation already exists for this alert.", "investigation_id": str(alert.investigation.id)}, status=status.HTTP_400_BAD_REQUEST)
        officer_id = request.data.get("assigned_officer")
        priority = request.data.get("priority", alert.severity)
        inv = _create_investigation_from_alert(alert, request.user, officer_id, priority=priority)
        record_audit_log(
            request=request,
            action="INVESTIGATION_CREATED",
            resource="Investigation",
            resource_id=str(inv.id),
            institution=inv.institution,
            metadata={"case_number": inv.case_number, "alert_code": alert.alert_code},
        )
        return Response({"investigation_id": str(inv.id), "case_number": inv.case_number, "alert": FraudAlertSerializer(alert).data}, status=status.HTTP_201_CREATED)


def _create_investigation_from_alert(alert: FraudAlert, creator: User, officer_id=None, priority=None) -> Investigation:
    officer = User.objects.filter(id=officer_id, is_active=True).first() if officer_id else None
    if not officer:
        officer = (
            User.objects.filter(
                institution=alert.institution,
                primary_role="FRAUD_INVESTIGATION_OFFICER",
                is_active=True,
            ).first()
            or alert.assigned_to
        )
    case_number = f"CASE-{str(alert.id)[:8].upper()}"
    inv = Investigation.objects.create(
        case_number=case_number,
        institution=alert.institution,
        alert=alert,
        transaction=alert.transaction,
        customer=alert.customer,
        assigned_officer=officer,
        created_by=creator,
        priority=priority or alert.severity,
        status=Investigation.STATUS_ASSIGNED if officer else Investigation.STATUS_NEW_ALERT,
        detection_explanation=alert.risk_assessment.explanation_text if alert.risk_assessment else alert.detection_reason,
        recommended_action=alert.recommended_action,
    )
    InvestigationHistory.objects.create(
        investigation=inv,
        actor=creator,
        action="CASE_OPENED",
        from_status=Investigation.STATUS_NEW_ALERT,
        to_status=inv.status,
        comment=f"Opened from alert {alert.alert_code} (Score {alert.risk_score:.1f}/100).",
    )
    if officer:
        create_notification(
            recipient=officer,
            institution=alert.institution,
            category="INVESTIGATION_ASSIGNMENT",
            severity="WARNING",
            title=f"New Investigation Assigned: {inv.case_number}",
            message=f"Transaction {alert.transaction.transaction_id} requires investigation (Risk {alert.risk_score:.0f}).",
            link=f"/investigations?case={inv.id}",
        )
    return inv


class ModelConfigurationViewSet(viewsets.ModelViewSet):
    queryset = ModelConfiguration.objects.all()
    serializer_class = ModelConfigurationSerializer
    permission_classes = [IsAuthenticated, HasRBACPermission]
    permission_map = {
        "list": "models.view",
        "retrieve": "models.view",
        "create": "models.configure",
        "update": "models.configure",
        "partial_update": "models.configure",
        "destroy": "models.configure",
        "toggle_active": "models.configure",
    }
    pagination_class = None

    def perform_update(self, serializer):
        cfg = serializer.save(updated_by=self.request.user)
        record_audit_log(
            request=self.request,
            action="MODEL_CONFIG_UPDATED",
            resource="ModelConfiguration",
            resource_id=str(cfg.id),
            metadata={"model_type": cfg.model_type, "is_active": cfg.is_active},
        )

    @action(detail=True, methods=["post"])
    def toggle_active(self, request, pk=None):
        cfg = self.get_object()
        cfg.is_active = not cfg.is_active
        cfg.updated_by = request.user
        cfg.save(update_fields=["is_active", "updated_by", "updated_at"])
        record_audit_log(
            request=request,
            action="MODEL_TOGGLED",
            resource="ModelConfiguration",
            resource_id=str(cfg.id),
            metadata={"model_type": cfg.model_type, "is_active": cfg.is_active},
        )
        return Response(ModelConfigurationSerializer(cfg).data)


class ModelAnalyticsViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated, HasRBACPermission]
    permission_map = {
        "summary": "models.view",
        "training_runs": "models.view",
        "train": "models.configure",
    }

    @action(detail=False, methods=["get"])
    def summary(self, request):
        models_cfg = ModelConfigurationSerializer(ModelConfiguration.objects.all(), many=True).data
        latest_results = {}
        for m_type in ["RULE_ENGINE", "ISOLATION_FOREST", "RANDOM_FOREST", "XGBOOST", "COMBINED_ENSEMBLE"]:
            ev_qs = ModelEvaluationResult.objects.filter(model_type=m_type).select_related("training_run").order_by("-created_at")
            test_ev = ev_qs.filter(split_type="TEST").first()
            val_ev = ev_qs.filter(split_type="VALIDATION").first()
            train_ev = ev_qs.filter(split_type="TRAIN").first()
            latest_run = ModelTrainingRun.objects.filter(model_type=m_type).order_by("-created_at").first()
            latest_results[m_type] = {
                "latest_run": ModelTrainingRunSerializer(latest_run).data if latest_run else None,
                "test": ModelEvaluationResultSerializer(test_ev).data if test_ev else None,
                "validation": ModelEvaluationResultSerializer(val_ev).data if val_ev else None,
                "train": ModelEvaluationResultSerializer(train_ev).data if train_ev else None,
            }

        labeled_total = Transaction.objects.filter(ground_truth_label__in=[0, 1]).count()
        labeled_fraud = Transaction.objects.filter(ground_truth_label=1).count()
        total_tx = Transaction.objects.count()
        live_flagged = Transaction.objects.filter(risk_level__in=["HIGH", "CRITICAL"]).count()

        return Response({
            "configurations": models_cfg,
            "model_results": latest_results,
            "dataset_status": {
                "total_transactions": total_tx,
                "labeled_transactions": labeled_total,
                "labeled_fraud_count": labeled_fraud,
                "labeled_legit_count": max(0, labeled_total - labeled_fraud),
                "has_supervised_training_data": labeled_total >= 30 and labeled_fraud >= 6,
                "live_high_critical_flagged": live_flagged,
                "live_flag_rate": round((live_flagged / total_tx) * 100, 2) if total_tx else 0.0,
            },
        })

    @action(detail=False, methods=["get"])
    def training_runs(self, request):
        runs = ModelTrainingRun.objects.prefetch_related("evaluation_results").all()[:30]
        return Response(ModelTrainingRunSerializer(runs, many=True).data)

    @action(detail=False, methods=["post"])
    def train(self, request):
        model_types = request.data.get("model_types")
        res = train_models(trained_by=request.user, model_types=model_types)
        record_audit_log(
            request=request,
            action="MODELS_TRAINED",
            resource="ModelTrainingRun",
            metadata={"results_keys": list(res.keys())},
        )
        return Response(res)
