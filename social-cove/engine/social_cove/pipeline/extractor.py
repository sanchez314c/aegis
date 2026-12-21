"""Atom extractor: scores segments and produces atom candidates."""

from __future__ import annotations

import re
from dataclasses import dataclass

from social_cove.detectors.decision_signal import DecisionSignalDetector
from social_cove.detectors.ner_density import NERDensityDetector
from social_cove.detectors.opinion_signal import OpinionSignalDetector
from social_cove.detectors.quantitative import QuantitativeClaimDetector
from social_cove.models.atom import AtomType
from social_cove.pipeline.segmenter import Segment


@dataclass
class AtomCandidate:
    """A potential atom extracted from a segment, pending deduplication."""

    content: str
    atom_type: AtomType
    specificity: float
    signal_scores: dict[str, float]
    source_segment: Segment


# Frustration markers
_FRUSTRATION_RE = re.compile(
    r"\b(bug|bugs|broke|broken|failed|failure|error|errors|crash|crashed|damn|hell|"
    r"wasted|frustrat|annoying|infuriating|wtf|ugh|argh|nightmare|pain)\b",
    re.IGNORECASE,
)

# Breakthrough markers
_BREAKTHROUGH_RE = re.compile(
    r"\b(finally|eureka|works!|solved|breakthrough|figured out|got it working|"
    r"fixed it|nailed it|cracked it|aha|success)\b",
    re.IGNORECASE,
)


def _classify_atom_type(signal_scores: dict[str, float], text: str) -> AtomType:
    """Determine atom type from dominant signal and content markers."""
    # Check content-based markers first (they override signal dominance)
    has_frustration = bool(_FRUSTRATION_RE.search(text))
    has_breakthrough = bool(_BREAKTHROUGH_RE.search(text))

    if has_breakthrough and not has_frustration:
        return AtomType.BREAKTHROUGH
    if has_frustration and not has_breakthrough:
        return AtomType.FRUSTRATION

    # Count how many signal types are above 0.5
    high_signals = [name for name, score in signal_scores.items() if score > 0.5]
    if len(high_signals) > 1:
        return AtomType.COMBINATION

    # Find the dominant signal
    if not signal_scores:
        return AtomType.TECHNIQUE

    dominant = max(signal_scores, key=lambda k: signal_scores[k])
    dominant_score = signal_scores[dominant]

    # Need at least some signal to claim dominance
    if dominant_score < 0.1:
        return AtomType.TECHNIQUE

    type_map = {
        "decision_signal": AtomType.DECISION,
        "quantitative": AtomType.METRIC,
        "opinion_signal": AtomType.OPINION,
        "ner_density": AtomType.TECHNIQUE,
    }

    return type_map.get(dominant, AtomType.TECHNIQUE)


_JUNK_CONTENT_RE = re.compile(
    r"(?i)(View order details|Shipped Carrier scan|tracking:\s*\d|"
    r"Custom label \(SKU\)|Edit ZIP code|shipping \$|"
    r"^\s*\d{2}-\d{5}-\d{5}|"
    r"Who painted the|What year was|circa \d{4}|"
    r"^\s*PROTOCOL COMPLETE|^\s*ANALYZING\.\.\.|"
    r"^\s*Session Tracker:|"
    r"<task-notification|task-notifi|"
    r"\bwalha\d+\b|\bwalt[a-z]+\d+\b|"
    r"Le Pera Solo Seat|Harley Davidson Big Twin|"
    r"Biltwell|Sportster Black|Scrambler Exhaust|"
    r"Motorcycle Oil \d+[LQ]|Smoke Visor|"
    r"brandon gaal|rockstar\d+)"
)

_INSIGHT_MARKERS = re.compile(
    r"(?i)(switched|chose|decided|realized|discovered|figured out|"
    r"the fix|root cause|the problem was|turned out|"
    r"instead of|better approach|key insight|"
    r"built|created|implemented|shipped|deployed|"
    r"performance|latency|throughput|"
    r"architecture|pattern|design|refactor|"
    r"bug|corruption|regression|"
    r"lesson|takeaway|principle)"
)


class AtomExtractor:
    """Score segments using signal detectors and produce atom candidates."""

    def __init__(
        self,
        detectors=None,
        threshold: float = 0.40,
        single_signal_bypass: float = 0.65,
    ) -> None:
        self.detectors = detectors or [
            NERDensityDetector(),
            DecisionSignalDetector(),
            QuantitativeClaimDetector(),
            OpinionSignalDetector(),
        ]
        self.threshold = threshold
        self.single_signal_bypass = single_signal_bypass

    def extract(self, segments: list[Segment]) -> list[AtomCandidate]:
        """Extract atom candidates from TECHNICAL and NARRATIVE segments.

        For each qualifying segment:
        1. Compute composite specificity from all detectors (weighted sum)
        2. Pass if composite >= threshold OR any single signal >= single_signal_bypass
        3. Classify atom_type based on dominant signal + content analysis
        """
        candidates: list[AtomCandidate] = []

        for segment in segments:
            if segment.classification not in ("TECHNICAL", "NARRATIVE"):
                continue

            text = segment.text

            # Reject junk content (order data, trivia, raw tool output)
            if _JUNK_CONTENT_RE.search(text):
                continue

            signal_scores: dict[str, float] = {}
            weighted_sum = 0.0
            total_weight = 0.0

            for detector in self.detectors:
                score = detector.score(text)
                signal_scores[detector.name] = score
                weighted_sum += score * detector.weight
                total_weight += detector.weight

            specificity = weighted_sum / total_weight if total_weight > 0 else 0.0

            max_single = max(signal_scores.values()) if signal_scores else 0.0
            passes_composite = specificity >= self.threshold
            passes_single = max_single >= self.single_signal_bypass

            if not passes_composite and not passes_single:
                continue

            # Low-confidence atoms need an insight marker to pass
            if specificity < 0.45 and not _INSIGHT_MARKERS.search(text):
                continue

            atom_type = _classify_atom_type(signal_scores, text)

            candidates.append(
                AtomCandidate(
                    content=text,
                    atom_type=atom_type,
                    specificity=specificity,
                    signal_scores=signal_scores,
                    source_segment=segment,
                )
            )

        return candidates
