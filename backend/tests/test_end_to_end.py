from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from rest_framework.test import APIClient, APITestCase

from apps.accounts.models import User
from apps.compliance.models import ComplianceReview
from apps.detection.models import FraudAlert
from apps.investigations.models import Investigation
from apps.transactions.models import Transaction


class FraudGuardEndToEndTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_fraudguard")

    def setUp(self):
        cache.clear()

    def _auth_client(self, email: str, password: str = "FraudGuard@2026") -> APIClient:
        client = APIClient()
        res = client.post("/api/v1/auth/login/", {"email": email, "password": password}, format="json")
        self.assertEqual(res.status_code, 200, f"Login failed for {email}: {res.content}")
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")
        return client

    def test_all_six_roles_authenticate_and_dashboards(self):
        emails = [
            "superadmin@fraudguard.io",
            "admin@apexbank.io",
            "analyst@apexbank.io",
            "investigator@apexbank.io",
            "compliance@apexbank.io",
            "auditor@apexbank.io",
        ]
        for email in emails:
            client = self._auth_client(email)
            dash = client.get("/api/v1/analytics/dashboard/")
            self.assertEqual(dash.status_code, 200)
            self.assertIn("kpis", dash.data)

    def test_unauthorized_access_blocked(self):
        analyst = self._auth_client("analyst@apexbank.io")
        auditor = self._auth_client("auditor@apexbank.io")
        finpulse_admin = self._auth_client("admin@finpulse.io")
        compliance = self._auth_client("compliance@apexbank.io")

        # Fraud Analyst cannot access Super Admin settings or ML training
        self.assertEqual(analyst.get("/api/v1/analytics/system-settings/").status_code, 403)
        self.assertEqual(analyst.post("/api/v1/detection/models/train/", {}, format="json").status_code, 403)

        # Auditor cannot modify investigation records or rules
        inv = Investigation.objects.first()
        self.assertEqual(
            auditor.post(
                f"/api/v1/investigations/cases/{inv.id}/submit_decision/",
                {"outcome": "LEGITIMATE_TRANSACTION"},
                format="json",
            ).status_code,
            403,
        )
        self.assertEqual(
            auditor.post(
                "/api/v1/detection/rules/",
                {"name": "Illegal Rule", "rule_type": "HIGH_VELOCITY", "description": "x"},
                format="json",
            ).status_code,
            403,
        )

        # Institution Admin cannot access another institution's records
        apex_tx = Transaction.objects.filter(institution__code="APEXBANK").first()
        self.assertEqual(finpulse_admin.get(f"/api/v1/transactions/records/{apex_tx.id}/").status_code, 404)

        # Compliance Officer cannot modify global model configurations
        self.assertEqual(compliance.post("/api/v1/detection/models/train/", {}, format="json").status_code, 403)

    def test_full_14_step_end_to_end_workflow(self):
        # 1. Super Admin creates institution
        super_admin = self._auth_client("superadmin@fraudguard.io")
        inst_res = super_admin.post(
            "/api/v1/institutions/",
            {
                "name": "NovaTrust Bank",
                "code": "NOVATRUST",
                "institution_type": "BANK",
                "country": "India",
                "contact_email": "ops@novatrust.io",
            },
            format="json",
        )
        self.assertEqual(inst_res.status_code, 201)
        nova_id = inst_res.data["id"]

        # 2. Super Admin creates Institution Admin
        admin_res = super_admin.post(
            "/api/v1/auth/users/",
            {
                "username": "nova_admin",
                "email": "admin@novatrust.io",
                "full_name": "Karan Shah",
                "password": "NovaTrust@2026",
                "primary_role": "INSTITUTION_ADMIN",
                "institution": nova_id,
            },
            format="json",
        )
        self.assertEqual(admin_res.status_code, 201)

        # 3. Institution Admin creates Fraud Analyst, Officer, Compliance Officer
        nova_admin = self._auth_client("admin@novatrust.io", "NovaTrust@2026")
        for uname, email, role in [
            ("nova_analyst", "analyst@novatrust.io", "FRAUD_ANALYST"),
            ("nova_officer", "officer@novatrust.io", "FRAUD_INVESTIGATION_OFFICER"),
            ("nova_comp", "compliance@novatrust.io", "COMPLIANCE_OFFICER"),
        ]:
            u_res = nova_admin.post(
                "/api/v1/auth/users/",
                {
                    "username": uname,
                    "email": email,
                    "full_name": uname.title(),
                    "password": "NovaTrust@2026",
                    "primary_role": role,
                },
                format="json",
            )
            self.assertEqual(u_res.status_code, 201)

        # 4-8. Fraud Analyst imports CSV -> scored -> alert generated
        nova_analyst = self._auth_client("analyst@novatrust.io", "NovaTrust@2026")
        csv_body = (
            "transaction_id,customer_id,amount,currency,timestamp,transaction_type,payment_method,merchant_category,origin_location,device_id,customer_historical_avg\n"
            "NV-001,NV-C1,800,INR,2026-11-28T10:00:00Z,UPI,UPI,GROCERIES,Mumbai,DEV-NV-1,800\n"
            "NV-002,NV-C1,950,INR,2026-11-29T11:00:00Z,UPI,UPI,RETAIL,Mumbai,DEV-NV-1,850\n"
            "NV-003,NV-C1,85000,INR,2026-11-30T02:15:00Z,INTERNATIONAL_TRANSFER,WIRE,CRYPTO_EXCHANGE,Lagos,DEV-ROGUE-9,875\n"
        )
        upload = SimpleUploadedFile("nova_tx.csv", csv_body.encode("utf-8"), content_type="text/csv")
        imp_res = nova_analyst.post("/api/v1/transactions/records/import_dataset/", {"file": upload}, format="multipart")
        self.assertEqual(imp_res.status_code, 201)
        self.assertEqual(imp_res.data["imported_rows"], 3)
        self.assertGreaterEqual(imp_res.data["alerts_generated"], 1)

        flagged_tx = Transaction.objects.get(institution_id=nova_id, transaction_id="NV-003")
        self.assertGreaterEqual(flagged_tx.fraud_risk_score, 30)
        alert = FraudAlert.objects.get(transaction=flagged_tx)

        # 9. Fraud Analyst creates investigation & assigns Investigation Officer
        officer_user = User.objects.get(email="officer@novatrust.io")
        inv_res = nova_analyst.post(
            f"/api/v1/detection/alerts/{alert.id}/create_investigation/",
            {"assigned_officer": officer_user.id, "priority": "CRITICAL"},
            format="json",
        )
        self.assertEqual(inv_res.status_code, 201)
        inv_id = inv_res.data["investigation_id"]

        # 10-11. Fraud Investigation Officer adds findings & escalates to Compliance
        nova_officer = self._auth_client("officer@novatrust.io", "NovaTrust@2026")
        note_res = nova_officer.post(
            f"/api/v1/investigations/cases/{inv_id}/add_note/",
            {"note_type": "FINDING", "content": "Confirmed 97x spending spike from unfamiliar offshore IP."},
            format="json",
        )
        self.assertEqual(note_res.status_code, 201)

        esc_res = nova_officer.post(
            f"/api/v1/investigations/cases/{inv_id}/escalate/",
            {"reason": "Offshore crypto transfer requires AML SAR review."},
            format="json",
        )
        self.assertEqual(esc_res.status_code, 200)
        self.assertEqual(esc_res.data["status"], "ESCALATED")

        # 12. Compliance Officer reviews & finalizes SAR
        nova_comp = self._auth_client("compliance@novatrust.io", "NovaTrust@2026")
        comp_review = ComplianceReview.objects.get(investigation_id=inv_id)
        dec_res = nova_comp.post(
            f"/api/v1/compliance/reviews/{comp_review.id}/submit_decision/",
            {"decision": "SAR_FILED", "decision_notes": "SAR filed with FIU.", "regulatory_reference": "FIU-NV-2026-01"},
            format="json",
        )
        self.assertEqual(dec_res.status_code, 200)
        self.assertTrue(dec_res.data["is_finalized"])

        # 13. Auditor views investigation history & exports report
        auditor = self._auth_client("auditor@apexbank.io")
        self.assertEqual(auditor.get("/api/v1/investigations/cases/").status_code, 200)
        export_res = auditor.post("/api/v1/analytics/reports/export/", {"report_type": "audit_activity", "format": "csv"}, format="json")
        self.assertEqual(export_res.status_code, 200)
        xlsx_res = auditor.post("/api/v1/analytics/reports/export/", {"report_type": "suspicious_transactions", "format": "excel"}, format="json")
        self.assertEqual(xlsx_res.status_code, 200)
        pdf_res = auditor.post("/api/v1/analytics/reports/export/", {"report_type": "investigations", "format": "pdf"}, format="json")
        self.assertEqual(pdf_res.status_code, 200)

        # 14. Super Admin monitors overall platform statistics
        health = super_admin.get("/api/v1/analytics/system-health/")
        self.assertEqual(health.status_code, 200)
        self.assertGreaterEqual(health.data["counts"]["institutions"], 3)

# Covers all 14 end-to-end institutional onboarding, import, detection, investigation, SAR, and export flows
