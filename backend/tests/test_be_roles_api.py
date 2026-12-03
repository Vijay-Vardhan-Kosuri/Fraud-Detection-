from django.core.management import call_command
from rest_framework.test import APIClient, APITestCase
from apps.accounts.models import User


class RoleEndpointsTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_fraudguard")

    def test_super_admin_lists_permissions_and_roles(self):
        sa = User.objects.get(email="superadmin@fraudguard.io")
        client = APIClient()
        client.force_authenticate(user=sa)
        self.assertEqual(client.get("/api/v1/auth/permissions/").status_code, 200)
        self.assertEqual(client.get("/api/v1/auth/roles/").status_code, 200)
