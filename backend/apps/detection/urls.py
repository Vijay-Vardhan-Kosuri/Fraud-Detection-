from django.urls import include, path
from rest_framework.routers import DefaultRouter
from apps.detection.views import (
    FraudAlertViewSet,
    FraudDetectionRuleViewSet,
    ModelAnalyticsViewSet,
    ModelConfigurationViewSet,
)

router = DefaultRouter()
router.register("rules", FraudDetectionRuleViewSet, basename="fraud-rules")
router.register("alerts", FraudAlertViewSet, basename="fraud-alerts")
router.register("model-configs", ModelConfigurationViewSet, basename="model-configs")
router.register("models", ModelAnalyticsViewSet, basename="model-analytics")

urlpatterns = [path("", include(router.urls))]

# Detection routes: /rules/, /alerts/, /model-configs/, /models/
