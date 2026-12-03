from django.core.management import call_command
from rest_framework.test import APIClient, APITestCase
from apps.accounts.models import User
from apps.notifications.models import Notification


class NotificationApiTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_fraudguard")

    def test_mark_all_read_resets_unread_count(self):
        analyst = User.objects.get(email="analyst@apexbank.io")
        Notification.objects.create(recipient=analyst, category="CRITICAL_ALERT", title="Test Alert", message="Check")
        client = APIClient()
        client.force_authenticate(user=analyst)
        self.assertGreaterEqual(client.get("/api/v1/notifications/unread_count/").data["unread_count"], 1)
        self.assertEqual(client.post("/api/v1/notifications/mark_all_read/").status_code, 200)
        self.assertEqual(client.get("/api/v1/notifications/unread_count/").data["unread_count"], 0)
