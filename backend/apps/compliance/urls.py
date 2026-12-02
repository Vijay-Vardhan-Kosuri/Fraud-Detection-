from django.urls import include, path
from rest_framework.routers import DefaultRouter
from apps.compliance.views import ComplianceReviewViewSet

router = DefaultRouter()
router.register("reviews", ComplianceReviewViewSet, basename="compliance-reviews")

urlpatterns = [path("", include(router.urls))]
