"""Rule-based prompt scorer.

Scores a prompt on six dimensions (0-10 each) without calling any AI model.
Everything here is deterministic, so the same prompt always gets the same score.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

DIMENSIONS = (
    "clear_task",
    "context",
    "constraints",
    "output_format",
    "examples",
    "ambiguity",
)

LABELS = {
    "clear_task": "Clear task",
    "context": "Context",
    "constraints": "Constraints",
    "output_format": "Output format",
    "examples": "Examples",
    "ambiguity": "Ambiguity",
}

ACTION_VERBS = {
    "write", "create", "make", "build", "generate", "explain", "summarize",
    "summarise", "list", "describe", "compare", "analyze", "analyse", "draft",
    "plan", "design", "translate", "rewrite", "edit", "review", "suggest",
    "brainstorm", "give", "find", "help", "teach", "outline", "convert",
    "fix", "debug", "calculate", "recommend", "classify", "extract", "answer",
    "evaluate", "improve", "propose", "prepare", "compose", "produce", "tell",
}

CONTEXT_CUES = (
    r"\byou are\b", r"\bact as\b", r"\bi am\b", r"\bi'm\b", r"\bmy\b",
    r"\bfor (a|an|my|the)\b", r"\baudience\b", r"\bbecause\b", r"\bgoal\b",
    r"\bbackground\b", r"\bcontext\b", r"\bso that\b", r"\bbeginner\b",
    r"\bexpert\b", r"\bstudent\b", r"\bwho\b",
)

CONSTRAINT_CUES = (
    r"\bmust\b", r"\bshould\b", r"\bdo not\b", r"\bdon't\b", r"\bavoid\b",
    r"\bonly\b", r"\bunder\b", r"\bat most\b", r"\bat least\b", r"\bno more than\b",
    r"\blimit\b", r"\bwithin\b", r"\bmaximum\b", r"\bminimum\b", r"\bkeep\b",
    r"\b\d+\s*(words?|sentences?|paragraphs?|bullets?|items?|minutes?|days?|weeks?|hours?|steps?)\b",
)

FORMAT_CUES = (
    r"\btable\b", r"\bbullet", r"\blist\b", r"\bjson\b", r"\bmarkdown\b",
    r"\bheadings?\b", r"\bsections?\b", r"\bnumbered\b", r"\bsteps?\b",
    r"\bparagraphs?\b", r"\bformat\b", r"\bcsv\b", r"\bcode block\b",
    r"\boutline\b", r"\bsummary\b", r"\bone sentence\b",
)

EXAMPLE_CUES = (
    r"\bfor example\b", r"\be\.g\.", r"\bexample\b", r"\bsuch as\b",
    r"\blike this\b", r"\bsample\b", r"\binput:\s", r"\boutput:\s", r"\"[^\"]{3,}\"",
)

VAGUE_WORDS = (
    "something", "stuff", "things", "thing", "good", "nice", "better", "some",
    "etc", "whatever", "anything", "kind of", "sort of", "maybe", "somehow",
    "a bit", "cool", "interesting", "awesome",
)

TIPS = {
    "clear_task": "Start with a direct instruction verb (Write, Explain, Create...) and say exactly what you want back.",
    "context": "Say who the answer is for and why you need it, or give the AI a role (\"You are a...\").",
    "constraints": "Add limits: length, tone, what to avoid, or numbers like \"5 items\" or \"under 200 words\".",
    "output_format": "Say how the answer should look: a table, bullet list, numbered steps, headings, JSON...",
    "examples": "Show one example of what a good answer looks like, or name something similar.",
    "ambiguity": "Replace vague words (something, good, stuff, better) with specific ones.",
}


@dataclass
class CheckResult:
    prompt: str
    scores: dict = field(default_factory=dict)
    tips: dict = field(default_factory=dict)

    @property
    def overall(self) -> float:
        if not self.scores:
            return 0.0
        return round(sum(self.scores.values()) / len(self.scores), 1)

    def to_dict(self) -> dict:
        return {
            "overall": self.overall,
            "scores": dict(self.scores),
            "tips": dict(self.tips),
        }


def _count(patterns, text: str) -> int:
    return sum(1 for p in patterns if re.search(p, text, flags=re.IGNORECASE))


def _clamp(value: float) -> int:
    return max(0, min(10, int(round(value))))


def _words(text: str) -> list:
    return re.findall(r"[A-Za-z']+", text.lower())


def score_clear_task(text: str) -> int:
    words = _words(text)
    if not words:
        return 0
    score = 2
    first_words = words[:6]
    if any(w in ACTION_VERBS for w in first_words):
        score += 4
    elif any(w in ACTION_VERBS for w in words):
        score += 2
    if len(words) >= 6:
        score += 2
    if len(words) >= 15:
        score += 1
    if re.search(r"^\s*(task|goal)\s*:", text, flags=re.IGNORECASE | re.MULTILINE):
        score += 1
    return _clamp(score)


def score_context(text: str) -> int:
    hits = _count(CONTEXT_CUES, text)
    words = len(_words(text))
    score = hits * 2 + (2 if words >= 25 else 1 if words >= 12 else 0)
    if re.search(r"^\s*(context|background|about me)\s*:", text, flags=re.IGNORECASE | re.MULTILINE):
        score += 2
    return _clamp(score)


def score_constraints(text: str) -> int:
    hits = _count(CONSTRAINT_CUES, text)
    score = hits * 2
    if re.search(r"^\s*(requirements|constraints|rules)\s*:", text, flags=re.IGNORECASE | re.MULTILINE):
        score += 2
        # Each bulleted rule under such a heading is a constraint too.
        bullets = len(re.findall(r"^\s*[-*]\s+\S", text, flags=re.MULTILINE))
        score += min(bullets, 4)
    return _clamp(score)


def score_output_format(text: str) -> int:
    hits = _count(FORMAT_CUES, text)
    score = hits * 3
    if re.search(r"^\s*(output|format|output format)\s*:", text, flags=re.IGNORECASE | re.MULTILINE):
        score += 3
    return _clamp(score)


def score_examples(text: str) -> int:
    hits = _count(EXAMPLE_CUES, text)
    return _clamp(hits * 4)


def score_ambiguity(text: str) -> int:
    """Higher is better: 10 means no vague wording found."""
    lowered = " " + text.lower() + " "
    vague = sum(len(re.findall(r"\b" + re.escape(w) + r"\b", lowered)) for w in VAGUE_WORDS)
    words = len(_words(text))
    score = 10 - vague * 2
    if words < 5:
        score -= 4
    elif words < 10:
        score -= 2
    return _clamp(score)


SCORERS = {
    "clear_task": score_clear_task,
    "context": score_context,
    "constraints": score_constraints,
    "output_format": score_output_format,
    "examples": score_examples,
    "ambiguity": score_ambiguity,
}


def check(prompt: str) -> CheckResult:
    """Score a prompt on all six dimensions. Tips are given for scores under 7."""
    text = prompt or ""
    result = CheckResult(prompt=text)
    for dim in DIMENSIONS:
        score = SCORERS[dim](text)
        result.scores[dim] = score
        if score < 7:
            result.tips[dim] = TIPS[dim]
    return result
