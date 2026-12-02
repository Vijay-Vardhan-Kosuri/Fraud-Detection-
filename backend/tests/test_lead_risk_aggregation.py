from django.test import TestCase
from apps.detection.ml_engine import aggregate_risk_score, classify_risk_level


class LeadRiskAggregationTests(TestCase):
    def test_calibrated_aggregation_boosts_high_signal(self):
        score, method = aggregate_risk_score(rule_score=90.0, iso_score=20.0, rf_prob=0.1, xgb_prob=0.1)
        self.assertEqual(method, "CALIBRATED_WEIGHTED_MAX_BOOST")
        self.assertGreater(score, 45.0)
        self.assertEqual(classify_risk_level(85.0), "CRITICAL")
        self.assertEqual(classify_risk_level(15.0), "LOW")
