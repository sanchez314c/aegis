"""Tests for the voice module: calibrator, learner, and voice API endpoints."""

from __future__ import annotations

import json
import sqlite3
import time
from unittest.mock import MagicMock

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
from social_cove.models.voice import (
    EditorialVoice,
    SurfaceStyle,
    get_editorial_voice,
    get_surface_style,
    save_editorial_voice,
    save_surface_style,
)
from social_cove.voice.calibrator import VoiceCalibrator
from social_cove.voice.learner import VoiceLearner


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


def _make_test_db() -> sqlite3.Connection:
    """Create an in-memory SQLite database with the full schema."""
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
    app.dependency_overrides[_get_db_conn] = lambda: db_conn

    set_start_time(time.time())

    with TestClient(app) as c:
        yield c


def _make_atom(
    atom_id: str = "atom-001",
    content: str = "Using asyncio.to_thread for blocking DB calls",
    atom_type: AtomType = AtomType.TECHNIQUE,
    specificity: float = 0.72,
    **kwargs,
) -> Atom:
    """Create an Atom without saving to DB."""
    defaults = dict(
        id=atom_id,
        content=content,
        atom_type=atom_type,
        source_ref=SourceRef(file="session-42.md"),
        sensitivity=Sensitivity.PUBLIC,
        specificity=specificity,
        recurrence_count=1,
        created_at="2026-06-18T12:00:00",
    )
    defaults.update(kwargs)
    return Atom(**defaults)


def _seed_atom(conn: sqlite3.Connection, **kwargs) -> Atom:
    """Insert a test atom and return it."""
    atom = _make_atom(**kwargs)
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


# ---------------------------------------------------------------------------
# VoiceCalibrator tests
# ---------------------------------------------------------------------------


