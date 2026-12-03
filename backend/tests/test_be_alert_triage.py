from django.core.management import call_command
from rest_framework.test import APIClient, APITestCase
from apps.accounts.models import User
from apps.detection.models import FraudAlert


class AlertTriageTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_fraudguard")

    def test_analyst_assign_comment_and_review_alert(self):
        analyst = User.objects.get(email="analyst@apexbank.io")
        alert = FraudAlert.objects.filter(institution=analyst.institution).first()
        client = APIClient()
        client.force_authenticate(user=analyst)
        self.assertEqual(client.post(f"/api/v1/detection/alerts/{alert.id}/assign/", {}, format="json").status_code, 200)
        res = client.post(f"/api/v1/detection/alerts/{alert.id}/mark_reviewed/", {"comment": "Verified"}, format="json")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["status"], "REVIEWED")
