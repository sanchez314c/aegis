"""Deduplicator: prevents duplicate atoms via vector similarity."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from uuid import uuid4

from social_cove.models.atom import (
    Atom,
    AtomType,
    Sensitivity,
    SourceRef,
    SourceVisibility,
    save_atom,
)
from social_cove.pipeline.extractor import AtomCandidate


class Deduplicator:
    """Deduplicate atom candidates against existing atoms in the vector store."""

    def __init__(self, store, encoder, distance_threshold: float = 0.15) -> None:
        self.store = store
        self.encoder = encoder
        self.distance_threshold = distance_threshold

    def deduplicate(self, candidates: list[AtomCandidate], db_conn: sqlite3.Connection) -> list[Atom]:
        """Deduplicate candidates against ChromaDB + SQLite.

        For each candidate:
        1. Encode text to 384-dim embedding
        2. Query ChromaDB for neighbors within cosine distance threshold
        3. If match found:
           a. Increment existing atom's recurrence_count in SQLite
           b. Add new source_ref to atom_sources table
           c. Skip insertion
        4. If no match:
           a. Create new Atom with uuid4 id
           b. Insert into SQLite atoms table
           c. Upsert into ChromaDB with metadata
        5. Return list of NEW atoms only
        """
        if not candidates:
            return []

        new_atoms: list[Atom] = []
        now = datetime.now(timezone.utc).isoformat()

        for candidate in candidates:
            # Encode the candidate text
            embedding = self.encoder.encode_single(candidate.content)

            # Query for near-duplicates (VectorStore handles distance filtering internally)
            neighbors = self.store.query_nearest(
                embedding,
                n=1,
                distance_threshold=self.distance_threshold,
            )

            is_duplicate = False

            if neighbors:
                for neighbor in neighbors:
                    existing_id = neighbor.get("id", "")
                    if existing_id:
                        self._increment_recurrence(db_conn, existing_id)
                        self._add_source_ref(db_conn, existing_id, candidate, now)
                        is_duplicate = True
                        break

            if not is_duplicate:
                # Create a new atom
                atom = self._candidate_to_atom(candidate, embedding, now)
                save_atom(db_conn, atom)
                self.store.upsert(
                    ids=[atom.id],
                    embeddings=[embedding],
                    metadatas=[{
                        "atom_type": atom.atom_type.value,
                        "specificity": atom.specificity,
                        "content_preview": atom.content[:200],
                    }],
                )
                new_atoms.append(atom)

        return new_atoms

    @staticmethod
    def _candidate_to_atom(candidate: AtomCandidate, embedding: list[float], now: str) -> Atom:
        """Convert an AtomCandidate into a full Atom."""
        source_chunk = candidate.source_segment.source_chunk

        source_ref = SourceRef(
            file=source_chunk.source_id if source_chunk else "unknown",
            line_start=source_chunk.line_start if source_chunk else None,
            line_end=source_chunk.line_end if source_chunk else None,
            timestamp=source_chunk.timestamp if source_chunk else None,
        )

        return Atom(
            id=str(uuid4()),
            content=candidate.content,
            atom_type=candidate.atom_type,
            embedding=embedding,
            source_ref=source_ref,
            source_visibility=SourceVisibility.SESSION_LOG,
            content_exportable=False,
            sensitivity=Sensitivity.CAUTION,
            confidence=0.5,
            novelty=1.0,
            specificity=candidate.specificity,
            recurrence_count=1,
            created_at=now,
            updated_at=now,
        )

    @staticmethod
    def _increment_recurrence(conn: sqlite3.Connection, atom_id: str) -> None:
        """Increment recurrence_count for an existing atom."""
        conn.execute(
            "UPDATE atoms SET recurrence_count = recurrence_count + 1, "
            "updated_at = datetime('now') WHERE id = ?",
            (atom_id,),
        )
        conn.commit()

    @staticmethod
    def _add_source_ref(
        conn: sqlite3.Connection,
        atom_id: str,
        candidate: AtomCandidate,
        timestamp: str,
    ) -> None:
        """Add a new source reference for a duplicate atom."""
        source_chunk = candidate.source_segment.source_chunk
        source_id = source_chunk.source_id if source_chunk else "unknown"

        conn.execute(
            "INSERT OR IGNORE INTO atom_sources (atom_id, source_type, source_id, ingested_at) "
            "VALUES (?, ?, ?, ?)",
            (atom_id, "session", source_id, timestamp),
        )
        conn.commit()