class TestVoiceCalibrator:
    def test_generate_pairs_returns_three_pairs(self):
        atoms = [
            _make_atom(f"a{i}", f"Content about topic {i}", specificity=0.5 + i * 0.05)
            for i in range(6)
        ]
        calibrator = VoiceCalibrator()
        pairs = calibrator.generate_pairs(atoms)

        assert len(pairs) == 3
        pair_ids = {p["pair_id"] for p in pairs}
        assert pair_ids == {"confidence", "depth", "tone"}

    def test_generate_pairs_each_has_required_fields(self):
        atoms = [_make_atom(f"a{i}", f"Atom {i}") for i in range(6)]
        calibrator = VoiceCalibrator()
        pairs = calibrator.generate_pairs(atoms)

        for pair in pairs:
            assert "pair_id" in pair
            assert "dimension" in pair
            assert "a_label" in pair
            assert "b_label" in pair
            assert "a_text" in pair
            assert "b_text" in pair
            assert len(pair["a_text"]) > 0
            assert len(pair["b_text"]) > 0

    def test_generate_pairs_empty_atoms_returns_empty(self):
        calibrator = VoiceCalibrator()
        pairs = calibrator.generate_pairs([])
        assert pairs == []

    def test_generate_pairs_few_atoms_recycles(self):
        """With fewer than 6 atoms, atoms are recycled so all pairs are generated."""
        atoms = [_make_atom("a1", "Single atom about Python")]
        calibrator = VoiceCalibrator()
        pairs = calibrator.generate_pairs(atoms)

        assert len(pairs) == 3

    def test_generate_pairs_sorts_by_specificity(self):
        """Highest-specificity atoms should be used first."""
        atoms = [
            _make_atom("low", "Low specificity content", specificity=0.1),
            _make_atom("high", "High specificity advanced topic", specificity=0.95),
            _make_atom("mid", "Mid specificity content", specificity=0.5),
        ]
        calibrator = VoiceCalibrator()
        pairs = calibrator.generate_pairs(atoms)

        # First pair should use highest specificity atoms
        first_pair = pairs[0]
        assert "High specificity" in first_pair["a_text"] or "advanced topic" in first_pair["a_text"]

    def test_generate_pairs_a_b_texts_differ(self):
        """A and B texts for each pair must be different."""
        atoms = [_make_atom(f"a{i}", f"Testing content {i}") for i in range(6)]
        calibrator = VoiceCalibrator()
        pairs = calibrator.generate_pairs(atoms)

        for pair in pairs:
            assert pair["a_text"] != pair["b_text"]

    def test_apply_selections_confidence_a(self, db_conn):
        calibrator = VoiceCalibrator()
        selections = [
            {"pair_id": "confidence", "choice": "a"},
            {"pair_id": "depth", "choice": "b"},
            {"pair_id": "tone", "choice": "b"},
        ]

        voice, style = calibrator.apply_selections(selections, db_conn)

        # Confidence A: amplify opinions/decisions, high sharpening
        assert voice.amplified_types.get("OPINION", 0) > 0
        assert voice.amplified_types.get("DECISION", 0) > 0
        assert voice.sharpening_rate == 0.8

    def test_apply_selections_confidence_b(self, db_conn):
        calibrator = VoiceCalibrator()
        selections = [
            {"pair_id": "confidence", "choice": "b"},
            {"pair_id": "depth", "choice": "a"},
            {"pair_id": "tone", "choice": "a"},
        ]

        voice, style = calibrator.apply_selections(selections, db_conn)

        # Confidence B: suppress opinions, low sharpening
        assert voice.suppressed_types.get("OPINION", 0) > 0
        assert voice.sharpening_rate == 0.2

    def test_apply_selections_depth_a(self, db_conn):
        calibrator = VoiceCalibrator()
        selections = [
            {"pair_id": "confidence", "choice": "a"},
            {"pair_id": "depth", "choice": "a"},
            {"pair_id": "tone", "choice": "b"},
        ]

        voice, style = calibrator.apply_selections(selections, db_conn)

        # Depth A: amplify technique/metric, longer sentences
        assert voice.amplified_types.get("TECHNIQUE", 0) > 0
        assert voice.amplified_types.get("METRIC", 0) > 0
        assert style.avg_sentence_length == 22.0

    def test_apply_selections_saves_to_db(self, db_conn):
        calibrator = VoiceCalibrator()
        selections = [
            {"pair_id": "confidence", "choice": "a"},
            {"pair_id": "depth", "choice": "a"},
            {"pair_id": "tone", "choice": "a"},
        ]

        calibrator.apply_selections(selections, db_conn)

        # Verify saved to DB
        voice = get_editorial_voice(db_conn)
        style = get_surface_style(db_conn)

        assert voice.amplified_types.get("OPINION", 0) > 0
        assert style.avg_sentence_length == 22.0

    def test_apply_selections_tone_a_stacks_opinion(self, db_conn):
        """Tone A + Confidence A should stack OPINION amplification."""
        calibrator = VoiceCalibrator()
        selections = [
            {"pair_id": "confidence", "choice": "a"},
            {"pair_id": "depth", "choice": "b"},
            {"pair_id": "tone", "choice": "a"},
        ]

        voice, _ = calibrator.apply_selections(selections, db_conn)

        # OPINION should be amplified by both confidence (2) and tone (+1) = 3
        assert voice.amplified_types.get("OPINION", 0) == 3


# ---------------------------------------------------------------------------
# VoiceLearner tests
# ---------------------------------------------------------------------------


