"""Quantitative claim detector: scores text for measurable comparisons."""

from __future__ import annotations

import re


class QuantitativeClaimDetector:
    """Detect numerical comparisons, benchmarks, and performance claims."""

    name = "quantitative"
    weight = 0.25

    PATTERNS = [
        r"\b\d+(\.\d+)?%",
        r"\b\d+x\b",
        r"\b(faster|slower|larger|smaller|better|worse) (than|by)\b",
        r"\b(before|after).*\b(before|after)\b",
        r"\b(from \d+.* to \d+)",
        r"\b(reduced|increased|improved|decreased) by\b",
        r"\b\d+ (seconds?|minutes?|hours?|ms|milliseconds?)\b",
    ]

    def score(self, text: str) -> float:
        """Return 0.0-1.0 based on quantitative-pattern matches.

        Two or more pattern matches saturate at 1.0.
        """
        text_lower = text.lower()
        matches = sum(1 for p in self.PATTERNS if re.search(p, text_lower))
        return min(1.0, matches / 2.0)
