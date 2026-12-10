import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class ExamplesUpToDateTests(unittest.TestCase):
    def test_examples_md_matches_code(self):
        """examples.md must be regenerated (scripts/make_examples.py) whenever the improver changes."""
        before = (ROOT / "examples.md").read_text(encoding="utf-8")
        subprocess.run([sys.executable, "scripts/make_examples.py"], cwd=ROOT, check=True, capture_output=True)
        after = (ROOT / "examples.md").read_text(encoding="utf-8")
        self.assertEqual(before, after, "examples.md was out of date; it has been regenerated, commit it.")


if __name__ == "__main__":
    unittest.main()
