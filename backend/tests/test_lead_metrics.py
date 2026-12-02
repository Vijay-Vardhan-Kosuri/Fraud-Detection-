import numpy as np
from django.test import SimpleTestCase
from apps.detection.ml_engine import _compute_metrics


class LeadMetricsTests(SimpleTestCase):
    def test_compute_metrics_returns_roc_pr_and_confusion_matrix(self):
        y_true = np.array([0, 0, 0, 1, 1])
        y_pred = np.array([0, 0, 1, 1, 1])
        y_prob = np.array([0.1, 0.2, 0.6, 0.8, 0.9])
        res = _compute_metrics(y_true, y_pred, y_prob)
        self.assertEqual(res["confusion_matrix"]["tp"], 2)
        self.assertGreater(res["pr_auc"], 0.7)
        self.assertGreater(len(res["roc_curve"]), 1)
