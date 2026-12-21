"""API tests for Social Cove using FastAPI TestClient with in-memory SQLite."""

from __future__ import annotations

import json
import sqlite3
import time
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from social_cove.api.routes import _get_db_conn, router, set_start_time
from social_cove.db.schema import _SCHEMA_SQL
from social_cove.models.atom import Atom, AtomType, Sensitivity, SourceRef, save_atom
from social_cove.models.collection import (
    ArcType,
    Collection,
    add_atom_to_collection,
    save_collection,
)
from social_cove.models.draft import Draft, save_draft


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


def _make_test_db() -> sqlite3.Connection:
    """Create an in-memory SQLite database with the full schema.

    ``check_same_thread=False`` is required because the TestClient runs
    FastAPI handlers in a different thread from the test process.
    """
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    conn.executescript(_SCHEMA_SQL)
    conn.execute(
        "INSERT OR REPLACE INTO config (key, value) VALUES ('schema_version', '1')"
    )
    conn.commit()
    return conn


@pytest.fixture()
def db_conn():
    """Yield an in-memory test DB connection."""
    conn = _make_test_db()
    yield conn
    conn.close()


@pytest.fixture()
def client(db_conn):
    """Build a TestClient that injects the test DB connection."""
    from fastapi import FastAPI

    app = FastAPI()
    app.include_router(router)

    # Override the DB dependency to use our in-memory connection
    app.dependency_overrides[_get_db_conn] = lambda: db_conn

    set_start_time(time.time())

    with TestClient(app) as c:
        yield c


def _seed_atom(conn: sqlite3.Connection, atom_id: str = "atom-001", **overrides) -> Atom:
    """Insert a test atom and return it."""
    defaults = dict(
        id=atom_id,
        content="Using asyncio.to_thread for blocking DB calls in FastAPI handlers",
        atom_type=AtomType.TECHNIQUE,
        source_ref=SourceRef(file="session-42.md", line_start=10, line_end=20),
        sensitivity=Sensitivity.PUBLIC,
        specificity=0.72,
        recurrence_count=3,
        created_at="2026-06-18T12:00:00",
    )
    defaults.update(overrides)
    atom = Atom(**defaults)
    save_atom(conn, atom)
    return atom


def _seed_collection(
    conn: sqlite3.Connection, coll_id: str = "coll-001", **overrides
) -> Collection:
    """Insert a test collection and return it."""
    defaults = dict(
        id=coll_id,
        title="Async Python Patterns",
        arc_type=ArcType.STANDARD,
        source_boundary="exportable",
        ripeness_score=0.65,
        created_at="2026-06-18T12:00:00",
    )
    defaults.update(overrides)
    coll = Collection(**defaults)
    save_collection(conn, coll)
    return coll


def _seed_draft(conn: sqlite3.Connection, draft_id: str = "draft-001", **overrides) -> Draft:
    """Insert a test draft and return it."""
    defaults = dict(
        id=draft_id,
        collection_id="coll-001",
        version=1,
        content="Thread pools are underrated for I/O-bound FastAPI apps.",
        status="draft",
        created_at="2026-06-18T12:00:00",
    )
    defaults.update(overrides)
    draft = Draft(**defaults)
    save_draft(conn, draft)
    return draft


# ---------------------------------------------------------------------------
# Status endpoint
# ---------------------------------------------------------------------------


class TestStatusEndpoint:
    def test_status_empty_db(self, client):
        resp = client.get("/api/status")
        assert resp.status_code == 200
        data = resp.json()
        assert data["atoms_count"] == 0
        assert data["collections_count"] == 0
        assert data["drafts_count"] == 0
        assert data["uptime_seconds"] >= 0
        assert data["engine_version"] == "0.1.0"

    def test_status_with_data(self, client, db_conn):
        _seed_atom(db_conn)
        _seed_collection(db_conn)
        _seed_draft(db_conn)

        resp = client.get("/api/status")
        assert resp.status_code == 200
        data = resp.json()
        assert data["atoms_count"] == 1
        assert data["collections_count"] == 1
        assert data["drafts_count"] == 1


# ---------------------------------------------------------------------------
# Atoms endpoints
# ---------------------------------------------------------------------------


