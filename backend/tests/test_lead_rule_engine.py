from decimal import Decimal
from django.test import TestCase
from django.utils import timezone
from apps.detection.ml_engine import evaluate_rules, extract_feature_vector
from apps.detection.models import FraudDetectionRule
from apps.institutions.models import Institution
from apps.transactions.models import Customer, Transaction


class LeadRuleEngineTests(TestCase):
    def test_evaluate_rules_triggers_high_amount(self):
        inst = Institution.objects.create(name="RuleBank", code="RLB01", contact_email="rl@rlb.io")
        cust = Customer.objects.create(
            institution=inst, customer_id="RL-C1", home_location="Mumbai, IN",
            avg_transaction_amount=Decimal("1000.00"), total_transactions=5,
        )
        FraudDetectionRule.objects.create(
            name="Amount Ratio > 5x", rule_type="HIGH_AMOUNT_RATIO", description="Test", threshold_value=5.0, weight_points=30.0
        )
        tx = Transaction.objects.create(
            institution=inst, customer=cust, transaction_id="RL-TX-1",
            amount=Decimal("50000.00"), timestamp=timezone.now(), transaction_type="CARD_PAYMENT",
            payment_method="CREDIT_CARD", merchant_category="RETAIL", origin_location="Mumbai, IN",
            customer_historical_avg=Decimal("1000.00"),
        )
        feats = extract_feature_vector(tx, cust, recent_txs=[])
        score, triggered, _ = evaluate_rules(tx, cust, feats)
        self.assertGreaterEqual(score, 30.0)
        self.assertEqual(len(triggered), 1)
