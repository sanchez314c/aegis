"""Draft model: content pieces ready for review/posting."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field


@dataclass
class Draft:
    id: str
    collection_id: str
    version: int = 1
    content: str = ""
    template_id: str | None = None
    platform: str | None = None
    status: str = "draft"  # draft|approved|posted|killed
    injection_notes: list[dict] | None = None
    created_at: str | None = None
    updated_at: str | None = None


def draft_to_db_row(draft: Draft) -> dict:
    """Serialize a Draft to a dict for SQLite INSERT."""
    return {
        "id": draft.id,
        "collection_id": draft.collection_id,
        "version": draft.version,
        "content": draft.content,
        "template_id": draft.template_id,
        "platform": draft.platform,
        "status": draft.status,
        "injection_notes": json.dumps(draft.injection_notes) if draft.injection_notes else None,
        "created_at": draft.created_at,
        "updated_at": draft.updated_at,
    }


def draft_from_db_row(row: sqlite3.Row) -> Draft:
    """Deserialize a Draft from a sqlite3.Row."""
    notes = json.loads(row["injection_notes"]) if row["injection_notes"] else None
    return Draft(
        id=row["id"],
        collection_id=row["collection_id"],
        version=row["version"] if row["version"] is not None else 1,
        content=row["content"] or "",
        template_id=row["template_id"],
        platform=row["platform"],
        status=row["status"] or "draft",
        injection_notes=notes,
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


def save_draft(conn: sqlite3.Connection, draft: Draft) -> None:
    """Insert or replace a draft."""
    row = draft_to_db_row(draft)
    cols = ", ".join(row.keys())
    placeholders = ", ".join(f":{k}" for k in row.keys())
    conn.execute(f"INSERT OR REPLACE INTO drafts ({cols}) VALUES ({placeholders})", row)
    conn.commit()


def get_draft(conn: sqlite3.Connection, draft_id: str) -> Draft | None:
    """Retrieve a draft by ID."""
    row = conn.execute("SELECT * FROM drafts WHERE id = ?", (draft_id,)).fetchone()
    if row is None:
        return None
    return draft_from_db_row(row)


def list_drafts(
    conn: sqlite3.Connection,
    collection_id: str | None = None,
    status: str | None = None,
    limit: int = 100,
) -> list[Draft]:
    """List drafts with optional filters."""
    clauses = []
    params: list = []
    if collection_id:
        clauses.append("collection_id = ?")
        params.append(collection_id)
    if status:
        clauses.append("status = ?")
        params.append(status)

    where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
    params.append(limit)
    rows = conn.execute(
        f"SELECT * FROM drafts{where} ORDER BY created_at DESC LIMIT ?",
        params,
    ).fetchall()
    return [draft_from_db_row(r) for r in rows]


def update_draft_status(conn: sqlite3.Connection, draft_id: str, status: str) -> bool:
    """Update a draft's status. Returns True if a row was updated."""
    cursor = conn.execute(
        "UPDATE drafts SET status = ?, updated_at = datetime('now') WHERE id = ?",
        (status, draft_id),
    )
    conn.commit()
    return cursor.rowcount > 0


def delete_draft(conn: sqlite3.Connection, draft_id: str) -> bool:
    """Delete a draft by ID. Returns True if a row was deleted."""
    cursor = conn.execute("DELETE FROM drafts WHERE id = ?", (draft_id,))
    conn.commit()
    return cursor.rowcount > 0
