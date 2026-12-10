import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "eval"))

import evaluate  # noqa: E402


class EvaluationTests(unittest.TestCase):
    """Guards against regressions on the development set in eval/ideas.csv."""

    def test_dev_set_recipe_accuracy(self):
        report = evaluate.evaluate()
        self.assertGreaterEqual(report["recipe_accuracy"], 0.95, report["misses"])

    def test_dev_set_score_lift(self):
        report = evaluate.evaluate()
        self.assertGreaterEqual(report["avg_score_after"] - report["avg_score_before"], 5)
        self.assertGreaterEqual(report["min_score_after"], 6)


if __name__ == "__main__":
    unittest.main()
