"""Offline prompt improver. No AI model, no internet, no setup.

It turns a rough idea ("make me a workout plan") into a structured prompt:
an expert role, a direct task, the details the answer depends on, requirements
that matter for that kind of request, and an output format. Details the user
hasn't given are either asked for (interactive mode) or left as clearly
marked [blanks], and the AI is told how to handle any blank that remains.

Every line in "What changed" describes something this module actually did.
"""

from __future__ import annotations

import re
from typing import Callable

from .recipes import Recipe, find_recipe
from .result import ImproveResult

AskFn = Callable[[str], str]

_LEADING_FILLER = re.compile(r"^(hey|hi|hello|yo|ok|okay|so|um+|uh+)\b[,!.\s]*", re.IGNORECASE)
_POLITE_ASK = re.compile(
    r"^((can|could|would|will) you\s+(please\s+)?|please\s+|pls\s+|plz\s+)", re.IGNORECASE
)
_WANT_TO = re.compile(
    r"^(i want to|i need to|i'd like to|i would like to|help me( to)?|teach me( how)?( to)?)\s+", re.IGNORECASE
)
_WANT_THING = re.compile(r"^(i want|i need|i'd like|i would like)\s+", re.IGNORECASE)
_GENERIC_VERB = re.compile(
    r"^(make|give|get|create|write|generate|produce|come up with|build|draft|put together|prepare|do)"
    r"(\s+(me|us))?\b\s*",
    re.IGNORECASE,
)
_ACTION_START = re.compile(
    r"^(explain|summari[sz]e|compare|plan|design|translate|rewrite|edit|review|suggest|brainstorm|"
    r"list|describe|analy[sz]e|outline|convert|fix|debug|calculate|recommend|teach|find|tell|show|"
    r"proofread|improve|organi[sz]e|help)\b",
    re.IGNORECASE,
)
_QUESTION_START = re.compile(r"^(what|how|why|when|where|who|which|should|is|are)\b", re.IGNORECASE)
_WEAK_QUESTION_START = re.compile(r"^(do|does|did|can|could|would|will)\b", re.IGNORECASE)
_MAKE_NOUNS = re.compile(
    r"\b(plan|schedule|routine|budget|itinerary|checklist|list|outline|guide|table|quiz|flashcards|timeline)\b",
    re.IGNORECASE,
)
_NO_ARTICLE = re.compile(
    r"^(a|an|the|my|our|your|his|her|their|this|that|these|those|some|one|two|three|\d+|"
    r"each|every|all|more|any)\b",
    re.IGNORECASE,
)
_FIRST_PERSON = re.compile(r"\b(me|my|i|mine|myself|us|our)\b", re.IGNORECASE)


def _tidy(text: str) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _fix_case(text: str) -> str:
    text = re.sub(r"\bi\b", "I", text)
    text = re.sub(r"\bi'(m|d|ll|ve)\b", lambda m: "I'" + m.group(1), text)
    return text[:1].upper() + text[1:] if text else text


def _article_for(phrase: str) -> str:
    return "an" if re.match(r"[aeiou]", phrase, re.IGNORECASE) else "a"


def split_request(text: str) -> tuple:
    """Return (first sentence, the rest) of the user's request."""
    text = _tidy(text)
    parts = re.split(r"(?<=[.!?])\s+", text, maxsplit=1)
    first = parts[0]
    rest = parts[1] if len(parts) > 1 else ""
    return first, rest


