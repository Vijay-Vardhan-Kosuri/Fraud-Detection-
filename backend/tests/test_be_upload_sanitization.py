from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase
from apps.transactions.services import read_tabular_upload, sanitize_cell_text


class UploadSanitizationTests(SimpleTestCase):
    def test_sanitize_neutralizes_spreadsheet_formulas(self):
        self.assertEqual(sanitize_cell_text("=CMD|calc"), "'=CMD|calc")
        self.assertEqual(sanitize_cell_text("@SUM(1+1)"), "'@SUM(1+1)")

    def test_rejects_disallowed_file_extension(self):
        bad = SimpleUploadedFile("payload.exe", b"MZ", content_type="application/octet-stream")
        with self.assertRaises(ValueError):
            read_tabular_upload(bad)
