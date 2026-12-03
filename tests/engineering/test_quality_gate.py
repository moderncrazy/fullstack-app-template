"""Full verification aggregation must reject missing or unsuccessful jobs."""
import unittest

from scripts.ci.quality_gate import REQUIRED, gate_errors


class QualityGateTests(unittest.TestCase):
    def test_all_required_jobs_succeeded(self):
        results = dict.fromkeys(REQUIRED, {"result": "success"})
        self.assertEqual(gate_errors(results), [])

    def test_missing_failed_skipped_cancelled_results(self):
        for status in ("failure", "skipped", "cancelled", None):
            with self.subTest(status=status):
                results = dict.fromkeys(REQUIRED, {"result": "success"})
                if status is None:
                    del results["security"]
                else:
                    results["security"] = {"result": status}
                self.assertTrue(gate_errors(results))
