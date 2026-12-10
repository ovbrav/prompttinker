"""Shared result type for both improvers (local and AI)."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ImproveResult:
    original: str
    prompt: str
    changes: list = field(default_factory=list)
    # Questions whose answers would make the prompt better and that are still
    # unanswered (shown to the user as "fill in the [brackets]").
    open_questions: list = field(default_factory=list)
    source: str = "local"  # "local" or "ai"

    def to_dict(self) -> dict:
        return {
            "original": self.original,
            "prompt": self.prompt,
            "changes": list(self.changes),
            "open_questions": list(self.open_questions),
            "source": self.source,
        }
