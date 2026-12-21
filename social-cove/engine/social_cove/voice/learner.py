"""Learn voice preferences from user interactions with drafts.

Analyzes diffs between original and rewritten drafts (injection learning)
and surface characteristics of approved drafts (approval learning) to
continuously refine the EditorialVoice and SurfaceStyle models.
"""

from __future__ import annotations

import re
import sqlite3

from social_cove.models.atom import Atom, AtomType
from social_cove.models.voice import (
    EditorialVoice,
    SurfaceStyle,
    get_editorial_voice,
    get_surface_style,
    save_editorial_voice,
    save_surface_style,
)

# ---------------------------------------------------------------------------
# Hedging patterns
# ---------------------------------------------------------------------------

_HEDGING_PATTERNS: list[str] = [
    r"\bit seems\b",
    r"\bperhaps\b",
    r"\bmaybe\b",
    r"\bmight\b",
    r"\bcould be\b",
    r"\bpossibly\b",
    r"\bI think\b",
    r"\bprobably\b",
    r"\bresults may vary\b",
    r"\bgenerally\b",
    r"\btypically\b",
    r"\btends to\b",
]

_CONTRACTION_PATTERN = re.compile(
    r"\b(?:can't|won't|shouldn't|wouldn't|couldn't|doesn't|don't|isn't|aren't|wasn't"
    r"|weren't|haven't|hasn't|hadn't|didn't|it's|that's|there's|here's|what's|who's"
    r"|let's|we've|they've|I've|you've|we're|they're|you're|I'm|he's|she's)\b",
    re.IGNORECASE,
)

# Learning rate: how much each interaction shifts the model (0..1)
_LEARN_RATE = 0.1


def _count_hedges(text: str) -> int:
    """Count hedging phrases in text."""
    count = 0
    for pattern in _HEDGING_PATTERNS:
        count += len(re.findall(pattern, text, re.IGNORECASE))
    return count


def _word_count(text: str) -> int:
    """Count words in text."""
    return len(text.split())


def _sentence_count(text: str) -> int:
    """Count sentences by splitting on sentence-ending punctuation."""
    sentences = re.split(r"[.!?]+", text)
    return max(1, len([s for s in sentences if s.strip()]))


def _contraction_count(text: str) -> int:
    """Count contractions in text."""
    return len(_CONTRACTION_PATTERN.findall(text))


def _atom_type_overlap(text: str, atoms: list[Atom]) -> dict[str, float]:
    """Compute word overlap ratio between text and each atom type.

    Groups atoms by type, counts how many words from each group appear
    in the text, returns {atom_type: overlap_ratio}.
    """
    text_words = set(text.lower().split())
    type_groups: dict[str, list[str]] = {}
    for atom in atoms:
        key = atom.atom_type.value
        if key not in type_groups:
            type_groups[key] = []
        type_groups[key].extend(atom.content.lower().split())

    result: dict[str, float] = {}
    for atype, words in type_groups.items():
        if not words:
            result[atype] = 0.0
            continue
        unique_words = set(words)
        matched = len(unique_words & text_words)
        result[atype] = matched / len(unique_words) if unique_words else 0.0

    return result


