"""Tests for social_cove.graph.concept_graph."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import numpy as np
import pytest

from social_cove.graph.concept_graph import ConceptGraph


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _rand_emb(seed: int = 0, dim: int = 384) -> list[float]:
    """Deterministic pseudo-random 384-dim embedding."""
    rng = np.random.default_rng(seed)
    vec = rng.standard_normal(dim)
    vec /= np.linalg.norm(vec)  # unit-norm for cleaner cosine tests
    return vec.tolist()


def _similar_emb(base: list[float], noise: float = 0.05, seed: int = 99) -> list[float]:
    """Return an embedding close to *base* (high cosine similarity)."""
    rng = np.random.default_rng(seed)
    arr = np.asarray(base) + rng.standard_normal(len(base)) * noise
    arr /= np.linalg.norm(arr)
    return arr.tolist()


# ---------------------------------------------------------------------------
# Test: add_atom
# ---------------------------------------------------------------------------

class TestAddAtom:
    def test_node_added(self):
        cg = ConceptGraph()
        cg.add_atom("a1", _rand_emb(1), {"atom_type": "TECHNIQUE", "created_at": "2026-06-01T00:00:00"})
        assert cg.node_count == 1

    def test_dirty_tracking(self):
        cg = ConceptGraph()
        cg.add_atom("a1", _rand_emb(1), {"atom_type": "TECHNIQUE"})
        assert "a1" in cg._dirty_nodes

    def test_update_node_keeps_dirty(self):
        cg = ConceptGraph()
        cg.add_atom("a1", _rand_emb(1), {"atom_type": "TECHNIQUE"})
        cg.build_edges(threshold=0.99)
        assert "a1" not in cg._dirty_nodes
        cg.add_atom("a1", _rand_emb(2), {"atom_type": "DECISION"})
        assert "a1" in cg._dirty_nodes

    def test_node_attributes(self):
        cg = ConceptGraph()
        meta = {"atom_type": "OPINION", "created_at": "2026-06-15T12:00:00"}
        cg.add_atom("a1", _rand_emb(1), meta)
        attrs = cg._graph.nodes["a1"]
        assert attrs["atom_type"] == "OPINION"
        assert attrs["created_at"] == "2026-06-15T12:00:00"
        assert json.loads(attrs["embedding"])  # parseable


# ---------------------------------------------------------------------------
# Test: build_edges
# ---------------------------------------------------------------------------

class TestBuildEdges:
    def test_similar_nodes_get_edge(self):
        cg = ConceptGraph()
        base = _rand_emb(10)
        near = _similar_emb(base, noise=0.02, seed=11)
        cg.add_atom("a1", base, {"atom_type": "TECHNIQUE"})
        cg.add_atom("a2", near, {"atom_type": "TECHNIQUE"})
        added = cg.build_edges(threshold=0.90)
        assert added >= 1
        assert cg._graph.has_edge("a1", "a2")
        w = cg._graph.edges["a1", "a2"]["weight"]
        assert w >= 0.90

    def test_dissimilar_no_edge(self):
        cg = ConceptGraph()
        cg.add_atom("a1", _rand_emb(1), {"atom_type": "TECHNIQUE"})
        cg.add_atom("a2", _rand_emb(2), {"atom_type": "DECISION"})
        cg.build_edges(threshold=0.99)
        assert cg.edge_count == 0

    def test_dirty_cleared_after_build(self):
        cg = ConceptGraph()
        cg.add_atom("a1", _rand_emb(1), {"atom_type": "TECHNIQUE"})
        cg.add_atom("a2", _rand_emb(2), {"atom_type": "TECHNIQUE"})
        cg.build_edges(threshold=0.5)
        assert len(cg._dirty_nodes) == 0

    def test_incremental_build(self):
        """Adding a third node only recomputes edges for the new node."""
        cg = ConceptGraph()
        base = _rand_emb(10)
        cg.add_atom("a1", base, {"atom_type": "TECHNIQUE"})
        cg.add_atom("a2", _similar_emb(base, noise=0.02, seed=11), {"atom_type": "TECHNIQUE"})
        cg.build_edges(threshold=0.90)
        edges_after_first = cg.edge_count

        # Third node similar to base
        cg.add_atom("a3", _similar_emb(base, noise=0.02, seed=12), {"atom_type": "TECHNIQUE"})
        assert cg._dirty_nodes == {"a3"}
        cg.build_edges(threshold=0.90)
        assert cg.edge_count >= edges_after_first

    def test_no_dirty_no_work(self):
        cg = ConceptGraph()
        cg.add_atom("a1", _rand_emb(1), {"atom_type": "TECHNIQUE"})
        cg.build_edges(threshold=0.5)
        added = cg.build_edges(threshold=0.5)
        assert added == 0

    def test_single_node_returns_zero(self):
        cg = ConceptGraph()
        cg.add_atom("a1", _rand_emb(1), {"atom_type": "TECHNIQUE"})
        added = cg.build_edges(threshold=0.5)
        assert added == 0


# ---------------------------------------------------------------------------
# Test: detect_communities
# ---------------------------------------------------------------------------

class TestDetectCommunities:
    def test_two_clusters(self):
        """Two tight clusters should yield >= 2 communities."""
        cg = ConceptGraph()
        # Cluster A: nearly identical embeddings
        base_a = _rand_emb(100)
        for i in range(4):
            cg.add_atom(f"ca{i}", _similar_emb(base_a, noise=0.01, seed=200 + i), {"atom_type": "TECHNIQUE"})

        # Cluster B: different direction
        base_b = _rand_emb(999)
        for i in range(4):
            cg.add_atom(f"cb{i}", _similar_emb(base_b, noise=0.01, seed=300 + i), {"atom_type": "DECISION"})

        cg.build_edges(threshold=0.90)
        comms = cg.detect_communities()
        assert len(comms) >= 2

    def test_empty_graph(self):
        cg = ConceptGraph()
        assert cg.detect_communities() == {}

    def test_no_edges(self):
        cg = ConceptGraph()
        cg.add_atom("a1", _rand_emb(1), {"atom_type": "TECHNIQUE"})
        cg.add_atom("a2", _rand_emb(2), {"atom_type": "DECISION"})
        cg.build_edges(threshold=0.9999)
        assert cg.detect_communities() == {}


# ---------------------------------------------------------------------------
# Test: get_community_centroid
# ---------------------------------------------------------------------------

class TestGetCentroid:
    def test_centroid_is_mean(self):
        cg = ConceptGraph()
        e1 = [1.0] * 384
        e2 = [3.0] * 384
        cg.add_atom("a1", e1, {"atom_type": "TECHNIQUE"})
        cg.add_atom("a2", e2, {"atom_type": "TECHNIQUE"})
        centroid = cg.get_community_centroid(["a1", "a2"])
        assert len(centroid) == 384
        assert abs(centroid[0] - 2.0) < 1e-9

    def test_missing_atoms_fallback(self):
        cg = ConceptGraph()
        centroid = cg.get_community_centroid(["nonexistent"])
        assert centroid == [0.0] * 384


# ---------------------------------------------------------------------------
# Test: checkpoint / load
# ---------------------------------------------------------------------------

class TestPersistence:
    def test_roundtrip(self, tmp_path: Path):
        cg = ConceptGraph()
        base = _rand_emb(10)
        cg.add_atom("a1", base, {"atom_type": "TECHNIQUE", "created_at": "2026-06-01"})
        cg.add_atom("a2", _similar_emb(base, noise=0.02, seed=11), {"atom_type": "DECISION", "created_at": "2026-06-02"})
        cg.build_edges(threshold=0.5)

        gml_path = tmp_path / "graph.graphml"
        cg.checkpoint(gml_path)
        assert gml_path.exists()

        loaded = ConceptGraph.load(gml_path)
        assert loaded.node_count == cg.node_count
        assert loaded.edge_count == cg.edge_count
        assert len(loaded._dirty_nodes) == 0

    def test_load_preserves_embeddings(self, tmp_path: Path):
        cg = ConceptGraph()
        emb = [float(i) for i in range(384)]
        cg.add_atom("a1", emb, {"atom_type": "METRIC"})
        gml_path = tmp_path / "g.graphml"
        cg.checkpoint(gml_path)

        loaded = ConceptGraph.load(gml_path)
        recovered = loaded._get_embedding("a1")
        assert recovered is not None
        assert len(recovered) == 384
        assert abs(recovered[0] - 0.0) < 1e-9
        assert abs(recovered[383] - 383.0) < 1e-9
