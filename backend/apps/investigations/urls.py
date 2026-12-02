from django.urls import include, path
from rest_framework.routers import DefaultRouter
from apps.investigations.views import InvestigationViewSet

router = DefaultRouter()
router.register("cases", InvestigationViewSet, basename="investigations")

urlpatterns = [path("", include(router.urls))]
