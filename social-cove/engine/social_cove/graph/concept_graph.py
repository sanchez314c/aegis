"""ConceptGraph: NetworkX-backed semantic concept graph with WAL-safe checkpoint."""

from __future__ import annotations

import json
from pathlib import Path

import networkx as nx
import numpy as np


class ConceptGraph:
    """Maintains a graph of atoms connected by cosine-similarity edges.

    Nodes carry embedding vectors and metadata.  Edges are weighted by
    cosine similarity above a configurable threshold.  Supports Louvain
    community detection, GraphML checkpoint/load, and dirty-node tracking
    so ``build_edges`` only recomputes for newly added nodes.
    """

    def __init__(self) -> None:
        self._graph: nx.Graph = nx.Graph()
        self._dirty_nodes: set[str] = set()

    # ------------------------------------------------------------------
    # Node management
    # ------------------------------------------------------------------

    def add_atom(self, atom_id: str, embedding: list[float], metadata: dict) -> None:
        """Add (or update) a node with its 384-dim embedding and metadata."""
        self._graph.add_node(
            atom_id,
            atom_id=atom_id,
            embedding=json.dumps(embedding),
            atom_type=metadata.get("atom_type", ""),
            created_at=metadata.get("created_at", ""),
        )
        self._dirty_nodes.add(atom_id)

    @property
    def node_count(self) -> int:
        return self._graph.number_of_nodes()

    @property
    def edge_count(self) -> int:
        return self._graph.number_of_edges()

    # ------------------------------------------------------------------
    # Edge construction
    # ------------------------------------------------------------------

    def build_edges(self, encoder: object = None, threshold: float = 0.75) -> int:
        """Compute cosine-similarity edges for dirty (new) nodes.

        For every dirty node, computes similarity against *all* other nodes.
        Edges above ``threshold`` are added with ``weight = similarity``.
        The ``encoder`` argument is accepted for interface compatibility but
        is unused because embeddings are stored on nodes at add time.

        Returns the number of new edges created.
        """
        if not self._dirty_nodes:
            return 0

        all_ids = list(self._graph.nodes)
        if len(all_ids) < 2:
            self._dirty_nodes.clear()
            return 0

        # Build dense embedding matrix once
        emb_map: dict[str, np.ndarray] = {}
        for nid in all_ids:
            raw = self._graph.nodes[nid].get("embedding")
            if raw:
                emb_map[nid] = np.asarray(json.loads(raw), dtype=np.float64)

        if len(emb_map) < 2:
            self._dirty_nodes.clear()
            return 0

        ordered_ids = list(emb_map.keys())
        matrix = np.stack([emb_map[nid] for nid in ordered_ids])  # (N, 384)

        # Row-wise L2 norms for cosine similarity
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        norms = np.where(norms == 0, 1.0, norms)  # avoid div-by-zero
        normed = matrix / norms  # (N, 384)

        dirty_indices = [i for i, nid in enumerate(ordered_ids) if nid in self._dirty_nodes]

        edges_added = 0
        for di in dirty_indices:
            # Vectorised cosine similarity of dirty node vs all others
            sims = normed[di] @ normed.T  # (N,)
            for j, sim in enumerate(sims):
                if j == di:
                    continue
                if sim >= threshold:
                    nid_a = ordered_ids[di]
                    nid_b = ordered_ids[j]
                    if not self._graph.has_edge(nid_a, nid_b):
                        self._graph.add_edge(nid_a, nid_b, weight=float(sim))
                        edges_added += 1

        self._dirty_nodes.clear()
        return edges_added

    # ------------------------------------------------------------------
    # Community detection
    # ------------------------------------------------------------------

    def detect_communities(self) -> dict[int, list[str]]:
        """Louvain community detection over the current graph.

        Returns ``{community_id: [atom_ids]}`` mapping.  Isolated nodes
        (no edges) are excluded from community assignment.
        """
        if self._graph.number_of_edges() == 0:
            return {}

        communities = nx.community.louvain_communities(self._graph, weight="weight", seed=42)
        return {i: sorted(c) for i, c in enumerate(communities)}

    # ------------------------------------------------------------------
    # Centroids
    # ------------------------------------------------------------------

    def get_community_centroid(self, atom_ids: list[str]) -> list[float]:
        """Return the mean embedding vector for a set of atom IDs."""
        vecs: list[np.ndarray] = []
        for aid in atom_ids:
            raw = self._graph.nodes.get(aid, {}).get("embedding")
            if raw:
                vecs.append(np.asarray(json.loads(raw), dtype=np.float64))
        if not vecs:
            return [0.0] * 384
        return np.mean(vecs, axis=0).tolist()

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def checkpoint(self, path: Path) -> None:
        """Save the graph to GraphML format."""
        path.parent.mkdir(parents=True, exist_ok=True)
        nx.write_graphml(self._graph, str(path))

    @classmethod
    def load(cls, path: Path) -> ConceptGraph:
        """Load a ConceptGraph from a GraphML file."""
        cg = cls()
        cg._graph = nx.read_graphml(str(path))
        # All loaded nodes are clean (edges already built)
        cg._dirty_nodes.clear()
        return cg

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _get_embedding(self, atom_id: str) -> list[float] | None:
        """Retrieve the parsed embedding for a node, or None."""
        raw = self._graph.nodes.get(atom_id, {}).get("embedding")
        if raw:
            return json.loads(raw)
        return None
