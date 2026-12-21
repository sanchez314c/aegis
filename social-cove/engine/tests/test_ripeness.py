"""Tests for social_cove.pipeline.ripeness."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

import pytest

from social_cove.db.schema import init_db
from social_cove.models.atom import Atom, AtomType, Sensitivity, SourceRef, SourceVisibility, save_atom
from social_cove.models.collection import (
    ArcType,
    Collection,
    add_atom_to_collection,
    save_collection,
)
from social_cove.pipeline.ripeness import RipenessScorer


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture()
def db(tmp_path):
    db_path = tmp_path / "test.db"
    return init_db(db_path)


def _make_atom(
    aid: str,
    atom_type: AtomType = AtomType.TECHNIQUE,
    created_at: str | None = None,
    exportable: bool = True,
) -> Atom:
    return Atom(
        id=aid,
        content=f"atom {aid}",
        atom_type=atom_type,
        source_ref=SourceRef(file="t.py"),
        source_visibility=SourceVisibility.PUBLIC_REPO,
        content_exportable=exportable,
        sensitivity=Sensitivity.PUBLIC,
        created_at=created_at or datetime.now(timezone.utc).isoformat(),
    )


def _make_collection(
    cid: str | None = None,
    arc_type: ArcType = ArcType.STANDARD,
) -> Collection:
    return Collection(
        id=cid or str(uuid.uuid4()),
        title="Test Collection",
        arc_type=arc_type,
        created_at=datetime.now(timezone.utc).isoformat(),
        updated_at=datetime.now(timezone.utc).isoformat(),
    )


def _insert(db, coll: Collection, atoms: list[Atom]) -> None:
    """Persist a collection + atoms + links."""
    save_collection(db, coll)
    for a in atoms:
        save_atom(db, a)
        add_atom_to_collection(db, coll.id, a.id)


# ---------------------------------------------------------------------------
# Tests: individual factor behaviour
# ---------------------------------------------------------------------------

class TestArcCompleteness:
    def test_flash_complete(self, db):
        """FLASH needs 2 atoms for 1.0 arc score."""
        coll = _make_collection(arc_type=ArcType.FLASH)
        now = datetime.now(timezone.utc)
        atoms = [
            _make_atom("f1", created_at=now.isoformat()),
            _make_atom("f2", created_at=(now + timedelta(hours=1)).isoformat()),
        ]
        _insert(db, coll, atoms)
        scorer = RipenessScorer(db)
        score = scorer.score(coll)
        # With 2 atoms the arc factor = 1.0, which means the total must be >= 0.35 * 1.0
        # (other factors also contribute positively)
        assert score > 0.3

    def test_standard_incomplete(self, db):
        """STANDARD with 1 atom should have lower arc score than with 4."""
        coll_low = _make_collection(cid="low", arc_type=ArcType.STANDARD)
        coll_high = _make_collection(cid="high", arc_type=ArcType.STANDARD)
        now = datetime.now(timezone.utc)

        _insert(db, coll_low, [_make_atom("sl1", created_at=now.isoformat())])
        atoms_high = [_make_atom(f"sh{i}", atom_type=AtomType(["TECHNIQUE", "DECISION", "METRIC", "OPINION"][i]),
                                 created_at=(now + timedelta(hours=i)).isoformat()) for i in range(4)]
        _insert(db, coll_high, atoms_high)

        scorer = RipenessScorer(db)
        assert scorer.score(coll_high) > scorer.score(coll_low)


class TestRecency:
    def test_recent_scores_higher(self, db):
        """A collection whose latest atom is 1h ago should score higher than 30d ago."""
        now = datetime.now(timezone.utc)

        coll_recent = _make_collection(cid="recent", arc_type=ArcType.STANDARD)
        _insert(db, coll_recent, [
            _make_atom("r1", created_at=(now - timedelta(hours=1)).isoformat()),
            _make_atom("r2", created_at=now.isoformat()),
        ])

        coll_old = _make_collection(cid="old", arc_type=ArcType.STANDARD)
        _insert(db, coll_old, [
            _make_atom("o1", created_at=(now - timedelta(days=60)).isoformat()),
            _make_atom("o2", created_at=(now - timedelta(days=30)).isoformat()),
        ])

        scorer = RipenessScorer(db)
        assert scorer.score(coll_recent) > scorer.score(coll_old)


class TestDiversity:
    def test_diverse_types_score_higher(self, db):
        now = datetime.now(timezone.utc)

        coll_diverse = _make_collection(cid="div", arc_type=ArcType.FLASH)
        diverse_atoms = [
            _make_atom("d1", atom_type=AtomType.TECHNIQUE, created_at=now.isoformat()),
            _make_atom("d2", atom_type=AtomType.DECISION, created_at=(now + timedelta(hours=1)).isoformat()),
            _make_atom("d3", atom_type=AtomType.METRIC, created_at=(now + timedelta(hours=2)).isoformat()),
            _make_atom("d4", atom_type=AtomType.OPINION, created_at=(now + timedelta(hours=3)).isoformat()),
        ]
        _insert(db, coll_diverse, diverse_atoms)

        coll_uniform = _make_collection(cid="uni", arc_type=ArcType.FLASH)
        uniform_atoms = [
            _make_atom("u1", atom_type=AtomType.TECHNIQUE, created_at=now.isoformat()),
            _make_atom("u2", atom_type=AtomType.TECHNIQUE, created_at=(now + timedelta(hours=1)).isoformat()),
            _make_atom("u3", atom_type=AtomType.TECHNIQUE, created_at=(now + timedelta(hours=2)).isoformat()),
            _make_atom("u4", atom_type=AtomType.TECHNIQUE, created_at=(now + timedelta(hours=3)).isoformat()),
        ]
        _insert(db, coll_uniform, uniform_atoms)

        scorer = RipenessScorer(db)
        assert scorer.score(coll_diverse) > scorer.score(coll_uniform)


# ---------------------------------------------------------------------------
# Tests: score bounds
# ---------------------------------------------------------------------------

class TestScoreBounds:
    def test_score_between_0_and_1(self, db):
        coll = _make_collection(arc_type=ArcType.STANDARD)
        now = datetime.now(timezone.utc)
        atoms = [_make_atom(f"b{i}", created_at=(now + timedelta(hours=i)).isoformat()) for i in range(5)]
        _insert(db, coll, atoms)

        scorer = RipenessScorer(db)
        s = scorer.score(coll)
        assert 0.0 <= s <= 1.0

    def test_empty_collection_zero(self, db):
        coll = _make_collection()
        save_collection(db, coll)
        scorer = RipenessScorer(db)
        assert scorer.score(coll) == 0.0


# ---------------------------------------------------------------------------
# Tests: score_all / update_scores
# ---------------------------------------------------------------------------

class TestScoreAll:
    def test_sorted_descending(self, db):
        now = datetime.now(timezone.utc)

        coll_a = _make_collection(cid="big", arc_type=ArcType.FLASH)
        atoms_a = [
            _make_atom(f"ba{i}", atom_type=AtomType(["TECHNIQUE", "DECISION", "METRIC", "OPINION"][i % 4]),
                       created_at=(now - timedelta(hours=i)).isoformat())
            for i in range(6)
        ]
        _insert(db, coll_a, atoms_a)

        coll_b = _make_collection(cid="small", arc_type=ArcType.SAGA)
        _insert(db, coll_b, [_make_atom("sm1", created_at=(now - timedelta(days=90)).isoformat())])

        scorer = RipenessScorer(db)
        ranked = scorer.score_all()
        assert len(ranked) == 2
        assert ranked[0][1] >= ranked[1][1]

    def test_update_scores_persists(self, db):
        coll = _make_collection(cid="persist")
        now = datetime.now(timezone.utc)
        _insert(db, coll, [
            _make_atom("p1", created_at=now.isoformat()),
            _make_atom("p2", created_at=(now + timedelta(hours=1)).isoformat()),
        ])

        scorer = RipenessScorer(db)
        scorer.update_scores()

        row = db.execute("SELECT ripeness_score FROM collections WHERE id = ?", (coll.id,)).fetchone()
        assert row["ripeness_score"] > 0.0


# ---------------------------------------------------------------------------
# Tests: staleness penalty
# ---------------------------------------------------------------------------

class TestStaleness:
    def test_very_stale_penalised(self, db):
        """A collection untouched for 3x its halflife should have staleness near 0."""
        now = datetime.now(timezone.utc)
        coll = _make_collection(cid="stale", arc_type=ArcType.FLASH)
        # FLASH halflife = 168h (7d). Last atom 30 days ago.
        _insert(db, coll, [
            _make_atom("st1", created_at=(now - timedelta(days=30)).isoformat()),
            _make_atom("st2", created_at=(now - timedelta(days=29)).isoformat()),
        ])
        scorer = RipenessScorer(db)
        s = scorer.score(coll)
        # Recency factor is also near zero, and staleness factor is 0
        # so score should be fairly low
        assert s < 0.6
