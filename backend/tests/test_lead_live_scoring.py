from decimal import Decimal
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone
from apps.detection.ml_engine import score_transaction
from apps.institutions.models import Institution
from apps.transactions.models import Customer, Transaction


class LeadLiveScoringTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_fraudguard")

    def test_score_transaction_creates_assessment_and_alert(self):
        inst = Institution.objects.get(code="APEXBANK")
        cust = Customer.objects.filter(institution=inst).first()
        tx = Transaction.objects.create(
            institution=inst, customer=cust, transaction_id="LIVE-SCORE-TEST-1",
            amount=Decimal("95000.00"), timestamp=timezone.now(), transaction_type="INTERNATIONAL_TRANSFER",
            payment_method="WIRE", merchant_category="CRYPTO_EXCHANGE", origin_location="Lagos, NG",
            device_id="DEV-ROGUE", customer_historical_avg=Decimal("1000.00"),
        )
        assessment = score_transaction(tx, create_alert_if_needed=True)
        self.assertGreaterEqual(assessment.overall_score, 30.0)
        self.assertTrue(hasattr(tx, "fraud_alert"))