def rewrite_task(sentence: str, recipe: Recipe) -> str:
    """Turn the user's first sentence into a direct instruction."""
    s = _tidy(sentence).rstrip(" .!")
    is_question = s.endswith("?")
    s = s.rstrip("?").strip()

    # Strip greetings and politeness, possibly several in a row.
    for _ in range(3):
        s = _LEADING_FILLER.sub("", s)
        s = _POLITE_ASK.sub("", s)
    s = s.strip()
    if not s:
        return ""

    m = _WANT_TO.match(s)
    if m:
        rest = s[m.end():]
        return _fix_case(f"Help me {rest}.")

    if _QUESTION_START.match(s) or (is_question and _WEAK_QUESTION_START.match(s)):
        return f"Answer this question: {_fix_case(s)}?"

    s = _WANT_THING.sub("", s)

    m = _GENERIC_VERB.match(s)
    had_generic = bool(m)
    asked_for_me = bool(m and m.group(3))
    if m:
        s = s[m.end():]
        if m.group(1).lower() == "do" and s.strip():
            return _fix_case(f"Help me with {s.strip()}.")

    if not had_generic and _ACTION_START.match(s):
        return _fix_case(s) + "."

    obj = s.strip()
    if not obj:
        return ""
    pronoun = re.match(r"^(it|this|that|them|these|those)\b", obj, re.IGNORECASE)
    if pronoun or re.fullmatch(r"(a|an|the)", obj, re.IGNORECASE):
        # "make it better": nothing to restructure, so keep the user's words.
        return _fix_case(sentence.strip().rstrip(" .!?")) + "."
    verb = recipe.verb
    if not had_generic and verb in ("Explain", "Compare", "Brainstorm", "Summarize") and _MAKE_NOUNS.search(obj):
        verb = "Create"  # "study plan for my exam" is something to make, not to explain

    if verb == "Summarize":
        obj = re.sub(r"^(a |the )?(summary|recap|tl;?dr) of\s+", "", obj, flags=re.IGNORECASE)
    elif verb in ("Write", "Create", "Plan"):
        first_word = obj.split()[0]
        plural = first_word.lower().endswith("s") and not first_word.lower().endswith("ss")
        if not _NO_ARTICLE.match(obj) and not plural:
            obj = f"{_article_for(obj)} {obj}"

    task = f"{verb} {obj}"
    if asked_for_me and not _FIRST_PERSON.search(obj) and not re.search(r"\bfor\b", obj, re.IGNORECASE):
        task += " for me"
    return _fix_case(task) + "."


def _names(slots) -> str:
    return ", ".join(s.label[0].lower() + s.label[1:] for s in slots)


def _missing_slots(recipe: Recipe, text: str) -> tuple:
    missing, present = [], []
    for slot in recipe.slots:
        if slot.detect and re.search(slot.detect, text, flags=re.IGNORECASE):
            present.append(slot)
        else:
            missing.append(slot)
    return missing, present


def improve_local(
    idea: str,
    ask: AskFn | None = None,
    max_questions: int = 3,
) -> ImproveResult:
    """Improve a rough prompt without any AI model.

    ask: optional function that asks the user a question and returns the answer.
         When given, up to `max_questions` missing details are asked for.
         Empty answers leave the detail as a [blank].
    """
    original = idea or ""
    text = _tidy(original)
    if not text:
        raise ValueError("Please give a prompt or idea to improve.")

    recipe = find_recipe(text)
    first, rest = split_request(text)
    task = rewrite_task(first, recipe) or _fix_case(first)

    missing, present = _missing_slots(recipe, text)

    answers = {}
    if ask is not None:
        for slot in missing[:max_questions]:
            reply = (ask(slot.question) or "").strip()
            if reply:
                answers[slot.label] = reply

    filled = [s for s in missing if s.label in answers]
    blank = [s for s in missing if s.label not in answers]

    # ---- build the prompt -------------------------------------------------
    lines = [recipe.role, "", f"Task: {task}"]

    if rest:
        lines += ["", f"Context: {rest}"]

    if missing:
        lines += ["", f"{recipe.details_heading}:"]
        for slot in missing:
            value = answers.get(slot.label, slot.placeholder)
            lines.append(f"- {slot.label}: {value}")

    requirements = list(recipe.requirements)
    if blank:
        requirements.append(
            "If a detail above is still in [brackets], make a sensible assumption, "
            "state it in one line at the top, and continue."
        )
    lines += ["", "Requirements:"] + [f"- {r}" for r in requirements]
    lines += ["", f"Output format: {recipe.output_format}"]

    prompt = "\n".join(lines)

    # ---- describe what changed (only things we actually did) --------------
    changes = []
    first_clean = _tidy(first).rstrip(" .!?")
    if task.rstrip(".").lower() != first_clean.lower():
        changes.append(f"Rewrote your request as a direct instruction: \"{task}\"")
    changes.append(f"Added an expert role: \"{recipe.role}\"")
    if present:
        changes.append(
            "Kept details you already gave (" + _names(present) + ")."
        )
    if filled:
        changes.append(
            "Added your answers for " + _names(filled) + "."
        )
    if blank:
        changes.append(
            "Added [blanks] for details that change the answer: "
            + _names(blank)
            + ". Fill them in for a better result."
        )
    changes.append(
        f"Added {len(recipe.requirements)} requirements that make {recipe.noun} better."
    )
    changes.append(f"Specified the output format: {recipe.output_format}")
    if blank:
        changes.append("Told the AI to state its assumptions instead of guessing silently.")

    return ImproveResult(
        original=original,
        prompt=prompt,
        changes=changes,
        open_questions=[s.question for s in blank],
        source="local",
    )
