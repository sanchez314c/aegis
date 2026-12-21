"""Opinion signal detector: scores text for subjective claims and recommendations."""

from __future__ import annotations

import re


class OpinionSignalDetector:
    """Detect opinion language: recommendations, preferences, value judgments."""

    name = "opinion_signal"
    weight = 0.20

    PATTERNS = [
        r"\b(should|shouldn't|must|never|always)\b",
        r"\b(better|worse|best|worst|terrible|excellent|amazing|awful)\b",
        r"\b(recommend|avoid|prefer|hate|love)\b",
        r"\b(overrated|underrated|overengineered|over-engineered)\b",
        r"\b(hot take|unpopular opinion|controversial)\b",
        r"\bI (think|believe|feel|suspect)\b",
    ]

    def score(self, text: str) -> float:
        """Return 0.0-1.0 based on opinion-pattern matches.

        Two or more pattern matches saturate at 1.0.
        """
        text_lower = text.lower()
        matches = sum(1 for p in self.PATTERNS if re.search(p, text_lower))
        return min(1.0, matches / 2.0)
