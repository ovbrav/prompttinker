"""Measure the offline improver on a fixed set of rough ideas.

For each idea in eval/ideas.csv it checks:
  - recipe accuracy: did PromptTinker recognise the kind of request correctly?
  - score lift: checker score before and after improving

Run from the repo root:
    python eval/evaluate.py             # development set (eval/ideas.csv)
    python eval/evaluate.py --heldout   # held-out set (eval/heldout.csv): never used to tune the rules
    add --json for machine-readable output
"""

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from prompttinker.checker import check  # noqa: E402
from prompttinker.local import improve_local  # noqa: E402
from prompttinker.recipes import find_recipe  # noqa: E402


def load(path=ROOT / "eval" / "ideas.csv"):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def evaluate(rows=None):
    rows = rows or load()
    misses, before, after = [], [], []
    for row in rows:
        idea, expected = row["idea"], row["expected"]
        got = find_recipe(idea).name
        if got != expected:
            misses.append({"idea": idea, "expected": expected, "got": got})
        before.append(check(idea).overall)
        after.append(check(improve_local(idea).prompt).overall)
    n = len(rows)
    return {
        "ideas": n,
        "recipe_accuracy": round((n - len(misses)) / n, 3),
        "avg_score_before": round(sum(before) / n, 1),
        "avg_score_after": round(sum(after) / n, 1),
        "share_after_at_least_7": round(sum(a >= 7 for a in after) / n, 3),
        "min_score_after": min(after),
        "misses": misses,
    }


def main():
    path = ROOT / "eval" / ("heldout.csv" if "--heldout" in sys.argv else "ideas.csv")
    report = evaluate(load(path))
    if "--json" in sys.argv:
        print(json.dumps(report, indent=2))
        return
    print(f"Ideas evaluated:        {report['ideas']}")
    print(f"Recipe accuracy:        {report['recipe_accuracy']:.0%}")
    print(f"Average score:          {report['avg_score_before']} -> {report['avg_score_after']} (out of 10)")
    print(f"Improved prompts >= 7:  {report['share_after_at_least_7']:.0%}")
    print(f"Lowest improved score:  {report['min_score_after']}")
    if report["misses"]:
        print("\nMisrecognised:")
        for m in report["misses"]:
            print(f"  - \"{m['idea']}\": expected {m['expected']}, got {m['got']}")


if __name__ == "__main__":
    main()
