"""Decision signal detector: scores text for technology/design decisions."""

from __future__ import annotations

import re


class DecisionSignalDetector:
    """Detect decision language: rationale, tradeoffs, migrations, comparisons."""

    name = "decision_signal"
    weight = 0.30

    PATTERNS = [
        r"\b(because|since)\b.*\b(switch|chang|replac|chose|picked|went with|opted)",
        r"\b(switch|chang|replac|chose|picked|went with|opted)\w*\b.*\b(because|since)\b",
        r"\b(instead of|rather than|over)\b",
        r"\b(switched (to|from)|migrated (to|from)|moved (to|from)|replaced .+ with)\b",
        r"\b(decided to|chose to|went with)\b",
        r"\b(tradeoff|trade-off|compromise|constraint)\b",
        r"\b(pros? and cons?|advantage|disadvantage|downside|upside)\b",
    ]

    def score(self, text: str) -> float:
        """Return 0.0-1.0 based on decision-pattern matches.

        Two or more pattern matches saturate at 1.0.
        """
        text_lower = text.lower()
        matches = sum(1 for p in self.PATTERNS if re.search(p, text_lower))
        return min(1.0, matches / 2.0)
