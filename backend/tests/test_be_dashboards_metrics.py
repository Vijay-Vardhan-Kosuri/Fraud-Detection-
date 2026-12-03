from django.core.management import call_command
from rest_framework.test import APIClient, APITestCase
from apps.accounts.models import User


class DashboardMetricsTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_fraudguard")

    def test_super_admin_sees_platform_totals_and_model_perf(self):
        sa = User.objects.get(email="superadmin@fraudguard.io")
        client = APIClient()
        client.force_authenticate(user=sa)
        res = client.get("/api/v1/analytics/dashboard/")
        self.assertEqual(res.status_code, 200)
        self.assertGreaterEqual(res.data["kpis"]["total_transactions"], 250)
        self.assertIn("model_performance", res.data)
