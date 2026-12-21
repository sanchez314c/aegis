"""RipenessScorer: composite readiness scoring for collections."""

from __future__ import annotations

import math
import sqlite3
from datetime import datetime, timezone

from social_cove.models.atom import get_atom
from social_cove.models.collection import (
    ArcType,
    Collection,
    get_collection_atoms,
    list_collections,
)


# Halflife constants in hours, keyed by ArcType
_HALFLIFE: dict[ArcType, float] = {
    ArcType.FLASH: 168.0,     # 7 days
    ArcType.STANDARD: 336.0,  # 14 days
    ArcType.SAGA: 1440.0,     # 60 days
}

# Atom-count thresholds for arc completeness
_ARC_COMPLETE_THRESHOLD: dict[ArcType, int] = {
    ArcType.FLASH: 2,
    ArcType.STANDARD: 4,
    ArcType.SAGA: 8,
}

# Factor weights (must sum to 1.0)
_W_ARC = 0.35
_W_COUNT = 0.20
_W_RECENCY = 0.15
_W_DIVERSITY = 0.15
_W_STALENESS = 0.15


class RipenessScorer:
    """Scores collections on readiness to become a post."""

    def __init__(self, db_conn: sqlite3.Connection) -> None:
        self.conn = db_conn

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def score(self, collection: Collection) -> float:
        """Compute composite ripeness in [0.0, 1.0]."""
        atom_ids = get_collection_atoms(self.conn, collection.id)
        atoms_data = self._load_atoms_meta(atom_ids)

        if not atoms_data:
            return 0.0

        atom_count = len(atoms_data)
        atom_types = {a["atom_type"] for a in atoms_data}
        timestamps = [a["created_at"] for a in atoms_data if a["created_at"]]

        now = datetime.now(timezone.utc)
        halflife = _HALFLIFE.get(collection.arc_type, _HALFLIFE[ArcType.STANDARD])

        # 1. Arc completeness (0.35)
        threshold = _ARC_COMPLETE_THRESHOLD.get(collection.arc_type, 4)
        arc_score = min(atom_count / threshold, 1.0)

        # 2. Atom count (0.20)
        count_score = min(atom_count / 10.0, 1.0)

        # 3. Recency (0.15) -- exponential decay from most recent atom
        if timestamps:
            most_recent = max(timestamps)
            hours_since = (now - most_recent).total_seconds() / 3600.0
            recency_score = math.exp(-0.693147 * hours_since / halflife)  # ln(2) ~ 0.693147
        else:
            recency_score = 0.0

        # 4. Diversity (0.15) -- unique atom types / 4, capped
        diversity_score = min(len(atom_types) / 4.0, 1.0)

        # 5. Staleness penalty (0.15)
        if timestamps:
            hours_since_last = (now - max(timestamps)).total_seconds() / 3600.0
            staleness_score = max(1.0 - (hours_since_last / halflife), 0.0)
        else:
            staleness_score = 0.0

        composite = (
            _W_ARC * arc_score
            + _W_COUNT * count_score
            + _W_RECENCY * recency_score
            + _W_DIVERSITY * diversity_score
            + _W_STALENESS * staleness_score
        )

        return max(0.0, min(composite, 1.0))

    def score_all(self) -> list[tuple[Collection, float]]:
        """Score every collection, return sorted descending by score."""
        collections = list_collections(self.conn)
        scored = [(c, self.score(c)) for c in collections]
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored

    def update_scores(self) -> None:
        """Score all collections and persist ripeness_score to the DB."""
        now = datetime.now(timezone.utc).isoformat()
        for coll, s in self.score_all():
            self.conn.execute(
                "UPDATE collections SET ripeness_score = ?, updated_at = ? WHERE id = ?",
                (s, now, coll.id),
            )
        self.conn.commit()

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _load_atoms_meta(self, atom_ids: list[str]) -> list[dict]:
        """Load lightweight metadata for scoring (type + timestamp)."""
        results: list[dict] = []
        for aid in atom_ids:
            atom = get_atom(self.conn, aid)
            if atom is None:
                continue
            ts = None
            if atom.created_at:
                try:
                    ts = datetime.fromisoformat(atom.created_at)
                    if ts.tzinfo is None:
                        ts = ts.replace(tzinfo=timezone.utc)
                except ValueError:
                    pass
            results.append({
                "atom_type": atom.atom_type.value,
                "created_at": ts,
            })
        return results
