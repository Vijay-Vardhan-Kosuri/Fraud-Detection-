from django.core.management import call_command
from rest_framework.test import APIClient, APITestCase
from apps.accounts.models import User
from apps.transactions.models import Customer


class CustomerBehaviorApiTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_fraudguard")

    def test_behavior_analytics_returns_distributions(self):
        analyst = User.objects.get(email="analyst@apexbank.io")
        cust = Customer.objects.filter(institution=analyst.institution).first()
        client = APIClient()
        client.force_authenticate(user=analyst)
        res = client.get(f"/api/v1/transactions/customers/{cust.id}/behavior_analytics/")
        self.assertEqual(res.status_code, 200)
        self.assertIn("daily_spending", res.data)
        self.assertIn("payment_method_distribution", res.data)
