from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@api_view(["GET"])
@permission_classes([AllowAny])
def api_health(request):
    return Response({"service": "FraudGuard Enterprise API", "status": "ok", "version": "1.0.0"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/health/", api_health, name="api-health"),
    path("api/v1/auth/", include("apps.accounts.urls")),
    path("api/v1/institutions/", include("apps.institutions.urls")),
    path("api/v1/transactions/", include("apps.transactions.urls")),
    path("api/v1/detection/", include("apps.detection.urls")),
    path("api/v1/investigations/", include("apps.investigations.urls")),
    path("api/v1/compliance/", include("apps.compliance.urls")),
    path("api/v1/analytics/", include("apps.analytics.urls")),
    path("api/v1/audit/", include("apps.audit.urls")),
    path("api/v1/notifications/", include("apps.notifications.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
