"""A/B calibration for initial voice model seeding.

Generates three pairs of text rendered from real atoms in two voice variants.
All text generation is template-based (no LLM). User picks A or B for each
dimension and the selections seed EditorialVoice + SurfaceStyle weights.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from social_cove.models.atom import Atom, AtomType
from social_cove.models.voice import (
    EditorialVoice,
    SurfaceStyle,
    save_editorial_voice,
    save_surface_style,
)

# ---------------------------------------------------------------------------
# Pair configuration
# ---------------------------------------------------------------------------

PAIR_CONFIGS: list[dict] = [
    {
        "pair_id": "confidence",
        "dimension": "confidence",
        "a_label": "Confident / Direct",
        "b_label": "Measured / Hedged",
    },
    {
        "pair_id": "depth",
        "dimension": "depth",
        "a_label": "Deep / Technical",
        "b_label": "Accessible / Brief",
    },
    {
        "pair_id": "tone",
        "dimension": "tone",
        "a_label": "Opinionated / Sharp",
        "b_label": "Neutral / Balanced",
    },
]

# ---------------------------------------------------------------------------
# Template formatters per dimension (A and B variants)
# ---------------------------------------------------------------------------

# Each formatter takes a list of atom contents and returns a short paragraph.

def _confidence_a(contents: list[str]) -> str:
    """Confident / Direct: no hedging, declarative statements."""
    parts: list[str] = []
    for c in contents:
        # Strip hedging language, make declarative
        cleaned = c.strip().rstrip(".")
        parts.append(f"{cleaned}. This is the approach that works.")
    return " ".join(parts)


def _confidence_b(contents: list[str]) -> str:
    """Measured / Hedged: qualifying language, softer tone."""
    parts: list[str] = []
    for c in contents:
        cleaned = c.strip().rstrip(".")
        parts.append(f"It seems like {cleaned.lower()}, though results may vary.")
    return " ".join(parts)


def _depth_a(contents: list[str]) -> str:
    """Deep / Technical: more detail, technical framing."""
    parts: list[str] = []
    for c in contents:
        cleaned = c.strip().rstrip(".")
        parts.append(
            f"Looking at the implementation: {cleaned}. "
            "The technical tradeoffs here are worth understanding in detail."
        )
    return " ".join(parts)


def _depth_b(contents: list[str]) -> str:
    """Accessible / Brief: short, plain language."""
    parts: list[str] = []
    for c in contents:
        cleaned = c.strip().rstrip(".")
        # Take first clause only if comma-separated
        brief = cleaned.split(",")[0] if "," in cleaned else cleaned
        parts.append(f"{brief}.")
    return " ".join(parts)


def _tone_a(contents: list[str]) -> str:
    """Opinionated / Sharp: strong stance, editorial voice."""
    parts: list[str] = []
    for c in contents:
        cleaned = c.strip().rstrip(".")
        parts.append(f"Here's the thing: {cleaned}. Most people get this wrong.")
    return " ".join(parts)


def _tone_b(contents: list[str]) -> str:
    """Neutral / Balanced: measured, presents both sides."""
    parts: list[str] = []
    for c in contents:
        cleaned = c.strip().rstrip(".")
        parts.append(f"There are different perspectives on this. One approach: {cleaned}.")
    return " ".join(parts)


_FORMATTERS: dict[str, tuple] = {
    "confidence": (_confidence_a, _confidence_b),
    "depth": (_depth_a, _depth_b),
    "tone": (_tone_a, _tone_b),
}


class VoiceCalibrator:
    """A/B calibration for initial voice model seeding."""

    def generate_pairs(self, atoms: list[Atom]) -> list[dict]:
        """Generate 3 A/B pairs from real atoms.

        Each pair takes 2 atoms and renders them in two voice variants.
        Returns a list of dicts with pair_id, dimension, a_label, b_label,
        a_text, b_text.

        If fewer than 6 atoms are provided, atoms are recycled across pairs.
        """
        if not atoms:
            return []

        # Sort by specificity descending, pick up to 6 most interesting
        ranked = sorted(atoms, key=lambda a: a.specificity, reverse=True)
        selected = ranked[:6]

        # Pad if we have fewer than 6 by cycling
        while len(selected) < 6:
            selected.append(selected[len(selected) % len(ranked)])

        pairs: list[dict] = []
        for i, cfg in enumerate(PAIR_CONFIGS):
            # Each pair gets 2 atoms
            pair_atoms = selected[i * 2 : i * 2 + 2]
            contents = [a.content for a in pair_atoms]

            fmt_a, fmt_b = _FORMATTERS[cfg["dimension"]]

            pairs.append({
                "pair_id": cfg["pair_id"],
                "dimension": cfg["dimension"],
                "a_label": cfg["a_label"],
                "b_label": cfg["b_label"],
                "a_text": fmt_a(contents),
                "b_text": fmt_b(contents),
            })

        return pairs

    def apply_selections(
        self,
        selections: list[dict],
        db_conn: sqlite3.Connection,
    ) -> tuple[EditorialVoice, SurfaceStyle]:
        """Convert A/B selections into initial EditorialVoice + SurfaceStyle.

        selections: list of {pair_id: str, choice: "a" | "b"}

        Saves the resulting models to the database and returns them.
        """
        # Start from defaults
        voice = EditorialVoice()
        style = SurfaceStyle()

        choices = {s["pair_id"]: s["choice"] for s in selections}

        # --- Confidence dimension ---
        if choices.get("confidence") == "a":
            # Direct/confident: amplify opinions and decisions, sharpen more
            voice.amplified_types[AtomType.OPINION.value] = 2
            voice.amplified_types[AtomType.DECISION.value] = 2
            voice.sharpening_rate = 0.8
        elif choices.get("confidence") == "b":
            # Measured: suppress strong opinions, lower sharpening
            voice.suppressed_types[AtomType.OPINION.value] = 1
            voice.sharpening_rate = 0.2

        # --- Depth dimension ---
        if choices.get("depth") == "a":
            # Deep/technical: amplify technique and metric atoms, longer sentences
            voice.amplified_types[AtomType.TECHNIQUE.value] = 2
            voice.amplified_types[AtomType.METRIC.value] = 2
            style.avg_sentence_length = 22.0
        elif choices.get("depth") == "b":
            # Brief/accessible: suppress deep technical, shorter sentences, more contractions
            voice.suppressed_types[AtomType.TECHNIQUE.value] = 1
            style.avg_sentence_length = 10.0
            style.contraction_rate = 0.8

        # --- Tone dimension ---
        if choices.get("tone") == "a":
            # Opinionated/sharp: amplify opinion and frustration, editorial framing
            voice.amplified_types[AtomType.FRUSTRATION.value] = 2
            # OPINION may already be amplified from confidence; boost weight
            voice.amplified_types[AtomType.OPINION.value] = voice.amplified_types.get(
                AtomType.OPINION.value, 0
            ) + 1
            voice.context_addition_rate = 0.7
        elif choices.get("tone") == "b":
            # Neutral/balanced: suppress frustration, balanced
            voice.suppressed_types[AtomType.FRUSTRATION.value] = 1
            voice.context_addition_rate = 0.3

        # Persist
        save_editorial_voice(db_conn, voice)
        save_surface_style(db_conn, style)

        return voice, style
