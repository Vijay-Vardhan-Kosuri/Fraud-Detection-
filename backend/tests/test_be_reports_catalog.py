from django.core.management import call_command
from django.test import TestCase
from apps.accounts.models import User
from apps.analytics.reports import REPORT_CATALOG, generate_report_rows


class ReportCatalogTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_fraudguard")

    def test_all_10_report_types_generate_cleanly(self):
        sa = User.objects.get(email="superadmin@fraudguard.io")
        self.assertEqual(len(REPORT_CATALOG), 10)
        for item in REPORT_CATALOG:
            title, headers, rows = generate_report_rows(item["id"], sa)
            self.assertTrue(len(title) > 0 and len(headers) >= 4)
