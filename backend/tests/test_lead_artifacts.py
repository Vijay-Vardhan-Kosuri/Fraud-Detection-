from django.test import SimpleTestCase
from apps.detection.ml_engine import get_artifacts_dir


class LeadArtifactPathTests(SimpleTestCase):
    def test_artifacts_dir_exists(self):
        p = get_artifacts_dir()
        self.assertTrue(p.exists() and p.is_dir())
