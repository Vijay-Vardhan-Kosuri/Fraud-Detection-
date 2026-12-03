from django.core.management import call_command
from rest_framework.test import APIClient, APITestCase
from apps.accounts.models import User
from apps.audit.models import AuditLog


class AuditHooksTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_fraudguard")

    def test_report_export_writes_audit_log(self):
        auditor = User.objects.get(email="auditor@apexbank.io")
        client = APIClient()
        client.force_authenticate(user=auditor)
        res = client.post("/api/v1/analytics/reports/export/", {"report_type": "audit_activity", "format": "csv"}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertTrue(AuditLog.objects.filter(action="REPORT_EXPORTED", actor=auditor).exists())
