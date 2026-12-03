from django.core.management import call_command
from rest_framework.test import APIClient, APITestCase
from apps.accounts.models import User
from apps.transactions.models import Transaction


class NegativeRBACTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_fraudguard")

    def test_cross_tenant_and_privilege_boundaries(self):
        finpulse = APIClient()
        finpulse.force_authenticate(user=User.objects.get(email="admin@finpulse.io"))
        apex_tx = Transaction.objects.filter(institution__code="APEXBANK").first()
        self.assertEqual(finpulse.get(f"/api/v1/transactions/records/{apex_tx.id}/").status_code, 404)
