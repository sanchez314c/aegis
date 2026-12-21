"""Engagement signal model: post-publish performance tracking."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class EngagementSignal:
    draft_id: str
    day1_metrics: dict = field(default_factory=dict)
    day7_metrics: dict = field(default_factory=dict)
    normalized_breakout: float = 0.0
    confidence: float = 0.4
