from django.core.management import call_command
from rest_framework.test import APIClient, APITestCase
from apps.accounts.models import User


class TransactionTemplateTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_fraudguard")

    def test_download_template_and_sample_csv(self):
        analyst = User.objects.get(email="analyst@apexbank.io")
        client = APIClient()
        client.force_authenticate(user=analyst)
        self.assertEqual(client.get("/api/v1/transactions/records/download_template/").status_code, 200)
        self.assertEqual(client.get("/api/v1/transactions/records/download_sample_csv/").status_code, 200)
