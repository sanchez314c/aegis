"""Collector: builds and updates Collection objects from graph communities."""

from __future__ import annotations

import sqlite3
import uuid
from datetime import datetime, timezone

from social_cove.graph.concept_graph import ConceptGraph
from social_cove.models.atom import Atom, get_atom
from social_cove.models.collection import (
    ArcType,
    Collection,
    add_atom_to_collection,
    get_collection_atoms,
    list_collections,
    save_collection,
)


class Collector:
    """Takes graph communities and materialises them into Collection rows."""

    def __init__(self, graph: ConceptGraph, db_conn: sqlite3.Connection, encoder: object = None) -> None:
        self.graph = graph
        self.conn = db_conn
        self.encoder = encoder

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def collect(self) -> list[Collection]:
        """Detect communities, create/update collections, return all affected."""
        import logging
        _log = logging.getLogger("social_cove.collector")

        communities = self.graph.detect_communities()
        results: list[Collection] = []

        multi = {k: v for k, v in communities.items() if len(v) >= 2}
        _log.info("Communities with 2+ atoms: %d (total communities: %d)", len(multi), len(communities))

        for _cid, atom_ids in communities.items():
            if len(atom_ids) < 2:
                continue

            atoms = self._fetch_atoms(atom_ids)
            if len(atoms) < 2:
                _log.warning("Community %s: %d graph IDs but only %d found in DB", _cid, len(atom_ids), len(atoms))
                continue

            centroid = self.graph.get_community_centroid(atom_ids)
            arc = self._classify_arc(atoms)
            boundary = self._determine_boundary(atoms)
            title = self._generate_title(atoms)

            existing = self._find_overlapping_collection(atom_ids)

            if existing is not None:
                existing.centroid = centroid
                existing.arc_type = arc
                existing.source_boundary = boundary
                existing.title = title
                existing.updated_at = datetime.now(timezone.utc).isoformat()
                save_collection(self.conn, existing)
                linked = 0
                for aid in atom_ids:
                    add_atom_to_collection(self.conn, existing.id, aid)
                    linked += 1
                _log.info("Updated collection %s: linked %d atoms", existing.id[:8], linked)
                results.append(existing)
            else:
                coll = Collection(
                    id=str(uuid.uuid4()),
                    title=title,
                    arc_type=arc,
                    source_boundary=boundary,
                    centroid=centroid,
                    created_at=datetime.now(timezone.utc).isoformat(),
                    updated_at=datetime.now(timezone.utc).isoformat(),
                )
                save_collection(self.conn, coll)
                linked = 0
                for aid in atom_ids:
                    add_atom_to_collection(self.conn, coll.id, aid)
                    linked += 1
                jcount = self.conn.execute("SELECT COUNT(*) FROM collection_atoms WHERE collection_id = ?", (coll.id,)).fetchone()[0]
                _log.info("New collection %s: linked %d atoms, junction verify: %d", coll.id[:8], linked, jcount)
                results.append(coll)

        total_j = self.conn.execute("SELECT COUNT(*) FROM collection_atoms").fetchone()[0]
        _log.info("Collector done. %d collections, %d total junction rows", len(results), total_j)
        return results

    # ------------------------------------------------------------------
    # Arc type classification
    # ------------------------------------------------------------------

    @staticmethod
    def _classify_arc(atoms: list[Atom]) -> ArcType:
        """Classify arc type by temporal span of member atoms."""
        timestamps: list[datetime] = []
        for a in atoms:
            if a.created_at:
                try:
                    timestamps.append(datetime.fromisoformat(a.created_at))
                except ValueError:
                    continue

        if len(timestamps) < 2:
            return ArcType.STANDARD

        span_hours = (max(timestamps) - min(timestamps)).total_seconds() / 3600.0

        if span_hours < 48:
            return ArcType.FLASH
        if span_hours <= 14 * 24:
            return ArcType.STANDARD
        return ArcType.SAGA

    # ------------------------------------------------------------------
    # Source boundary
    # ------------------------------------------------------------------

    @staticmethod
    def _determine_boundary(atoms: list[Atom]) -> str:
        """If ALL atoms are exportable, boundary = 'exportable', else 'internal'."""
        if all(a.content_exportable for a in atoms):
            return "exportable"
        return "internal"

    # ------------------------------------------------------------------
    # Title generation
    # ------------------------------------------------------------------

    @staticmethod
    def _generate_title(atoms: list[Atom]) -> str:
        """Build a readable title from the best sentence across top atoms."""
        import re
        ranked = sorted(atoms, key=lambda a: a.specificity, reverse=True)
        best_candidates: list[str] = []
        for a in ranked[:5]:
            text = a.content
            text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)
            text = re.sub(r'\*([^*]+)\*', r'\1', text)
            text = re.sub(r'`[^`]+`', '', text)
            text = re.sub(r'```[\s\S]*?```', '', text)
            text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)
            text = re.sub(r'---[\s\S]*$', '', text)
            text = re.sub(r'[#|>]', '', text)
            text = re.sub(r'\s+', ' ', text).strip()
            if len(text) < 10:
                continue
            sentences = re.split(r'[.!?\n]', text)
            for s in sentences:
                s = s.strip()
                if len(s) < 15:
                    continue
                # Skip list items, numbered items, raw data
                if re.match(r'^\d+[\.\):]', s):
                    continue
                if re.match(r'^[-*]\s', s):
                    continue
                if re.match(r'^(Step|Phase|Stage|Item|Row)\s+\d', s, re.I):
                    continue
                if len(s) > 60:
                    s = s[:57] + '...'
                best_candidates.append(s)
        if best_candidates:
            return best_candidates[0]
        return "Untitled Collection"

    # ------------------------------------------------------------------
    # Overlap detection
    # ------------------------------------------------------------------

    def _find_overlapping_collection(self, atom_ids: list[str]) -> Collection | None:
        """Find an existing collection with >50% atom overlap."""
        candidate_set = set(atom_ids)
        for coll in list_collections(self.conn):
            existing_atoms = set(get_collection_atoms(self.conn, coll.id))
            if not existing_atoms:
                continue
            overlap = candidate_set & existing_atoms
            # >50% of the SMALLER set overlaps
            overlap_ratio = len(overlap) / min(len(candidate_set), len(existing_atoms))
            if overlap_ratio > 0.5:
                return coll
        return None

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _fetch_atoms(self, atom_ids: list[str]) -> list[Atom]:
        """Load Atom objects from the DB for the given IDs."""
        atoms: list[Atom] = []
        for aid in atom_ids:
            atom = get_atom(self.conn, aid)
            if atom is not None:
                atoms.append(atom)
        return atoms
