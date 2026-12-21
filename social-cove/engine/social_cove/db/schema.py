"""SQLite schema definition and initialization."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from social_cove.db.connection import get_connection

SCHEMA_VERSION = 1

_SCHEMA_SQL = """
-- Core atoms table
CREATE TABLE IF NOT EXISTS atoms (
    id TEXT PRIMARY KEY,
    content TEXT NOT NULL,
    atom_type TEXT NOT NULL,
    source_ref_json TEXT,
    source_visibility TEXT DEFAULT 'SESSION_LOG',
    content_exportable INTEGER DEFAULT 0,
    sensitivity TEXT DEFAULT 'CAUTION',
    confidence REAL DEFAULT 0.5,
    novelty REAL DEFAULT 0.5,
    specificity REAL DEFAULT 0.5,
    recurrence_count INTEGER DEFAULT 1,
    author TEXT,
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now'))
);

-- Atom provenance tracking
CREATE TABLE IF NOT EXISTS atom_sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    atom_id TEXT NOT NULL REFERENCES atoms(id) ON DELETE CASCADE,
    source_type TEXT NOT NULL,
    source_id TEXT NOT NULL,
    ingested_at TEXT DEFAULT (datetime('now')),
    UNIQUE(atom_id, source_id)
);

-- Thematic clusters
CREATE TABLE IF NOT EXISTS collections (
    id TEXT PRIMARY KEY,
    title TEXT,
    arc_type TEXT DEFAULT 'STANDARD',
    source_boundary TEXT DEFAULT 'exportable',
    ripeness_score REAL DEFAULT 0.0,
    resonance_score REAL DEFAULT 0.0,
    centroid_json TEXT,
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now'))
);

-- Junction: atoms <-> collections
CREATE TABLE IF NOT EXISTS collection_atoms (
    collection_id TEXT NOT NULL REFERENCES collections(id) ON DELETE CASCADE,
    atom_id TEXT NOT NULL REFERENCES atoms(id) ON DELETE CASCADE,
    added_at TEXT DEFAULT (datetime('now')),
    PRIMARY KEY (collection_id, atom_id)
);

-- Draft content pieces
CREATE TABLE IF NOT EXISTS drafts (
    id TEXT PRIMARY KEY,
    collection_id TEXT REFERENCES collections(id) ON DELETE SET NULL,
    version INTEGER DEFAULT 1,
    content TEXT DEFAULT '',
    template_id TEXT,
    platform TEXT,
    status TEXT DEFAULT 'draft',
    injection_notes TEXT,
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now'))
);

-- Voice model: editorial layer
CREATE TABLE IF NOT EXISTS voice_editorial (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    amplified_types_json TEXT DEFAULT '{}',
    suppressed_types_json TEXT DEFAULT '{}',
    sharpening_rate REAL DEFAULT 0.5,
    context_addition_rate REAL DEFAULT 0.5,
    cross_cluster_merges_json TEXT DEFAULT '[]',
    updated_at TEXT DEFAULT (datetime('now'))
);

-- Voice model: surface style
CREATE TABLE IF NOT EXISTS voice_surface (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    avg_sentence_length REAL DEFAULT 15.0,
    contraction_rate REAL DEFAULT 0.5,
    forbidden_phrases_json TEXT DEFAULT '[]',
    updated_at TEXT DEFAULT (datetime('now'))
);

-- Ingestion log for tracking source processing
CREATE TABLE IF NOT EXISTS ingestion_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_type TEXT NOT NULL,
    source_id TEXT NOT NULL,
    status TEXT NOT NULL,
    atoms_extracted INTEGER DEFAULT 0,
    error_message TEXT,
    started_at TEXT DEFAULT (datetime('now')),
    completed_at TEXT
);

-- Key-value config store
CREATE TABLE IF NOT EXISTS config (
    key TEXT PRIMARY KEY,
    value TEXT,
    updated_at TEXT DEFAULT (datetime('now'))
);

-- FTS5 virtual table for full-text search on atoms
CREATE VIRTUAL TABLE IF NOT EXISTS atoms_fts USING fts5(
    content,
    atom_type,
    content=atoms,
    content_rowid=rowid,
    tokenize='porter unicode61'
);

-- Auto-sync triggers: keep FTS in lockstep with atoms table
CREATE TRIGGER IF NOT EXISTS atoms_fts_insert AFTER INSERT ON atoms BEGIN
    INSERT INTO atoms_fts(rowid, content, atom_type)
    VALUES (new.rowid, new.content, new.atom_type);
END;

CREATE TRIGGER IF NOT EXISTS atoms_fts_delete AFTER DELETE ON atoms BEGIN
    INSERT INTO atoms_fts(atoms_fts, rowid, content, atom_type)
    VALUES ('delete', old.rowid, old.content, old.atom_type);
END;

CREATE TRIGGER IF NOT EXISTS atoms_fts_update AFTER UPDATE ON atoms BEGIN
    INSERT INTO atoms_fts(atoms_fts, rowid, content, atom_type)
    VALUES ('delete', old.rowid, old.content, old.atom_type);
    INSERT INTO atoms_fts(rowid, content, atom_type)
    VALUES (new.rowid, new.content, new.atom_type);
END;

-- Indexes
CREATE INDEX IF NOT EXISTS idx_atoms_type ON atoms(atom_type);
CREATE INDEX IF NOT EXISTS idx_atoms_sensitivity ON atoms(sensitivity);
CREATE INDEX IF NOT EXISTS idx_atoms_created ON atoms(created_at);
CREATE INDEX IF NOT EXISTS idx_atom_sources_atom ON atom_sources(atom_id);
CREATE INDEX IF NOT EXISTS idx_collections_arc ON collections(arc_type);
CREATE INDEX IF NOT EXISTS idx_drafts_collection ON drafts(collection_id);
CREATE INDEX IF NOT EXISTS idx_drafts_status ON drafts(status);
CREATE INDEX IF NOT EXISTS idx_ingestion_log_source ON ingestion_log(source_type, source_id);
"""


def init_db(db_path: Path) -> sqlite3.Connection:
    """Initialize the database schema. Creates all tables if they don't exist.

    Returns the open connection for immediate use.
    """
    conn = get_connection(db_path)
    conn.executescript(_SCHEMA_SQL)
    # Store schema version in config
    conn.execute(
        "INSERT OR REPLACE INTO config (key, value, updated_at) VALUES ('schema_version', ?, datetime('now'))",
        (str(SCHEMA_VERSION),),
    )
    conn.commit()
    return conn