class TestVoiceLearner:
    def test_learn_from_injection_amplification(self, db_conn):
        """When a rewrite includes more content from an atom type, amplify it."""
        save_editorial_voice(db_conn, EditorialVoice())

        atoms = [
            _make_atom("a1", "asyncio tasks are powerful for concurrency", atom_type=AtomType.TECHNIQUE),
            _make_atom("a2", "I decided to use FastAPI over Flask", atom_type=AtomType.DECISION),
        ]

        original = "Some content about web frameworks."
        # Rewrite heavily uses TECHNIQUE atom words
        rewrite = "asyncio tasks are powerful for concurrency and real-time processing."

        learner = VoiceLearner(db_conn)
        learner.learn_from_injection(original, rewrite, atoms)

        voice = get_editorial_voice(db_conn)
        # TECHNIQUE should be amplified (higher overlap in rewrite)
        assert voice.amplified_types.get("TECHNIQUE", 0) > 0

    def test_learn_from_injection_sharpening(self, db_conn):
        """Removing hedging language increases sharpening_rate."""
        save_editorial_voice(db_conn, EditorialVoice(sharpening_rate=0.5))

        atoms = [_make_atom("a1", "Python performance")]

        original = "It seems like Python is probably fast enough, maybe for most cases."
        rewrite = "Python is fast enough for most cases."

        learner = VoiceLearner(db_conn)
        learner.learn_from_injection(original, rewrite, atoms)

        voice = get_editorial_voice(db_conn)
        assert voice.sharpening_rate > 0.5

    def test_learn_from_injection_softening(self, db_conn):
        """Adding hedging language decreases sharpening_rate."""
        save_editorial_voice(db_conn, EditorialVoice(sharpening_rate=0.5))

        atoms = [_make_atom("a1", "Python performance")]

        original = "Python is fast."
        rewrite = "It seems like Python might be fast, probably in most scenarios."

        learner = VoiceLearner(db_conn)
        learner.learn_from_injection(original, rewrite, atoms)

        voice = get_editorial_voice(db_conn)
        assert voice.sharpening_rate < 0.5

    def test_learn_from_approval_sentence_length(self, db_conn):
        """Approving a draft with short sentences should shift avg down."""
        save_surface_style(db_conn, SurfaceStyle(avg_sentence_length=20.0))

        draft = Draft(
            id="d1",
            collection_id="c1",
            content="Short. Very short. Tiny sentences here. Done.",
        )

        learner = VoiceLearner(db_conn)
        learner.learn_from_approval(draft)

        style = get_surface_style(db_conn)
        # Should move toward the short sentence avg (~1.75 words/sentence)
        assert style.avg_sentence_length < 20.0

    def test_learn_from_approval_contraction_rate(self, db_conn):
        """Approving a draft with contractions should increase contraction_rate."""
        save_surface_style(db_conn, SurfaceStyle(contraction_rate=0.2))

        draft = Draft(
            id="d1",
            collection_id="c1",
            content="I don't think it's a good idea. We can't do that and we won't try.",
        )

        learner = VoiceLearner(db_conn)
        learner.learn_from_approval(draft)

        style = get_surface_style(db_conn)
        assert style.contraction_rate > 0.2

    def test_learn_from_approval_removes_forbidden_phrases(self, db_conn):
        """If a forbidden phrase appears in approved draft, it gets unforbidden."""
        save_surface_style(
            db_conn,
            SurfaceStyle(forbidden_phrases=["game changer", "synergy"]),
        )

        draft = Draft(
            id="d1",
            collection_id="c1",
            content="This is a real game changer for the team.",
        )

        learner = VoiceLearner(db_conn)
        learner.learn_from_approval(draft)

        style = get_surface_style(db_conn)
        # "game changer" should be removed; "synergy" should remain
        assert "game changer" not in style.forbidden_phrases
        assert "synergy" in style.forbidden_phrases

    def test_learn_from_approval_empty_content_noop(self, db_conn):
        """Empty draft content should not crash or change style."""
        save_surface_style(db_conn, SurfaceStyle(avg_sentence_length=15.0))

        draft = Draft(id="d1", collection_id="c1", content="")

        learner = VoiceLearner(db_conn)
        learner.learn_from_approval(draft)

        style = get_surface_style(db_conn)
        assert style.avg_sentence_length == 15.0

    def test_get_current_voice(self, db_conn):
        """get_current_voice loads from DB."""
        expected_voice = EditorialVoice(
            amplified_types={"TECHNIQUE": 3},
            sharpening_rate=0.9,
        )
        expected_style = SurfaceStyle(
            avg_sentence_length=18.0,
            contraction_rate=0.7,
        )
        save_editorial_voice(db_conn, expected_voice)
        save_surface_style(db_conn, expected_style)

        learner = VoiceLearner(db_conn)
        voice, style = learner.get_current_voice()

        assert voice.amplified_types == {"TECHNIQUE": 3}
        assert voice.sharpening_rate == 0.9
        assert style.avg_sentence_length == 18.0
        assert style.contraction_rate == 0.7


# ---------------------------------------------------------------------------
# Voice API endpoint tests
# ---------------------------------------------------------------------------