class VoiceLearner:
    """Learn voice preferences from user interactions."""

    def __init__(self, db_conn: sqlite3.Connection) -> None:
        self.conn = db_conn

    def learn_from_injection(
        self,
        original: str,
        rewrite: str,
        atoms: list[Atom],
    ) -> None:
        """Analyze diff between original draft and the rewrite after injection.

        Detects:
        - Which atom types were amplified (more content from them in rewrite)
        - Which were suppressed (less content from them in rewrite)
        - Were claims sharpened (hedging removed) or softened (hedging added)
        - Cross-references added (new atom types appearing)

        Updates editorial voice weights in DB.
        """
        voice = get_editorial_voice(self.conn)

        # Compare atom type overlap between original and rewrite
        orig_overlap = _atom_type_overlap(original, atoms)
        rewrite_overlap = _atom_type_overlap(rewrite, atoms)

        for atype in set(list(orig_overlap.keys()) + list(rewrite_overlap.keys())):
            orig_score = orig_overlap.get(atype, 0.0)
            new_score = rewrite_overlap.get(atype, 0.0)
            delta = new_score - orig_score

            if delta > 0.1:
                # Atom type was amplified in rewrite
                current = voice.amplified_types.get(atype, 0)
                voice.amplified_types[atype] = current + 1
                # Remove from suppressed if it was there
                voice.suppressed_types.pop(atype, None)
            elif delta < -0.1:
                # Atom type was suppressed in rewrite
                current = voice.suppressed_types.get(atype, 0)
                voice.suppressed_types[atype] = current + 1
                # Remove from amplified if it was there
                voice.amplified_types.pop(atype, None)

        # Hedging analysis: sharpening detection
        orig_hedges = _count_hedges(original)
        rewrite_hedges = _count_hedges(rewrite)
        orig_words = max(1, _word_count(original))
        rewrite_words = max(1, _word_count(rewrite))

        orig_hedge_rate = orig_hedges / orig_words
        rewrite_hedge_rate = rewrite_hedges / rewrite_words

        if rewrite_hedge_rate < orig_hedge_rate:
            # Hedging was removed: user prefers sharper content
            voice.sharpening_rate = min(1.0, voice.sharpening_rate + _LEARN_RATE)
        elif rewrite_hedge_rate > orig_hedge_rate:
            # Hedging was added: user prefers softer content
            voice.sharpening_rate = max(0.0, voice.sharpening_rate - _LEARN_RATE)

        # Check if new atom types appeared in the rewrite (cross-references)
        new_types = set(rewrite_overlap.keys()) - set(orig_overlap.keys())
        if new_types:
            voice.context_addition_rate = min(
                1.0, voice.context_addition_rate + _LEARN_RATE
            )

        save_editorial_voice(self.conn, voice)

    def learn_from_approval(self, draft) -> None:
        """Analyze surface characteristics of an approved draft.

        Extracts:
        - Average sentence length (words per sentence)
        - Contraction rate (contractions / total words)
        - Forbidden phrase detection (check against banned list)

        Updates surface style model to converge toward user's preferred style.
        """
        style = get_surface_style(self.conn)
        content = draft.content

        if not content or not content.strip():
            return

        # Average sentence length
        words = _word_count(content)
        sentences = _sentence_count(content)
        measured_avg = words / sentences

        # Exponential moving average toward measured value
        style.avg_sentence_length = (
            style.avg_sentence_length * (1 - _LEARN_RATE) + measured_avg * _LEARN_RATE
        )

        # Contraction rate
        contractions = _contraction_count(content)
        measured_rate = contractions / max(1, words)
        # Normalize: typical contraction rate is 0-0.1 of total words;
        # scale to 0..1 range (0.1 contractions/word = rate 1.0)
        normalized_rate = min(1.0, measured_rate * 10)
        style.contraction_rate = (
            style.contraction_rate * (1 - _LEARN_RATE) + normalized_rate * _LEARN_RATE
        )

        # Forbidden phrase detection: if a phrase appears in approved content,
        # remove it from forbidden list (user is OK with it)
        if style.forbidden_phrases:
            approved_phrases: list[str] = []
            for phrase in style.forbidden_phrases:
                if phrase.lower() not in content.lower():
                    approved_phrases.append(phrase)
            style.forbidden_phrases = approved_phrases

        save_surface_style(self.conn, style)

    def get_current_voice(self) -> tuple[EditorialVoice, SurfaceStyle]:
        """Load current EditorialVoice + SurfaceStyle from DB."""
        voice = get_editorial_voice(self.conn)
        style = get_surface_style(self.conn)
        return voice, style
