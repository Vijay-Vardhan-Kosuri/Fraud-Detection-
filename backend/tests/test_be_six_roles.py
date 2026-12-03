from django.core.management import call_command
from rest_framework.test import APIClient, APITestCase
from apps.accounts.models import User


class SixRolesDashboardTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_fraudguard")

    def test_six_role_dashboards_load(self):
        for email in [
            "superadmin@fraudguard.io", "admin@apexbank.io", "analyst@apexbank.io",
            "investigator@apexbank.io", "compliance@apexbank.io", "auditor@apexbank.io",
        ]:
            client = APIClient()
            client.force_authenticate(user=User.objects.get(email=email))
            res = client.get("/api/v1/analytics/dashboard/")
            self.assertEqual(res.status_code, 200)
