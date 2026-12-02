from django.core.management import call_command
from django.test import TestCase
from apps.detection.models import ModelEvaluationResult
from apps.transactions.models import Transaction


class LeadSeedPipelineTests(TestCase):
    def test_seed_trains_models_and_scores_synthetic_corpus(self):
        call_command("seed_fraudguard")
        self.assertGreaterEqual(Transaction.objects.filter(is_synthetic=True).count(), 250)
        self.assertTrue(ModelEvaluationResult.objects.filter(model_type="XGBOOST", split_type="TEST").exists())