class TestVoiceAPI:
    def test_voice_pairs_empty_db(self, client):
        """With no atoms, pairs response should have empty list."""
        resp = client.get("/api/voice/pairs")
        assert resp.status_code == 200
        data = resp.json()
        assert data["pairs"] == []

    def test_voice_pairs_with_atoms(self, client, db_conn):
        for i in range(6):
            _seed_atom(
                db_conn,
                atom_id=f"a{i}",
                content=f"Atom content about topic {i} with details",
                specificity=0.5 + i * 0.05,
            )

        resp = client.get("/api/voice/pairs")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["pairs"]) == 3
        for pair in data["pairs"]:
            assert "pair_id" in pair
            assert "a_text" in pair
            assert "b_text" in pair

    def test_voice_calibrate(self, client, db_conn):
        resp = client.post(
            "/api/voice/calibrate",
            json={
                "selections": [
                    {"pair_id": "confidence", "choice": "a"},
                    {"pair_id": "depth", "choice": "b"},
                    {"pair_id": "tone", "choice": "a"},
                ]
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "editorial" in data
        assert "surface" in data
        assert data["editorial"]["sharpening_rate"] == 0.8

    def test_voice_current_defaults(self, client):
        resp = client.get("/api/voice/current")
        assert resp.status_code == 200
        data = resp.json()
        assert data["editorial"]["sharpening_rate"] == 0.5
        assert data["surface"]["avg_sentence_length"] == 15.0

    def test_voice_current_after_calibrate(self, client, db_conn):
        """After calibration, /current reflects the new model."""
        client.post(
            "/api/voice/calibrate",
            json={
                "selections": [
                    {"pair_id": "confidence", "choice": "a"},
                    {"pair_id": "depth", "choice": "a"},
                    {"pair_id": "tone", "choice": "b"},
                ]
            },
        )

        resp = client.get("/api/voice/current")
        assert resp.status_code == 200
        data = resp.json()
        assert data["editorial"]["sharpening_rate"] == 0.8
        assert data["surface"]["avg_sentence_length"] == 22.0


# ---------------------------------------------------------------------------
# Profile API endpoint tests
# ---------------------------------------------------------------------------


class TestProfileAPI:
    def test_profile_expertise_empty(self, client):
        resp = client.get("/api/profile/expertise")
        assert resp.status_code == 200
        assert resp.json() == []

    def test_profile_expertise_with_data(self, client, db_conn):
        _seed_collection(db_conn, "c1", title="Async Patterns")
        _seed_atom(db_conn, atom_id="a1", content="Async atom", created_at="2026-06-18T12:00:00")
        _seed_atom(db_conn, atom_id="a2", content="Another async atom", created_at="2026-06-18T14:00:00")
        add_atom_to_collection(db_conn, "c1", "a1")
        add_atom_to_collection(db_conn, "c1", "a2")

        resp = client.get("/api/profile/expertise")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 1
        assert data[0]["topic"] == "Async Patterns"
        assert data[0]["atom_count"] == 2

    def test_profile_growth(self, client, db_conn):
        _seed_atom(db_conn, atom_id="a1", created_at="2026-06-18T12:00:00")

        resp = client.get("/api/profile/growth")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) >= 1
        assert data[0]["atom_type"] == "TECHNIQUE"
        assert len(data[0]["monthly_counts"]) == 6

    def test_profile_timeline(self, client, db_conn):
        _seed_collection(db_conn, "c1", title="Test Collection")

        resp = client.get("/api/profile/timeline")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) >= 1
        assert data[0]["event_type"] == "collection_formed"
        assert "Test Collection" in data[0]["description"]

    def test_profile_timeline_includes_approved_drafts(self, client, db_conn):
        _seed_collection(db_conn, "c1")
        draft = Draft(
            id="d1",
            collection_id="c1",
            content="Approved draft content here",
            status="approved",
            created_at="2026-06-18T15:00:00",
            updated_at="2026-06-18T16:00:00",
        )
        save_draft(db_conn, draft)

        resp = client.get("/api/profile/timeline")
        data = resp.json()
        event_types = [e["event_type"] for e in data]
        assert "draft_approved" in event_types
