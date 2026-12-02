from decimal import Decimal
from django.test import TestCase
from django.utils import timezone
from apps.detection.ml_engine import extract_feature_vector
from apps.institutions.models import Institution
from apps.transactions.models import Customer, Transaction


class LeadFeatureEngineeringTests(TestCase):
    def test_feature_vector_captures_spending_ratio_and_unusual_location(self):
        inst = Institution.objects.create(name="FEBank", code="FEB01", contact_email="fe@feb.io")
        cust = Customer.objects.create(
            institution=inst, customer_id="FE-C1", home_location="Mumbai, IN",
            avg_transaction_amount=Decimal("1000.00"), std_transaction_amount=Decimal("200.00"),
            total_transactions=10, preferred_locations=["Mumbai, IN"], known_devices=["DEV-1"],
        )
        tx = Transaction.objects.create(
            institution=inst, customer=cust, transaction_id="FE-TX-1",
            amount=Decimal("75000.00"), timestamp=timezone.now(), transaction_type="INTERNATIONAL_TRANSFER",
            payment_method="WIRE", merchant_category="CRYPTO_EXCHANGE", origin_location="Lagos, NG",
            device_id="DEV-NEW", customer_historical_avg=Decimal("1000.00"),
        )
        feats = extract_feature_vector(tx, cust, recent_txs=[])
        self.assertGreaterEqual(feats["amount_to_avg_ratio"], 70.0)
        self.assertEqual(feats["is_unusual_location"], 1.0)
        self.assertEqual(feats["is_new_device"], 1.0)
