from django.urls import path
from apps.analytics.views import (
    DashboardView,
    ReportExportView,
    ReportSummaryView,
    SystemHealthView,
    SystemSettingsView,
)

urlpatterns = [
    path("dashboard/", DashboardView.as_view(), name="dashboard"),
    path("reports/summary/", ReportSummaryView.as_view(), name="report-summary"),
    path("reports/export/", ReportExportView.as_view(), name="report-export"),
    path("system-health/", SystemHealthView.as_view(), name="system-health"),
    path("system-settings/", SystemSettingsView.as_view(), name="system-settings"),
]

# Analytics routes: dashboard, reports/summary, reports/export, system-health, system-settings
