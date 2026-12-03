from django.core.management import call_command
from rest_framework.test import APIClient, APITestCase
from apps.accounts.models import User


class UserProvisioningTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_fraudguard")

    def test_institution_admin_can_toggle_own_staff_only(self):
        inst_admin = User.objects.get(email="admin@apexbank.io")
        analyst = User.objects.get(email="analyst@apexbank.io")
        client = APIClient()
        client.force_authenticate(user=inst_admin)
        res = client.post(f"/api/v1/auth/users/{analyst.id}/toggle_active/")
        self.assertEqual(res.status_code, 200)
        self.assertFalse(res.data["is_active"])

    def test_institution_admin_cannot_create_super_admin(self):
        inst_admin = User.objects.get(email="admin@apexbank.io")
        client = APIClient()
        client.force_authenticate(user=inst_admin)
        res = client.post("/api/v1/auth/users/", {
            "username": "bad_sa", "email": "bad_sa@apexbank.io", "full_name": "Bad SA",
            "password": "FraudGuard@2026", "primary_role": "SUPER_ADMIN",
        }, format="json")
        self.assertEqual(res.status_code, 403)
