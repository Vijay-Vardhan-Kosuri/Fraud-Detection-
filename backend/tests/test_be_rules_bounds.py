from django.core.management import call_command
from rest_framework.test import APIClient, APITestCase
from apps.accounts.models import User
from apps.detection.models import FraudDetectionRule


class RuleBoundsTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_fraudguard")

    def test_institution_admin_cannot_exceed_global_threshold_bounds(self):
        inst_admin = User.objects.get(email="admin@apexbank.io")
        client = APIClient()
        client.force_authenticate(user=inst_admin)
        res = client.post("/api/v1/detection/rules/", {
            "name": "Invalid Threshold", "rule_type": "HIGH_AMOUNT_RATIO",
            "description": "Too high", "threshold_value": 999.0,
        }, format="json")
        self.assertEqual(res.status_code, 400)
        g_rule = FraudDetectionRule.objects.filter(institution__isnull=True).first()
        self.assertEqual(client.patch(f"/api/v1/detection/rules/{g_rule.id}/", {"threshold_value": 4.0}, format="json").status_code, 403)
