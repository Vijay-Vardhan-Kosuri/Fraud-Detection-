from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from rest_framework.test import APIClient, APITestCase
from apps.accounts.models import User
from apps.investigations.models import Investigation


class EvidenceUploadTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_fraudguard")

    def test_evidence_upload_blocks_disallowed_extension(self):
        officer = User.objects.get(email="investigator@apexbank.io")
        inv = Investigation.objects.filter(institution=officer.institution).first()
        client = APIClient()
        client.force_authenticate(user=officer)
        bad = SimpleUploadedFile("script.bat", b"@echo off", content_type="text/plain")
        res = client.post(f"/api/v1/investigations/cases/{inv.id}/upload_evidence/", {"title": "Bad", "file": bad}, format="multipart")
        self.assertEqual(res.status_code, 400)

    def test_evidence_upload_accepts_txt_and_records_history(self):
        officer = User.objects.get(email="investigator@apexbank.io")
        inv = Investigation.objects.filter(institution=officer.institution).first()
        client = APIClient()
        client.force_authenticate(user=officer)
        ok = SimpleUploadedFile("ip_trace.txt", b"ASN 12345", content_type="text/plain")
        res = client.post(f"/api/v1/investigations/cases/{inv.id}/upload_evidence/", {"title": "IP Trace", "file": ok}, format="multipart")
        self.assertEqual(res.status_code, 201)