class TestAtomsEndpoints:
    def test_list_atoms_empty(self, client):
        resp = client.get("/api/atoms")
        assert resp.status_code == 200
        data = resp.json()
        assert data["items"] == []
        assert data["total"] == 0

    def test_list_atoms_with_data(self, client, db_conn):
        _seed_atom(db_conn, "a1", content="First atom about Python patterns")
        _seed_atom(db_conn, "a2", content="Second atom about Rust performance")

        resp = client.get("/api/atoms")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 2
        assert len(data["items"]) == 2

    def test_list_atoms_filter_by_type(self, client, db_conn):
        _seed_atom(db_conn, "a1", atom_type=AtomType.TECHNIQUE)
        _seed_atom(db_conn, "a2", atom_type=AtomType.DECISION)

        resp = client.get("/api/atoms", params={"type": "TECHNIQUE"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 1
        assert data["items"][0]["atom_type"] == "TECHNIQUE"

    def test_list_atoms_invalid_type(self, client):
        resp = client.get("/api/atoms", params={"type": "INVALID"})
        assert resp.status_code == 400

    def test_get_atom_found(self, client, db_conn):
        _seed_atom(db_conn, "a1")
        resp = client.get("/api/atoms/a1")
        assert resp.status_code == 200
        data = resp.json()
        assert data["id"] == "a1"
        assert data["atom_type"] == "TECHNIQUE"

    def test_get_atom_not_found(self, client):
        resp = client.get("/api/atoms/nonexistent")
        assert resp.status_code == 404

    def test_list_atoms_pagination(self, client, db_conn):
        for i in range(5):
            _seed_atom(db_conn, f"a{i}", content=f"Atom number {i} about testing")

        resp = client.get("/api/atoms", params={"page": 1, "per_page": 2})
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["items"]) == 2
        assert data["total"] == 5
        assert data["page"] == 1
        assert data["per_page"] == 2


# ---------------------------------------------------------------------------
# Collections endpoints
# ---------------------------------------------------------------------------


class TestCollectionsEndpoints:
    def test_list_collections_empty(self, client):
        resp = client.get("/api/collections")
        assert resp.status_code == 200
        data = resp.json()
        assert data["items"] == []
        assert data["total"] == 0

    def test_list_collections_with_data(self, client, db_conn):
        _seed_collection(db_conn, "c1")
        _seed_collection(db_conn, "c2", title="Graph Algorithms")

        resp = client.get("/api/collections")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 2

    def test_list_collections_filter_arc_type(self, client, db_conn):
        _seed_collection(db_conn, "c1", arc_type=ArcType.FLASH)
        _seed_collection(db_conn, "c2", arc_type=ArcType.SAGA)

        resp = client.get("/api/collections", params={"arc_type": "FLASH"})
        data = resp.json()
        assert data["total"] == 1
        assert data["items"][0]["arc_type"] == "FLASH"

    def test_list_collections_min_ripeness(self, client, db_conn):
        _seed_collection(db_conn, "c1", ripeness_score=0.3)
        _seed_collection(db_conn, "c2", ripeness_score=0.8)

        resp = client.get("/api/collections", params={"min_ripeness": 0.5})
        data = resp.json()
        assert data["total"] == 1
        assert data["items"][0]["ripeness_score"] >= 0.5

    def test_get_collection_found(self, client, db_conn):
        _seed_collection(db_conn, "c1")

        resp = client.get("/api/collections/c1")
        assert resp.status_code == 200
        data = resp.json()
        assert data["id"] == "c1"
        assert data["atom_count"] == 0

    def test_get_collection_with_atoms(self, client, db_conn):
        _seed_collection(db_conn, "c1")
        _seed_atom(db_conn, "a1")
        _seed_atom(db_conn, "a2")
        add_atom_to_collection(db_conn, "c1", "a1")
        add_atom_to_collection(db_conn, "c1", "a2")

        resp = client.get("/api/collections/c1")
        data = resp.json()
        assert data["atom_count"] == 2

    def test_get_collection_not_found(self, client):
        resp = client.get("/api/collections/nonexistent")
        assert resp.status_code == 404

    def test_get_collection_atoms(self, client, db_conn):
        _seed_collection(db_conn, "c1")
        _seed_atom(db_conn, "a1")
        _seed_atom(db_conn, "a2")
        add_atom_to_collection(db_conn, "c1", "a1")
        add_atom_to_collection(db_conn, "c1", "a2")

        resp = client.get("/api/collections/c1/atoms")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 2

    def test_get_collection_atoms_not_found(self, client):
        resp = client.get("/api/collections/nonexistent/atoms")
        assert resp.status_code == 404


# ---------------------------------------------------------------------------
# Drafts endpoints
# ---------------------------------------------------------------------------


class TestDraftsEndpoints:
    def test_list_drafts_empty(self, client):
        resp = client.get("/api/drafts")
        assert resp.status_code == 200
        data = resp.json()
        assert data["items"] == []

    def test_list_drafts_with_data(self, client, db_conn):
        _seed_collection(db_conn, "coll-001")
        _seed_draft(db_conn, "d1")
        _seed_draft(db_conn, "d2", id="d2")

        resp = client.get("/api/drafts")
        data = resp.json()
        assert data["total"] == 2

    def test_list_drafts_filter_status(self, client, db_conn):
        _seed_collection(db_conn, "coll-001")
        _seed_draft(db_conn, "d1", status="draft")
        _seed_draft(db_conn, "d2", id="d2", status="approved")

        resp = client.get("/api/drafts", params={"status": "draft"})
        data = resp.json()
        assert data["total"] == 1
        assert data["items"][0]["status"] == "draft"

    def test_get_draft_found(self, client, db_conn):
        _seed_collection(db_conn, "coll-001")
        _seed_draft(db_conn, "d1")

        resp = client.get("/api/drafts/d1")
        assert resp.status_code == 200
        assert resp.json()["id"] == "d1"

    def test_get_draft_not_found(self, client):
        resp = client.get("/api/drafts/nonexistent")
        assert resp.status_code == 404

    def test_approve_draft(self, client, db_conn):
        _seed_collection(db_conn, "coll-001")
        _seed_draft(db_conn, "d1")

        resp = client.post("/api/drafts/d1/approve")
        assert resp.status_code == 200
        assert resp.json()["status"] == "approved"

    def test_approve_nonexistent_draft(self, client):
        resp = client.post("/api/drafts/nonexistent/approve")
        assert resp.status_code == 404

    def test_kill_draft(self, client, db_conn):
        _seed_collection(db_conn, "coll-001")
        _seed_draft(db_conn, "d1")

        resp = client.post("/api/drafts/d1/kill")
        assert resp.status_code == 200
        assert resp.json()["status"] == "killed"

    def test_inject_feedback(self, client, db_conn):
        _seed_collection(db_conn, "coll-001")
        _seed_draft(db_conn, "d1")

        resp = client.post(
            "/api/drafts/d1/inject",
            json={"draft_id": "d1", "notes": "Tone down the technical jargon"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["id"] == "d1"

    def test_inject_feedback_nonexistent(self, client):
        resp = client.post(
            "/api/drafts/nonexistent/inject",
            json={"draft_id": "nonexistent", "notes": "test"},
        )
        assert resp.status_code == 404


# ---------------------------------------------------------------------------
# Treemap endpoint
# ---------------------------------------------------------------------------


class TestTreemapEndpoint:
    def test_treemap_empty(self, client):
        resp = client.get("/api/treemap")
        assert resp.status_code == 200
        data = resp.json()
        assert data["name"] == "Social Cove"
        assert data["children"] == []

    def test_treemap_with_collections(self, client, db_conn):
        _seed_collection(db_conn, "c1", title="Async Patterns")
        _seed_collection(db_conn, "c2", title="Graph Algos")
        _seed_atom(db_conn, "a1")
        _seed_atom(db_conn, "a2")
        _seed_atom(db_conn, "a3")
        add_atom_to_collection(db_conn, "c1", "a1")
        add_atom_to_collection(db_conn, "c1", "a2")
        add_atom_to_collection(db_conn, "c2", "a3")

        resp = client.get("/api/treemap")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["children"]) == 2

        by_id = {c["collectionId"]: c for c in data["children"]}
        assert by_id["c1"]["value"] == 2
        assert by_id["c2"]["value"] == 1
        assert by_id["c1"]["name"] == "Async Patterns"
        assert 0.0 <= by_id["c1"]["recency"] <= 1.0

    def test_treemap_skips_empty_collections(self, client, db_conn):
        _seed_collection(db_conn, "c1", title="Empty")
        resp = client.get("/api/treemap")
        data = resp.json()
        assert data["children"] == []

    def test_treemap_untitled_fallback(self, client, db_conn):
        _seed_collection(db_conn, "c1", title=None)
        _seed_atom(db_conn, "a1")
        add_atom_to_collection(db_conn, "c1", "a1")

        resp = client.get("/api/treemap")
        data = resp.json()
        assert data["children"][0]["name"] == "Untitled"


# ---------------------------------------------------------------------------
# Ingestion endpoint
# ---------------------------------------------------------------------------


class TestIngestionEndpoint:
    def test_trigger_ingest(self, client, db_conn):
        resp = client.post(
            "/api/ingest",
            json={"source_type": "session_export", "source_id": "session-42"},
        )
        assert resp.status_code == 202
        data = resp.json()
        assert data["status"] == "queued"
        assert data["source_type"] == "session_export"
        assert data["source_id"] == "session-42"

        # Verify row was inserted in ingestion_log
        row = db_conn.execute(
            "SELECT * FROM ingestion_log WHERE source_id = 'session-42'"
        ).fetchone()
        assert row is not None
        assert row["status"] == "queued"
