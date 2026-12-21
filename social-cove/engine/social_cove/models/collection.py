"""Collection model: thematic clusters of atoms."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field
from enum import Enum


class ArcType(str, Enum):
    FLASH = "FLASH"         # <48h
    STANDARD = "STANDARD"   # 2-14d
    SAGA = "SAGA"           # 14d+


@dataclass
class Collection:
    id: str
    title: str | None = None
    arc_type: ArcType = ArcType.STANDARD
    source_boundary: str = "exportable"
    ripeness_score: float = 0.0
    resonance_score: float = 0.0
    centroid: list[float] | None = None
    created_at: str | None = None
    updated_at: str | None = None


def collection_to_db_row(coll: Collection) -> dict:
    """Serialize a Collection to a dict for SQLite INSERT."""
    return {
        "id": coll.id,
        "title": coll.title,
        "arc_type": coll.arc_type.value,
        "source_boundary": coll.source_boundary,
        "ripeness_score": coll.ripeness_score,
        "resonance_score": coll.resonance_score,
        "centroid_json": json.dumps(coll.centroid) if coll.centroid else None,
        "created_at": coll.created_at,
        "updated_at": coll.updated_at,
    }


def collection_from_db_row(row: sqlite3.Row) -> Collection:
    """Deserialize a Collection from a sqlite3.Row."""
    centroid = json.loads(row["centroid_json"]) if row["centroid_json"] else None
    return Collection(
        id=row["id"],
        title=row["title"],
        arc_type=ArcType(row["arc_type"]) if row["arc_type"] else ArcType.STANDARD,
        source_boundary=row["source_boundary"] or "exportable",
        ripeness_score=row["ripeness_score"] if row["ripeness_score"] is not None else 0.0,
        resonance_score=row["resonance_score"] if row["resonance_score"] is not None else 0.0,
        centroid=centroid,
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


def save_collection(conn: sqlite3.Connection, coll: Collection) -> None:
    """Insert or replace a collection."""
    row = collection_to_db_row(coll)
    cols = ", ".join(row.keys())
    placeholders = ", ".join(f":{k}" for k in row.keys())
    conn.execute(f"INSERT OR REPLACE INTO collections ({cols}) VALUES ({placeholders})", row)
    conn.commit()


def get_collection(conn: sqlite3.Connection, coll_id: str) -> Collection | None:
    """Retrieve a collection by ID."""
    row = conn.execute("SELECT * FROM collections WHERE id = ?", (coll_id,)).fetchone()
    if row is None:
        return None
    return collection_from_db_row(row)


def list_collections(conn: sqlite3.Connection, arc_type: ArcType | None = None, limit: int = 100) -> list[Collection]:
    """List collections, optionally filtered by arc type."""
    if arc_type:
        rows = conn.execute(
            "SELECT * FROM collections WHERE arc_type = ? ORDER BY created_at DESC LIMIT ?",
            (arc_type.value, limit),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM collections ORDER BY created_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [collection_from_db_row(r) for r in rows]


def delete_collection(conn: sqlite3.Connection, coll_id: str) -> bool:
    """Delete a collection by ID. Returns True if a row was deleted."""
    cursor = conn.execute("DELETE FROM collections WHERE id = ?", (coll_id,))
    conn.commit()
    return cursor.rowcount > 0


def add_atom_to_collection(conn: sqlite3.Connection, collection_id: str, atom_id: str) -> None:
    """Link an atom to a collection."""
    conn.execute(
        "INSERT OR IGNORE INTO collection_atoms (collection_id, atom_id) VALUES (?, ?)",
        (collection_id, atom_id),
    )
    conn.commit()


def get_collection_atoms(conn: sqlite3.Connection, collection_id: str) -> list[str]:
    """Get all atom IDs belonging to a collection."""
    rows = conn.execute(
        "SELECT atom_id FROM collection_atoms WHERE collection_id = ? ORDER BY added_at",
        (collection_id,),
    ).fetchall()
    return [r["atom_id"] for r in rows]
