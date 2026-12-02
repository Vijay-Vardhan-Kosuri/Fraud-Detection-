from django.core.management import call_command
from rest_framework.test import APIClient, APITestCase
from apps.accounts.models import LoginActivity


class LeadAuthLockoutTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_fraudguard")

    def test_failed_login_records_activity_and_locks(self):
        client = APIClient()
        for _ in range(5):
            res = client.post("/api/v1/auth/login/", {"email": "analyst@apexbank.io", "password": "wrong"}, format="json")
            self.assertEqual(res.status_code, 401)
        locked = client.post("/api/v1/auth/login/", {"email": "analyst@apexbank.io", "password": "FraudGuard@2026"}, format="json")
        self.assertEqual(locked.status_code, 423)
        self.assertGreaterEqual(LoginActivity.objects.filter(email_attempted="analyst@apexbank.io", success=False).count(), 5)
