"""Protocol definition for signal detectors."""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class SignalDetector(Protocol):
    """Interface that all signal detectors must satisfy."""

    name: str
    weight: float

    def score(self, text: str) -> float:
        """Return a 0.0-1.0 signal score for the given text."""
        ...
