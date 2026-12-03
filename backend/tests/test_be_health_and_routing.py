from django.test import SimpleTestCase
from rest_framework.test import APIClient


class HealthRoutingTests(SimpleTestCase):
    def test_api_v1_health_returns_ok(self):
        client = APIClient()
        res = client.get("/api/v1/health/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.data["status"], "ok")
