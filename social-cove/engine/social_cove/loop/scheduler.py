"""CycleScheduler: time-sliced processing loop for Social Cove engine."""

from __future__ import annotations

import asyncio
import logging
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from social_cove.config import Settings
from social_cove.db.connection import get_connection
from social_cove.embeddings.encoder import EmbeddingEncoder
from social_cove.embeddings.store import VectorStore
from social_cove.graph.concept_graph import ConceptGraph
from social_cove.ingest.session_parser import SessionParser
from social_cove.models.atom import save_atom
from social_cove.pipeline.collector import Collector
from social_cove.pipeline.deduplicator import Deduplicator
from social_cove.pipeline.extractor import AtomExtractor
from social_cove.pipeline.segmenter import Segmenter
from social_cove.pipeline.sensitivity import SensitivityClassifier

logger = logging.getLogger(__name__)

# Maximum sessions to ingest per cycle (keeps reactive phase bounded)
_MAX_SESSIONS_PER_CYCLE = 50


class CycleScheduler:
    """Runs the 5-minute processing cycle with time-sliced phases.

    Allocation per cycle:
        60% reactive  -- ingest new sessions from knowledge DB
        25% generative -- update collections + ripeness scores
        15% maintenance -- graph checkpoint
    """

    def __init__(
        self,
        settings: Settings,
        db_conn: sqlite3.Connection,
        encoder: EmbeddingEncoder,
        store: VectorStore,
        graph: ConceptGraph,
    ) -> None:
        self.settings = settings
        self._main_conn = db_conn  # kept for reference; NOT used in worker thread
        self.encoder = encoder
        self.store = store
        self.graph = graph

        # Pipeline components (initialised once, reused across cycles)
        self._parser = SessionParser()
        self._segmenter = Segmenter(encoder)
        self._extractor = AtomExtractor()
        self._deduplicator = Deduplicator(store, encoder)

        # Sensitivity classifier uses lazy spacy load internally
        self._classifier: SensitivityClassifier | None = None

    def _thread_conn(self) -> sqlite3.Connection:
        """Create a thread-local SQLite connection for worker-thread cycles.

        SQLite connections are bound to the thread that created them.  Since
        ``run_cycle`` is invoked via ``asyncio.to_thread``, we must open a
        fresh connection in the worker thread each cycle.
        """
        return get_connection(self.settings.db_path)

    def _get_classifier(self) -> SensitivityClassifier:
        """Lazy-init the sensitivity classifier (avoids spacy load at import)."""
        if self._classifier is None:
            self._classifier = SensitivityClassifier(
                employer_names=self.settings.employer_names,
            )
        return self._classifier

    # ------------------------------------------------------------------
    # Main cycle entry point
    # ------------------------------------------------------------------

    def run_cycle(self) -> None:
        """Execute one full processing cycle across all three phases."""
        logger.info("Cycle started")
        cycle_start = datetime.now(timezone.utc)

        # Open a thread-local connection for this cycle
        self.conn = self._thread_conn()

        # Phase 1: Reactive (60%) -- ingest unprocessed sessions
        try:
            self._reactive_phase()
        except Exception:
            logger.exception("Reactive phase error (non-fatal, continuing)")

        # Phase 2: Generative (25%) -- build edges, collect communities, score ripeness
        try:
            self._generative_phase()
        except Exception:
            logger.exception("Generative phase error (non-fatal, continuing)")

        # Phase 3: Maintenance (15%) -- checkpoint graph
        try:
            self._maintenance_phase()
        except Exception:
            logger.exception("Maintenance phase error (non-fatal, continuing)")

        # Close thread-local connection
        try:
            self.conn.close()
        except Exception:
            pass

        elapsed = (datetime.now(timezone.utc) - cycle_start).total_seconds()
        logger.info("Cycle completed in %.2fs", elapsed)

    # ------------------------------------------------------------------
    # Phase 1: Reactive -- ingest new sessions
    # ------------------------------------------------------------------

    def _reactive_phase(self) -> None:
        """Ingest unprocessed sessions from the knowledge DB / session exports."""
        unprocessed = self._find_unprocessed_sessions()
        if not unprocessed:
            logger.debug("No unprocessed sessions found")
            return

        for source_type, source_id, content in unprocessed[:_MAX_SESSIONS_PER_CYCLE]:
            try:
                atoms_count = self._ingest_session(source_type, source_id, content)
                self._log_ingestion(
                    self.conn, source_type, source_id, "completed", atoms_count, None
                )
                logger.info(
                    "Ingested %s/%s: %d new atoms", source_type, source_id, atoms_count
                )
            except Exception as exc:
                logger.exception("Failed to ingest %s/%s", source_type, source_id)
                self._log_ingestion(
                    self.conn, source_type, source_id, "error", 0, str(exc)
                )

    def _find_unprocessed_sessions(self) -> list[tuple[str, str, str]]:
        """Find session export files not yet recorded in ingestion_log.

        Returns list of (source_type, source_id, file_content) tuples.
        """
        exports_dir = Path(self.settings.session_exports_dir)
        if not exports_dir.is_dir():
            return []

        # Get already-processed source IDs from the ingestion log
        rows = self.conn.execute(
            "SELECT source_id FROM ingestion_log WHERE status IN ('completed', 'error')"
        ).fetchall()
        processed_ids = {r["source_id"] for r in rows}

        results: list[tuple[str, str, str]] = []
        for md_file in sorted(exports_dir.glob("*.md")):
            source_id = md_file.stem
            if source_id in processed_ids:
                continue
            try:
                content = md_file.read_text(encoding="utf-8")
                if len(content.strip()) > 50:
                    results.append(("session_export", source_id, content))
            except OSError:
                logger.warning("Could not read %s", md_file)

        return results

    def _ingest_session(self, source_type: str, source_id: str, content: str) -> int:
        """Run the full extraction pipeline on a single session.

        Returns the number of new atoms created.
        """
        # 1. Parse into text chunks
        chunks = self._parser.parse(content, source_id)
        if not chunks:
            return 0

        # 2. Segment by embedding shift
        segments = self._segmenter.segment(chunks)
        if not segments:
            return 0

        # 3. Extract atom candidates
        candidates = self._extractor.extract(segments)
        if not candidates:
            return 0

        # 4. Classify sensitivity on each candidate
        classifier = self._get_classifier()
        for candidate in candidates:
            candidate.sensitivity = classifier.classify(candidate)

        # 5. Deduplicate against existing atoms
        new_atoms = self._deduplicator.deduplicate(candidates, self.conn)

        # 6. Add new atoms to concept graph
        for atom in new_atoms:
            embedding = atom.embedding or self.encoder.encode_single(atom.content)
            self.graph.add_atom(
                atom.id,
                embedding,
                {
                    "atom_type": atom.atom_type.value
                    if hasattr(atom.atom_type, "value")
                    else str(atom.atom_type),
                    "created_at": atom.created_at or "",
                },
            )

        return len(new_atoms)

    # ------------------------------------------------------------------
    # Phase 2: Generative -- build edges, collect, score ripeness
    # ------------------------------------------------------------------

    def _generative_phase(self) -> None:
        """Build graph edges for dirty nodes, run collection, update ripeness."""
        # Build edges for newly added nodes
        new_edges = self.graph.build_edges(self.encoder, threshold=0.45)
        if new_edges:
            logger.info("Built %d new graph edges", new_edges)

        # Run collector to detect/update communities into collections
        collector = Collector(self.graph, self.conn, self.encoder)
        collections = collector.collect()
        if collections:
            logger.info("Updated %d collections", len(collections))

        # Score ripeness for all collections (RipenessScorer from Agent 2A)
        try:
            from social_cove.pipeline.ripeness import RipenessScorer

            scorer = RipenessScorer(self.conn)
            scorer.update_scores()
        except ImportError:
            logger.debug("RipenessScorer not yet available, skipping ripeness scoring")
        except Exception:
            logger.exception("Ripeness scoring failed (non-fatal)")

        # Generate drafts for ripe collections
        try:
            from social_cove.llm.client import OllamaClient
            from social_cove.pipeline.drafter import DraftGenerator

            llm = OllamaClient(
                base_url=self.settings.ollama_base_url,
                model=self.settings.ollama_model,
            )
            drafter = DraftGenerator(llm=llm, db_conn=self.conn)
            new_drafts = asyncio.run(drafter.generate_for_ripe(self.conn, min_ripeness=0.3))
            if new_drafts:
                logger.info("Generated %d new drafts", len(new_drafts))
        except Exception:
            logger.exception("Draft generation failed (non-fatal)")

    # ------------------------------------------------------------------
    # Phase 3: Maintenance -- checkpoint + log
    # ------------------------------------------------------------------

    def _maintenance_phase(self) -> None:
        """Checkpoint graph to disk."""
        try:
            self.graph.checkpoint(self.settings.graph_path)
            logger.debug("Graph checkpointed to %s", self.settings.graph_path)
        except Exception:
            logger.exception("Graph checkpoint failed")

    # ------------------------------------------------------------------
    # Ingestion logging
    # ------------------------------------------------------------------

    @staticmethod
    def _log_ingestion(
        conn: sqlite3.Connection,
        source_type: str,
        source_id: str,
        status: str,
        atoms_count: int,
        error: str | None,
    ) -> None:
        """Write a row to the ingestion_log table."""
        now = datetime.now(timezone.utc).isoformat()
        conn.execute(
            "INSERT INTO ingestion_log "
            "(source_type, source_id, status, atoms_extracted, error_message, started_at, completed_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (source_type, source_id, status, atoms_count, error, now, now),
        )
        conn.commit()
