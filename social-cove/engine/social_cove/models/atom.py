"""Atom model: the fundamental unit of extracted knowledge."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field
from enum import Enum


class AtomType(str, Enum):
    TECHNIQUE = "TECHNIQUE"
    DECISION = "DECISION"
    METRIC = "METRIC"
    OPINION = "OPINION"
    FRUSTRATION = "FRUSTRATION"
    BREAKTHROUGH = "BREAKTHROUGH"
    COMBINATION = "COMBINATION"


class Sensitivity(str, Enum):
    PUBLIC = "PUBLIC"
    CAUTION = "CAUTION"
    BLOCKED = "BLOCKED"


class SourceVisibility(str, Enum):
    PUBLIC_REPO = "PUBLIC_REPO"
    PRIVATE_REPO = "PRIVATE_REPO"
    SESSION_LOG = "SESSION_LOG"
    PERSONAL_NOTES = "PERSONAL_NOTES"


@dataclass
class SourceRef:
    file: str
    line_start: int | None = None
    line_end: int | None = None
    timestamp: str | None = None
    repo: str | None = None


@dataclass
class Atom:
    id: str
    content: str
    atom_type: AtomType
    embedding: list[float] | None = None
    source_ref: SourceRef = field(default_factory=lambda: SourceRef(file="unknown"))
    source_visibility: SourceVisibility = SourceVisibility.SESSION_LOG
    content_exportable: bool = False
    sensitivity: Sensitivity = Sensitivity.CAUTION
    confidence: float = 0.5
    novelty: float = 0.5
    specificity: float = 0.5
    recurrence_count: int = 1
    author: str | None = None
    created_at: str | None = None
    updated_at: str | None = None


def _source_ref_to_json(ref: SourceRef) -> str:
    """Serialize a SourceRef to a JSON string."""
    return json.dumps({
        "file": ref.file,
        "line_start": ref.line_start,
        "line_end": ref.line_end,
        "timestamp": ref.timestamp,
        "repo": ref.repo,
    })


def _source_ref_from_json(raw: str | None) -> SourceRef:
    """Deserialize a SourceRef from a JSON string."""
    if not raw:
        return SourceRef(file="unknown")
    data = json.loads(raw)
    return SourceRef(
        file=data.get("file", "unknown"),
        line_start=data.get("line_start"),
        line_end=data.get("line_end"),
        timestamp=data.get("timestamp"),
        repo=data.get("repo"),
    )


def atom_to_db_row(atom: Atom) -> dict:
    """Serialize an Atom to a dict suitable for SQLite INSERT."""
    return {
        "id": atom.id,
        "content": atom.content,
        "atom_type": atom.atom_type.value,
        "source_ref_json": _source_ref_to_json(atom.source_ref),
        "source_visibility": atom.source_visibility.value,
        "content_exportable": 1 if atom.content_exportable else 0,
        "sensitivity": atom.sensitivity.value,
        "confidence": atom.confidence,
        "novelty": atom.novelty,
        "specificity": atom.specificity,
        "recurrence_count": atom.recurrence_count,
        "author": atom.author,
        "created_at": atom.created_at,
        "updated_at": atom.updated_at,
    }


def atom_from_db_row(row: sqlite3.Row) -> Atom:
    """Deserialize an Atom from a sqlite3.Row."""
    return Atom(
        id=row["id"],
        content=row["content"],
        atom_type=AtomType(row["atom_type"]),
        source_ref=_source_ref_from_json(row["source_ref_json"]),
        source_visibility=SourceVisibility(row["source_visibility"]) if row["source_visibility"] else SourceVisibility.SESSION_LOG,
        content_exportable=bool(row["content_exportable"]),
        sensitivity=Sensitivity(row["sensitivity"]) if row["sensitivity"] else Sensitivity.CAUTION,
        confidence=row["confidence"] if row["confidence"] is not None else 0.5,
        novelty=row["novelty"] if row["novelty"] is not None else 0.5,
        specificity=row["specificity"] if row["specificity"] is not None else 0.5,
        recurrence_count=row["recurrence_count"] if row["recurrence_count"] is not None else 1,
        author=row["author"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


def save_atom(conn: sqlite3.Connection, atom: Atom) -> None:
    """Insert or replace an atom in the database."""
    row = atom_to_db_row(atom)
    cols = ", ".join(row.keys())
    placeholders = ", ".join(f":{k}" for k in row.keys())
    conn.execute(f"INSERT OR REPLACE INTO atoms ({cols}) VALUES ({placeholders})", row)
    conn.commit()


def get_atom(conn: sqlite3.Connection, atom_id: str) -> Atom | None:
    """Retrieve a single atom by ID. Returns None if not found."""
    row = conn.execute("SELECT * FROM atoms WHERE id = ?", (atom_id,)).fetchone()
    if row is None:
        return None
    return atom_from_db_row(row)


def list_atoms(conn: sqlite3.Connection, atom_type: AtomType | None = None, limit: int = 100) -> list[Atom]:
    """List atoms, optionally filtered by type."""
    if atom_type:
        rows = conn.execute(
            "SELECT * FROM atoms WHERE atom_type = ? ORDER BY created_at DESC LIMIT ?",
            (atom_type.value, limit),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM atoms ORDER BY created_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [atom_from_db_row(r) for r in rows]


def delete_atom(conn: sqlite3.Connection, atom_id: str) -> bool:
    """Delete an atom by ID. Returns True if a row was deleted."""
    cursor = conn.execute("DELETE FROM atoms WHERE id = ?", (atom_id,))
    conn.commit()
    return cursor.rowcount > 0


def search_atoms_fts(conn: sqlite3.Connection, query: str, limit: int = 20) -> list[Atom]:
    """Full-text search over atoms content and type."""
    rows = conn.execute(
        "SELECT atoms.* FROM atoms JOIN atoms_fts ON atoms.rowid = atoms_fts.rowid "
        "WHERE atoms_fts MATCH ? LIMIT ?",
        (query, limit),
    ).fetchall()
    return [atom_from_db_row(r) for r in rows]
