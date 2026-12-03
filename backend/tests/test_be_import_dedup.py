from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from apps.institutions.models import Institution
from apps.transactions.services import import_transactions_dataset


class ImportDeduplicationTests(TestCase):
    def test_duplicate_and_invalid_rows_reported_accurately(self):
        inst = Institution.objects.create(name="ImpBank", code="IMP01", contact_email="imp@imp.io")
        csv_bytes = (
            b"transaction_id,customer_id,amount,timestamp\n"
            b"TX-1,C-1,1200,2026-12-01T10:00:00Z\n"
            b"TX-1,C-1,1200,2026-12-01T10:00:00Z\n"
            b"TX-2,C-1,-50,2026-12-01T10:05:00Z\n"
        )
        batch = import_transactions_dataset(
            uploaded_file=SimpleUploadedFile("dup.csv", csv_bytes), institution=inst, uploaded_by=None, run_detection=False
        )
        self.assertEqual(batch.imported_rows, 1)
        self.assertEqual(batch.duplicate_rows, 1)
        self.assertEqual(batch.invalid_rows, 1)
