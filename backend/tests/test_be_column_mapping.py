from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase
from apps.transactions.services import infer_column_mapping, preview_upload_dataset


class ColumnMappingPreviewTests(SimpleTestCase):
    def test_alias_inference_and_missing_value_preview(self):
        csv_bytes = b"txn_id,cust_id,tx_amount,tx_time,city\nT1,C1,500,2026-12-01T10:00:00Z,\n"
        f = SimpleUploadedFile("sample.csv", csv_bytes, content_type="text/csv")
        preview = preview_upload_dataset(f)
        self.assertEqual(preview["suggested_mapping"]["transaction_id"], "txn_id")
        self.assertEqual(preview["missing_values"]["city"], 1)
