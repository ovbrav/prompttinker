"""The web demo's JavaScript port must give exactly the same results as the Python package."""

import csv
import json
import shutil
import subprocess
import unittest
from pathlib import Path

from prompttinker.checker import check
from prompttinker.local import improve_local
from prompttinker.recipes import find_recipe

ROOT = Path(__file__).resolve().parent.parent

EXTRA = [
    "hey can you please make me a meal plan. I'm vegetarian and broke.",
    "what is a black hole?",
    "i want to learn python",
    "do my homework",
    "make it better",
    "a",
    "summary of this article",
    "Write a 500-word essay on climate change for my 10th grade class. Use 3 sources.",
    "can you summarize this?",
    "write me a rap about pizza",
    "For example, \"hello\" should become \"HELLO\". Write a function that does that.",
]


def ideas():
    out = list(EXTRA)
    for name in ("ideas.csv", "heldout.csv"):
        with open(ROOT / "eval" / name, newline="", encoding="utf-8") as fh:
            out += [row["idea"] for row in csv.DictReader(fh)]
    return out


@unittest.skipUnless(shutil.which("node"), "Node.js is not installed")
class WebParityTests(unittest.TestCase):
    def test_data_js_is_up_to_date(self):
        before = (ROOT / "web" / "data.js").read_text(encoding="utf-8")
        subprocess.run(["python3" if shutil.which("python3") else "python", "scripts/build_web.py"],
                       cwd=ROOT, check=True, capture_output=True)
        self.assertEqual(before, (ROOT / "web" / "data.js").read_text(encoding="utf-8"),
                         "web/data.js was stale; it has been regenerated, commit it.")

    def test_js_matches_python(self):
        items = ideas()
        proc = subprocess.run(["node", str(ROOT / "web" / "node_harness.js")], input=json.dumps(items),
                              capture_output=True, text=True, check=True, encoding="utf-8")
        for js in json.loads(proc.stdout):
            idea = js["idea"]
            py = improve_local(idea)
            with self.subTest(idea=idea):
                self.assertEqual(js["recipe"], find_recipe(idea).name)
                self.assertEqual(js["prompt"], py.prompt)
                self.assertEqual(js["changes"], py.changes)
                self.assertEqual(js["open_questions"], py.open_questions)
                self.assertEqual(js["check_before"], check(idea).to_dict())
                self.assertEqual(js["check_after"], check(py.prompt).to_dict())


if __name__ == "__main__":
    unittest.main()
