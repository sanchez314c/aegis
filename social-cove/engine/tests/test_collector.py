"""Tests for social_cove.pipeline.collector."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

import numpy as np
import pytest

from social_cove.db.schema import init_db
from social_cove.graph.concept_graph import ConceptGraph
from social_cove.models.atom import Atom, AtomType, Sensitivity, SourceRef, SourceVisibility, save_atom
from social_cove.models.collection import (
    ArcType,
    add_atom_to_collection,
    get_collection_atoms,
    list_collections,
    save_collection,
    Collection,
)
from social_cove.pipeline.collector import Collector


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture()
def db(tmp_path):
    """Fresh in-memory DB with schema applied."""
    db_path = tmp_path / "test.db"
    return init_db(db_path)


def _emb(seed: int = 0, dim: int = 384) -> list[float]:
    rng = np.random.default_rng(seed)
    v = rng.standard_normal(dim)
    v /= np.linalg.norm(v)
    return v.tolist()


def _similar_emb(base: list[float], noise: float = 0.02, seed: int = 50) -> list[float]:
    rng = np.random.default_rng(seed)
    arr = np.asarray(base) + rng.standard_normal(len(base)) * noise
    arr /= np.linalg.norm(arr)
    return arr.tolist()


def _make_atom(
    aid: str,
    content: str = "test content",
    atom_type: AtomType = AtomType.TECHNIQUE,
    created_at: str | None = None,
    exportable: bool = True,
    specificity: float = 0.5,
) -> Atom:
    return Atom(
        id=aid,
        content=content,
        atom_type=atom_type,
        source_ref=SourceRef(file="test.py"),
        source_visibility=SourceVisibility.PUBLIC_REPO,
        content_exportable=exportable,
        sensitivity=Sensitivity.PUBLIC,
        confidence=0.8,
        novelty=0.6,
        specificity=specificity,
        created_at=created_at or datetime.now(timezone.utc).isoformat(),
    )


def _build_cluster(db, graph, base_emb, atom_ids, atoms):
    """Insert atoms into DB, add to graph with similar embeddings, build edges."""
    for i, (aid, atom) in enumerate(zip(atom_ids, atoms)):
        save_atom(db, atom)
        emb = _similar_emb(base_emb, noise=0.015, seed=400 + i)
        graph.add_atom(aid, emb, {"atom_type": atom.atom_type.value, "created_at": atom.created_at or ""})
    graph.build_edges(threshold=0.90)


# ---------------------------------------------------------------------------
# Tests: arc type classification
# ---------------------------------------------------------------------------

class TestArcClassification:
    def test_flash(self, db):
        now = datetime.now(timezone.utc)
        atoms = [
            _make_atom("f1", created_at=now.isoformat()),
            _make_atom("f2", created_at=(now + timedelta(hours=12)).isoformat()),
        ]
        assert Collector._classify_arc(atoms) == ArcType.FLASH

    def test_standard(self, db):
        now = datetime.now(timezone.utc)
        atoms = [
            _make_atom("s1", created_at=now.isoformat()),
            _make_atom("s2", created_at=(now + timedelta(days=5)).isoformat()),
        ]
        assert Collector._classify_arc(atoms) == ArcType.STANDARD

    def test_saga(self, db):
        now = datetime.now(timezone.utc)
        atoms = [
            _make_atom("g1", created_at=now.isoformat()),
            _make_atom("g2", created_at=(now + timedelta(days=30)).isoformat()),
        ]
        assert Collector._classify_arc(atoms) == ArcType.SAGA

    def test_boundary_48h(self, db):
        """Exactly 48h should be STANDARD (not FLASH)."""
        now = datetime.now(timezone.utc)
        atoms = [
            _make_atom("b1", created_at=now.isoformat()),
            _make_atom("b2", created_at=(now + timedelta(hours=48)).isoformat()),
        ]
        assert Collector._classify_arc(atoms) == ArcType.STANDARD

    def test_single_timestamp_defaults_standard(self, db):
        atoms = [_make_atom("x1", created_at=None)]
        assert Collector._classify_arc(atoms) == ArcType.STANDARD


# ---------------------------------------------------------------------------
# Tests: source boundary
# ---------------------------------------------------------------------------

class TestSourceBoundary:
    def test_all_exportable(self, db):
        atoms = [_make_atom("e1", exportable=True), _make_atom("e2", exportable=True)]
        assert Collector._determine_boundary(atoms) == "exportable"

    def test_mixed_is_internal(self, db):
        atoms = [_make_atom("m1", exportable=True), _make_atom("m2", exportable=False)]
        assert Collector._determine_boundary(atoms) == "internal"


# ---------------------------------------------------------------------------
# Tests: title generation
# ---------------------------------------------------------------------------

class TestTitleGeneration:
    def test_basic_title(self, db):
        atoms = [
            _make_atom("t1", content="implemented caching layer optimization", specificity=0.9),
            _make_atom("t2", content="database query refactored", specificity=0.7),
        ]
        title = Collector._generate_title(atoms)
        assert "+" in title
        assert len(title) > 5

    def test_empty_content(self, db):
        atoms = [_make_atom("t1", content="a b", specificity=0.5)]
        title = Collector._generate_title(atoms)
        assert title == "Untitled Collection"


# ---------------------------------------------------------------------------
# Tests: collect (integration)
# ---------------------------------------------------------------------------

class TestCollect:
    def test_creates_collections(self, db):
        graph = ConceptGraph()
        base = _emb(10)
        now = datetime.now(timezone.utc)

        atoms = [
            _make_atom("c1", content="vector search implementation", created_at=now.isoformat()),
            _make_atom("c2", content="embedding pipeline tuning", created_at=(now + timedelta(hours=6)).isoformat()),
            _make_atom("c3", content="similarity threshold calibration", created_at=(now + timedelta(hours=10)).isoformat()),
        ]
        _build_cluster(db, graph, base, ["c1", "c2", "c3"], atoms)

        collector = Collector(graph, db)
        results = collector.collect()
        assert len(results) >= 1
        coll = results[0]
        assert coll.arc_type == ArcType.FLASH
        assert coll.title
        assert coll.centroid is not None
        assert len(coll.centroid) == 384

    def test_merges_overlapping(self, db):
        """If >50% overlap with existing collection, should update rather than create."""
        graph = ConceptGraph()
        base = _emb(20)
        now = datetime.now(timezone.utc)

        atoms = [
            _make_atom("o1", content="authentication flow design", created_at=now.isoformat()),
            _make_atom("o2", content="OAuth token validation logic", created_at=(now + timedelta(hours=3)).isoformat()),
            _make_atom("o3", content="session management refactored", created_at=(now + timedelta(hours=5)).isoformat()),
        ]
        _build_cluster(db, graph, base, ["o1", "o2", "o3"], atoms)

        collector = Collector(graph, db)
        first_pass = collector.collect()
        assert len(first_pass) >= 1
        first_id = first_pass[0].id

        # Second pass with same atoms plus one new
        new_atom = _make_atom("o4", content="JWT refresh token handling", created_at=(now + timedelta(hours=8)).isoformat())
        save_atom(db, new_atom)
        graph.add_atom("o4", _similar_emb(base, noise=0.015, seed=500), {"atom_type": "TECHNIQUE", "created_at": new_atom.created_at or ""})
        graph.build_edges(threshold=0.90)

        second_pass = collector.collect()
        # Should have merged into the first collection
        merged_ids = {c.id for c in second_pass}
        assert first_id in merged_ids

    def test_skips_single_atom_community(self, db):
        """Communities with < 2 atoms should be skipped."""
        graph = ConceptGraph()
        atom = _make_atom("lone1", content="isolated concept here")
        save_atom(db, atom)
        graph.add_atom("lone1", _emb(77), {"atom_type": "TECHNIQUE"})
        graph.build_edges(threshold=0.5)

        collector = Collector(graph, db)
        results = collector.collect()
        # No community formed from a single node with no edges
        assert len(results) == 0
