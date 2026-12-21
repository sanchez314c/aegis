"""Voice models: editorial preferences and surface style."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field


@dataclass
class EditorialVoice:
    amplified_types: dict[str, int] = field(default_factory=dict)
    suppressed_types: dict[str, int] = field(default_factory=dict)
    sharpening_rate: float = 0.5
    context_addition_rate: float = 0.5
    cross_cluster_merges: list[tuple[str, str]] = field(default_factory=list)


@dataclass
class SurfaceStyle:
    avg_sentence_length: float = 15.0
    contraction_rate: float = 0.5
    forbidden_phrases: list[str] = field(default_factory=list)


def save_editorial_voice(conn: sqlite3.Connection, voice: EditorialVoice) -> None:
    """Save or update the editorial voice model (single-row table)."""
    conn.execute("DELETE FROM voice_editorial")
    conn.execute(
        "INSERT INTO voice_editorial (amplified_types_json, suppressed_types_json, "
        "sharpening_rate, context_addition_rate, cross_cluster_merges_json) "
        "VALUES (?, ?, ?, ?, ?)",
        (
            json.dumps(voice.amplified_types),
            json.dumps(voice.suppressed_types),
            voice.sharpening_rate,
            voice.context_addition_rate,
            json.dumps(voice.cross_cluster_merges),
        ),
    )
    conn.commit()


def get_editorial_voice(conn: sqlite3.Connection) -> EditorialVoice:
    """Load the editorial voice model. Returns defaults if no row exists."""
    row = conn.execute("SELECT * FROM voice_editorial ORDER BY id DESC LIMIT 1").fetchone()
    if row is None:
        return EditorialVoice()
    merges_raw = json.loads(row["cross_cluster_merges_json"]) if row["cross_cluster_merges_json"] else []
    merges = [tuple(m) for m in merges_raw] if merges_raw else []
    return EditorialVoice(
        amplified_types=json.loads(row["amplified_types_json"]) if row["amplified_types_json"] else {},
        suppressed_types=json.loads(row["suppressed_types_json"]) if row["suppressed_types_json"] else {},
        sharpening_rate=row["sharpening_rate"] if row["sharpening_rate"] is not None else 0.5,
        context_addition_rate=row["context_addition_rate"] if row["context_addition_rate"] is not None else 0.5,
        cross_cluster_merges=merges,
    )


def save_surface_style(conn: sqlite3.Connection, style: SurfaceStyle) -> None:
    """Save or update the surface style model (single-row table)."""
    conn.execute("DELETE FROM voice_surface")
    conn.execute(
        "INSERT INTO voice_surface (avg_sentence_length, contraction_rate, forbidden_phrases_json) "
        "VALUES (?, ?, ?)",
        (
            style.avg_sentence_length,
            style.contraction_rate,
            json.dumps(style.forbidden_phrases),
        ),
    )
    conn.commit()


def get_surface_style(conn: sqlite3.Connection) -> SurfaceStyle:
    """Load the surface style model. Returns defaults if no row exists."""
    row = conn.execute("SELECT * FROM voice_surface ORDER BY id DESC LIMIT 1").fetchone()
    if row is None:
        return SurfaceStyle()
    return SurfaceStyle(
        avg_sentence_length=row["avg_sentence_length"] if row["avg_sentence_length"] is not None else 15.0,
        contraction_rate=row["contraction_rate"] if row["contraction_rate"] is not None else 0.5,
        forbidden_phrases=json.loads(row["forbidden_phrases_json"]) if row["forbidden_phrases_json"] else [],
    )
