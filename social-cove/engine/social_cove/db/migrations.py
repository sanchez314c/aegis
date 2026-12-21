"""Additive migration runner for schema evolution."""

from __future__ import annotations

import sqlite3

from social_cove.db.schema import SCHEMA_VERSION

# Migration registry: version -> SQL statements
# Each entry runs when current_version < target_version
_MIGRATIONS: dict[int, list[str]] = {
    # Version 1 is the initial schema created by init_db.
    # Future migrations append here, e.g.:
    # 2: [
    #     "ALTER TABLE atoms ADD COLUMN cluster_id TEXT;",
    #     "CREATE INDEX IF NOT EXISTS idx_atoms_cluster ON atoms(cluster_id);",
    # ],
}


def get_current_version(conn: sqlite3.Connection) -> int:
    """Read the current schema version from the config table."""
    try:
        row = conn.execute("SELECT value FROM config WHERE key = 'schema_version'").fetchone()
        return int(row[0]) if row else 0
    except sqlite3.OperationalError:
        return 0


def run_migrations(conn: sqlite3.Connection, current_version: int | None = None) -> None:
    """Run all pending migrations from current_version up to SCHEMA_VERSION.

    If current_version is None, it's read from the config table.
    """
    if current_version is None:
        current_version = get_current_version(conn)

    for version in sorted(_MIGRATIONS.keys()):
        if version > current_version:
            for sql in _MIGRATIONS[version]:
                conn.execute(sql)
            conn.execute(
                "INSERT OR REPLACE INTO config (key, value, updated_at) VALUES ('schema_version', ?, datetime('now'))",
                (str(version),),
            )
            conn.commit()
