from django.core.management import call_command
from django.test import TestCase
from apps.accounts.models import PermissionChangeHistory, Role, User


class LeadRBACPermissionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_fraudguard")

    def test_super_admin_and_auditor_effective_permissions(self):
        sa = User.objects.get(email="superadmin@fraudguard.io")
        aud = User.objects.get(email="auditor@apexbank.io")
        self.assertIn("models.configure", sa.get_effective_permissions())
        self.assertNotIn("models.configure", aud.get_effective_permissions())
        self.assertIn("audit.view", aud.get_effective_permissions())

    def test_permission_change_history_creation(self):
        sa = User.objects.get(email="superadmin@fraudguard.io")
        role = Role.objects.get(code="FRAUD_ANALYST")
        rec = PermissionChangeHistory.objects.create(actor=sa, target_role=role, action="GRANT", details={"added": ["alerts.view"]})
        self.assertEqual(rec.action, "GRANT")
