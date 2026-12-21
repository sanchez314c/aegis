"""FastAPI router with all Social Cove API endpoints."""

from __future__ import annotations

import asyncio
import json
import logging
import math
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import JSONResponse

from social_cove.api.schemas import (
    ABPair,
    AtomResponse,
    CollectionResponse,
    DraftResponse,
    ExpertiseArea,
    GrowthTrend,
    IngestRequest,
    InjectionRequest,
    OnboardGitHubRequest,
    OnboardSessionsRequest,
    OnboardStatusResponse,
    PaginatedResponse,
    StatusResponse,
    TimelineEvent,
    TreemapNodeResponse,
    TreemapResponse,
    VoiceCalibrateRequest,
    VoicePairsResponse,
    VoiceResponse,
    WeekCount,
)
from social_cove.config import get_settings
from social_cove.db.schema import init_db
from social_cove.models.atom import (
    AtomType,
    get_atom,
    list_atoms,
    search_atoms_fts,
)
from social_cove.models.collection import (
    ArcType,
    get_collection,
    get_collection_atoms,
    list_collections,
)
from social_cove.models.draft import (
    get_draft,
    list_drafts,
    update_draft_status,
)

router = APIRouter(prefix="/api")

# ---------------------------------------------------------------------------
# Startup timestamp (set when module loads; overridden by app lifespan)
# ---------------------------------------------------------------------------
_start_time: float = time.time()


def set_start_time(t: float) -> None:
    """Allow the app lifespan to set the true startup timestamp."""
    global _start_time
    _start_time = t


# ---------------------------------------------------------------------------
# DB dependency
# ---------------------------------------------------------------------------


def _get_db_conn() -> sqlite3.Connection:
    """Yield a DB connection from settings. FastAPI Depends handles lifecycle."""
    settings = get_settings()
    conn = init_db(settings.db_path)
    return conn


DBConn = Annotated[sqlite3.Connection, Depends(_get_db_conn)]

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _atom_to_response(atom) -> AtomResponse:
    return AtomResponse(
        id=atom.id,
        content=atom.content,
        atom_type=atom.atom_type.value if hasattr(atom.atom_type, "value") else str(atom.atom_type),
        specificity=atom.specificity,
        sensitivity=atom.sensitivity.value if hasattr(atom.sensitivity, "value") else str(atom.sensitivity),
        recurrence_count=atom.recurrence_count,
        created_at=atom.created_at,
    )


def _collection_to_response(coll, atom_count: int) -> CollectionResponse:
    return CollectionResponse(
        id=coll.id,
        title=coll.title,
        arc_type=coll.arc_type.value if hasattr(coll.arc_type, "value") else str(coll.arc_type),
        source_boundary=coll.source_boundary,
        ripeness_score=coll.ripeness_score,
        atom_count=atom_count,
        created_at=coll.created_at,
    )


def _draft_to_response(draft) -> DraftResponse:
    return DraftResponse(
        id=draft.id,
        collection_id=draft.collection_id,
        version=draft.version,
        content=draft.content,
        template_id=draft.template_id,
        platform=draft.platform,
        status=draft.status,
        created_at=draft.created_at,
    )


def _paginate(items: list, page: int, per_page: int, total_override: int | None = None) -> tuple[list, int]:
    """Slice a list by page/per_page and return (page_items, total).

    When ``total_override`` is provided (e.g. from a DB COUNT query), it is
    used instead of ``len(items)`` so that the total reflects the full
    dataset, not just the fetched window.
    """
    total = total_override if total_override is not None else len(items)
    start = (page - 1) * per_page
    end = start + per_page
    return items[start:end], total


# ---------------------------------------------------------------------------
# Status
# ---------------------------------------------------------------------------


@router.get("/status", response_model=StatusResponse)
async def get_status(conn: DBConn) -> StatusResponse:
    """Return engine status with aggregate counts and uptime."""
    from social_cove import __version__

    atoms_count = conn.execute("SELECT COUNT(*) FROM atoms").fetchone()[0]
    collections_count = conn.execute("SELECT COUNT(*) FROM collections").fetchone()[0]
    drafts_count = conn.execute("SELECT COUNT(*) FROM drafts").fetchone()[0]

    row = conn.execute(
        "SELECT completed_at FROM ingestion_log ORDER BY id DESC LIMIT 1"
    ).fetchone()
    last_cycle_at = row["completed_at"] if row and row["completed_at"] else None

    uptime = time.time() - _start_time

    return StatusResponse(
        atoms_count=atoms_count,
        collections_count=collections_count,
        drafts_count=drafts_count,
        last_cycle_at=last_cycle_at,
        uptime_seconds=round(uptime, 2),
        engine_version=__version__,
    )


# ---------------------------------------------------------------------------
# Treemap
# ---------------------------------------------------------------------------


@router.get("/treemap", response_model=TreemapResponse)
async def api_treemap(conn: DBConn) -> TreemapResponse:
    """Return D3-compatible treemap hierarchy of all collections."""
    colls = list_collections(conn, limit=500)
    now = datetime.now(timezone.utc)
    children: list[TreemapNodeResponse] = []

    for coll in colls:
        atom_ids = get_collection_atoms(conn, coll.id)
        atom_count = len(atom_ids)
        if atom_count == 0:
            continue

        latest_ts = conn.execute(
            "SELECT MAX(created_at) AS latest FROM atoms WHERE id IN ({})".format(
                ",".join("?" for _ in atom_ids)
            ),
            atom_ids,
        ).fetchone()

        recency = 0.0
        if latest_ts and latest_ts["latest"]:
            try:
                ts = datetime.fromisoformat(latest_ts["latest"])
                if ts.tzinfo is None:
                    ts = ts.replace(tzinfo=timezone.utc)
                hours_ago = max((now - ts).total_seconds() / 3600.0, 0.0)
                recency = math.exp(-0.693147 * hours_ago / 336.0)
            except ValueError:
                pass

        children.append(TreemapNodeResponse(
            name=coll.title or "Untitled",
            value=atom_count,
            recency=round(recency, 4),
            collectionId=coll.id,
        ))

    return TreemapResponse(children=children)


# ---------------------------------------------------------------------------
# Atoms
# ---------------------------------------------------------------------------


@router.get("/atoms", response_model=PaginatedResponse)
async def api_list_atoms(
    conn: DBConn,
    type: str | None = Query(None, description="Filter by atom type"),
    search: str | None = Query(None, description="Full-text search query"),
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=500),
) -> PaginatedResponse:
    """List atoms with optional type filter or FTS search."""
    if search:
        atoms = search_atoms_fts(conn, search, limit=per_page * page)
        # FTS doesn't have a cheap count; use result length as upper bound
        full_count = len(atoms)
    elif type:
        try:
            at = AtomType(type.upper())
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Unknown atom type: {type}")
        atoms = list_atoms(conn, atom_type=at, limit=per_page * page)
        full_count = conn.execute(
            "SELECT COUNT(*) FROM atoms WHERE atom_type = ?", (at.value,)
        ).fetchone()[0]
    else:
        atoms = list_atoms(conn, limit=per_page * page)
        full_count = conn.execute("SELECT COUNT(*) FROM atoms").fetchone()[0]

    responses = [_atom_to_response(a) for a in atoms]
    page_items, total = _paginate(responses, page, per_page, total_override=full_count)

    return PaginatedResponse(items=page_items, total=total, page=page, per_page=per_page)


@router.get("/atoms/{atom_id}", response_model=AtomResponse)
async def api_get_atom(atom_id: str, conn: DBConn) -> AtomResponse:
    """Get a single atom by ID."""
    atom = get_atom(conn, atom_id)
    if atom is None:
        raise HTTPException(status_code=404, detail=f"Atom {atom_id} not found")
    return _atom_to_response(atom)


# ---------------------------------------------------------------------------
# Collections
# ---------------------------------------------------------------------------


@router.get("/collections", response_model=PaginatedResponse)
async def api_list_collections(
    conn: DBConn,
    arc_type: str | None = Query(None, description="Filter by arc type"),
    min_ripeness: float | None = Query(None, ge=0.0, le=1.0, description="Minimum ripeness score"),
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=500),
) -> PaginatedResponse:
    """List collections with optional arc type and ripeness filters."""
    at = None
    if arc_type:
        try:
            at = ArcType(arc_type.upper())
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Unknown arc type: {arc_type}")

    colls = list_collections(conn, arc_type=at, limit=per_page * page)

    if min_ripeness is not None:
        colls = [c for c in colls if c.ripeness_score >= min_ripeness]

    responses = [
        _collection_to_response(c, len(get_collection_atoms(conn, c.id)))
        for c in colls
    ]
    page_items, total = _paginate(responses, page, per_page)

    return PaginatedResponse(items=page_items, total=total, page=page, per_page=per_page)


@router.get("/collections/{collection_id}", response_model=CollectionResponse)
async def api_get_collection(collection_id: str, conn: DBConn) -> CollectionResponse:
    """Get a single collection by ID, including atom count."""
    coll = get_collection(conn, collection_id)
    if coll is None:
        raise HTTPException(status_code=404, detail=f"Collection {collection_id} not found")
    atom_ids = get_collection_atoms(conn, collection_id)
    return _collection_to_response(coll, len(atom_ids))


@router.get("/collections/{collection_id}/atoms", response_model=PaginatedResponse)
async def api_get_collection_atoms(
    collection_id: str,
    conn: DBConn,
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=500),
) -> PaginatedResponse:
    """List atoms belonging to a collection."""
    coll = get_collection(conn, collection_id)
    if coll is None:
        raise HTTPException(status_code=404, detail=f"Collection {collection_id} not found")

    atom_ids = get_collection_atoms(conn, collection_id)
    atoms = []
    for aid in atom_ids:
        a = get_atom(conn, aid)
        if a is not None:
            atoms.append(_atom_to_response(a))

    page_items, total = _paginate(atoms, page, per_page)
    return PaginatedResponse(items=page_items, total=total, page=page, per_page=per_page)


# ---------------------------------------------------------------------------
# Drafts
# ---------------------------------------------------------------------------


@router.get("/drafts", response_model=PaginatedResponse)
async def api_list_drafts(
    conn: DBConn,
    status: str | None = Query(None, description="Filter by status"),
    collection_id: str | None = Query(None, description="Filter by collection ID"),
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=500),
) -> PaginatedResponse:
    """List drafts with optional status and collection filters."""
    drafts = list_drafts(conn, collection_id=collection_id, status=status, limit=per_page * page)
    responses = [_draft_to_response(d) for d in drafts]
    page_items, total = _paginate(responses, page, per_page)
    return PaginatedResponse(items=page_items, total=total, page=page, per_page=per_page)


@router.get("/drafts/{draft_id}", response_model=DraftResponse)
async def api_get_draft(draft_id: str, conn: DBConn) -> DraftResponse:
    """Get a single draft by ID."""
    draft = get_draft(conn, draft_id)
    if draft is None:
        raise HTTPException(status_code=404, detail=f"Draft {draft_id} not found")
    return _draft_to_response(draft)


@router.post("/drafts/{draft_id}/inject", response_model=DraftResponse)
async def api_inject_feedback(draft_id: str, body: InjectionRequest, conn: DBConn) -> DraftResponse:
    """Inject editorial feedback notes into a draft."""
    draft = get_draft(conn, draft_id)
    if draft is None:
        raise HTTPException(status_code=404, detail=f"Draft {draft_id} not found")

    # Build the injection note entry
    note_entry = {
        "notes": body.notes,
        "injected_at": datetime.now(timezone.utc).isoformat(),
    }

    # Append to existing injection_notes or start fresh
    existing_notes = draft.injection_notes or []
    existing_notes.append(note_entry)

    conn.execute(
        "UPDATE drafts SET injection_notes = ?, updated_at = datetime('now') WHERE id = ?",
        (json.dumps(existing_notes), draft_id),
    )
    conn.commit()

    # Re-fetch to return updated state
    updated = get_draft(conn, draft_id)
    return _draft_to_response(updated)


@router.post("/drafts/{draft_id}/approve", response_model=DraftResponse)
async def api_approve_draft(draft_id: str, conn: DBConn) -> DraftResponse:
    """Set a draft's status to 'approved'."""
    draft = get_draft(conn, draft_id)
    if draft is None:
        raise HTTPException(status_code=404, detail=f"Draft {draft_id} not found")

    update_draft_status(conn, draft_id, "approved")
    updated = get_draft(conn, draft_id)
    return _draft_to_response(updated)


@router.post("/drafts/{draft_id}/kill", response_model=DraftResponse)
async def api_kill_draft(draft_id: str, conn: DBConn) -> DraftResponse:
    """Set a draft's status to 'killed'."""
    draft = get_draft(conn, draft_id)
    if draft is None:
        raise HTTPException(status_code=404, detail=f"Draft {draft_id} not found")

    update_draft_status(conn, draft_id, "killed")
    updated = get_draft(conn, draft_id)
    return _draft_to_response(updated)


# ---------------------------------------------------------------------------
# Ingestion
# ---------------------------------------------------------------------------


@router.post("/ingest", status_code=202)
async def api_trigger_ingest(body: IngestRequest, conn: DBConn) -> JSONResponse:
    """Trigger ingestion of a source. Returns 202 Accepted (async processing)."""
    now = datetime.now(timezone.utc).isoformat()
    conn.execute(
        "INSERT INTO ingestion_log (source_type, source_id, status, started_at) "
        "VALUES (?, ?, 'queued', ?)",
        (body.source_type, body.source_id, now),
    )
    conn.commit()

    return JSONResponse(
        status_code=202,
        content={
            "status": "queued",
            "source_type": body.source_type,
            "source_id": body.source_id,
        },
    )


# ---------------------------------------------------------------------------
# Onboarding
# ---------------------------------------------------------------------------

_onboard_log = logging.getLogger("social_cove.onboard")

# Module-level onboarding progress state. Reset per new onboard run.
_onboard_state: dict = {
    "phase": "idle",
    "progress_pct": 0.0,
    "atoms_found": 0,
    "collections_formed": 0,
}
_onboard_lock = asyncio.Lock()


def _reset_onboard() -> None:
    _onboard_state.update(
        phase="idle", progress_pct=0.0, atoms_found=0, collections_formed=0,
    )


async def _run_github_onboard(username: str, repos: list[str] | None) -> None:
    """Background task: ingest GitHub repos and update onboard state."""
    from social_cove.ingest.github_parser import GitHubParser, GitHubCLIError

    try:
        parser = GitHubParser(username=username, repos=repos)

        _onboard_state["phase"] = "discovering"
        _onboard_state["progress_pct"] = 10.0

        if parser.repos is None:
            discovered = await parser.discover_repos()
            repo_names = [r["name"] for r in discovered[:3]]
        else:
            repo_names = parser.repos

        _onboard_state["phase"] = "extracting"
        _onboard_state["progress_pct"] = 20.0

        all_chunks = []
        total_repos = len(repo_names) if repo_names else 1
        for idx, repo_name in enumerate(repo_names):
            chunks = await parser.extract_from_repo(repo_name)
            all_chunks.extend(chunks)
            _onboard_state["atoms_found"] = len(all_chunks)
            _onboard_state["progress_pct"] = 20.0 + (60.0 * (idx + 1) / total_repos)

        _onboard_state["phase"] = "processing"
        _onboard_state["progress_pct"] = 85.0
        _onboard_state["atoms_found"] = len(all_chunks)
        # Collections count is a rough grouping estimate (1 per 10 chunks)
        _onboard_state["collections_formed"] = max(1, len(all_chunks) // 10)

        _onboard_state["phase"] = "complete"
        _onboard_state["progress_pct"] = 100.0

    except GitHubCLIError as exc:
        _onboard_log.error("GitHub onboard failed: %s", exc)
        _onboard_state["phase"] = "complete"
        _onboard_state["progress_pct"] = 100.0
    except Exception:
        _onboard_log.exception("GitHub onboard unexpected error")
        _onboard_state["phase"] = "complete"
        _onboard_state["progress_pct"] = 100.0


async def _run_sessions_onboard(source: str, path: str | None) -> None:
    """Background task: ingest session data and update onboard state."""
    from social_cove.ingest.jsonl_parser import JSONLSessionParser

    try:
        parser = JSONLSessionParser()
        _onboard_state["phase"] = "discovering"
        _onboard_state["progress_pct"] = 10.0

        if source == "jsonl_dir":
            dir_path = Path(path) if path else Path.home() / ".claude" / "projects"
            files = parser.scan_directory(dir_path)
        else:
            # knowledge_db source: look for JSONL exports alongside the knowledge DB
            settings = get_settings()
            session_dir = settings.session_exports_dir
            dir_path = Path(path) if path else session_dir
            files = parser.scan_directory(dir_path)

        _onboard_state["phase"] = "extracting"
        _onboard_state["progress_pct"] = 20.0

        all_chunks = []
        total_files = len(files) if files else 1
        for idx, fpath in enumerate(files):
            chunks = parser.parse(fpath)
            all_chunks.extend(chunks)
            _onboard_state["atoms_found"] = len(all_chunks)
            _onboard_state["progress_pct"] = 20.0 + (60.0 * (idx + 1) / total_files)

        _onboard_state["phase"] = "processing"
        _onboard_state["progress_pct"] = 85.0
        _onboard_state["atoms_found"] = len(all_chunks)
        _onboard_state["collections_formed"] = max(1, len(all_chunks) // 10)

        _onboard_state["phase"] = "complete"
        _onboard_state["progress_pct"] = 100.0

    except Exception:
        _onboard_log.exception("Sessions onboard error")
        _onboard_state["phase"] = "complete"
        _onboard_state["progress_pct"] = 100.0


@router.post("/onboard/github", status_code=202)
async def api_onboard_github(body: OnboardGitHubRequest) -> JSONResponse:
    """Start GitHub-based onboarding. Returns 202 immediately."""
    async with _onboard_lock:
        _reset_onboard()
        _onboard_state["phase"] = "discovering"
        _onboard_state["progress_pct"] = 5.0

    asyncio.create_task(_run_github_onboard(body.username, body.repos))

    return JSONResponse(
        status_code=202,
        content={"status": "started", "source": "github", "username": body.username},
    )


@router.post("/onboard/sessions", status_code=202)
async def api_onboard_sessions(body: OnboardSessionsRequest) -> JSONResponse:
    """Start session-based onboarding. Returns 202 immediately."""
    if body.source not in ("knowledge_db", "jsonl_dir"):
        raise HTTPException(
            status_code=400,
            detail=f"Invalid source: {body.source}. Must be 'knowledge_db' or 'jsonl_dir'.",
        )

    async with _onboard_lock:
        _reset_onboard()
        _onboard_state["phase"] = "discovering"
        _onboard_state["progress_pct"] = 5.0

    asyncio.create_task(_run_sessions_onboard(body.source, body.path))

    return JSONResponse(
        status_code=202,
        content={"status": "started", "source": body.source},
    )


@router.get("/onboard/status", response_model=OnboardStatusResponse)
async def api_onboard_status() -> OnboardStatusResponse:
    """Return current onboarding progress."""
    return OnboardStatusResponse(
        phase=_onboard_state["phase"],
        progress_pct=_onboard_state["progress_pct"],
        atoms_found=_onboard_state["atoms_found"],
        collections_formed=_onboard_state["collections_formed"],
    )


# ---------------------------------------------------------------------------
# Voice calibration
# ---------------------------------------------------------------------------


@router.get("/voice/pairs", response_model=VoicePairsResponse)
async def api_voice_pairs(conn: DBConn) -> VoicePairsResponse:
    """Return 3 A/B calibration pairs generated from real atoms."""
    from social_cove.voice.calibrator import VoiceCalibrator

    atoms = list_atoms(conn, limit=50)
    calibrator = VoiceCalibrator()
    pairs = calibrator.generate_pairs(atoms)

    return VoicePairsResponse(
        pairs=[
            ABPair(
                pair_id=p["pair_id"],
                dimension=p["dimension"],
                a_label=p["a_label"],
                b_label=p["b_label"],
                a_text=p["a_text"],
                b_text=p["b_text"],
            )
            for p in pairs
        ]
    )


@router.post("/voice/calibrate", response_model=VoiceResponse)
async def api_voice_calibrate(body: VoiceCalibrateRequest, conn: DBConn) -> VoiceResponse:
    """Apply A/B calibration selections to seed the voice model."""
    from social_cove.voice.calibrator import VoiceCalibrator

    calibrator = VoiceCalibrator()
    selections = [{"pair_id": s.pair_id, "choice": s.choice} for s in body.selections]
    voice, style = calibrator.apply_selections(selections, conn)

    return VoiceResponse(
        editorial={
            "amplified_types": voice.amplified_types,
            "suppressed_types": voice.suppressed_types,
            "sharpening_rate": voice.sharpening_rate,
            "context_addition_rate": voice.context_addition_rate,
            "cross_cluster_merges": voice.cross_cluster_merges,
        },
        surface={
            "avg_sentence_length": style.avg_sentence_length,
            "contraction_rate": style.contraction_rate,
            "forbidden_phrases": style.forbidden_phrases,
        },
    )


@router.get("/voice/current", response_model=VoiceResponse)
async def api_voice_current(conn: DBConn) -> VoiceResponse:
    """Return the current EditorialVoice + SurfaceStyle."""
    from social_cove.voice.learner import VoiceLearner

    learner = VoiceLearner(conn)
    voice, style = learner.get_current_voice()

    return VoiceResponse(
        editorial={
            "amplified_types": voice.amplified_types,
            "suppressed_types": voice.suppressed_types,
            "sharpening_rate": voice.sharpening_rate,
            "context_addition_rate": voice.context_addition_rate,
            "cross_cluster_merges": voice.cross_cluster_merges,
        },
        surface={
            "avg_sentence_length": style.avg_sentence_length,
            "contraction_rate": style.contraction_rate,
            "forbidden_phrases": style.forbidden_phrases,
        },
    )


# ---------------------------------------------------------------------------
# Builder Profile
# ---------------------------------------------------------------------------


@router.get("/profile/expertise", response_model=list[ExpertiseArea])
async def api_profile_expertise(conn: DBConn) -> list[ExpertiseArea]:
    """Return expertise areas with weekly atom counts, grouped by topic.

    Topics are derived from collection titles. Weekly counts show the atom
    accumulation over recent weeks.
    """
    colls = list_collections(conn, limit=500)
    expertise: list[ExpertiseArea] = []

    for coll in colls:
        if not coll.title:
            continue

        atom_ids = get_collection_atoms(conn, coll.id)
        if not atom_ids:
            continue

        # Get atoms with timestamps for weekly breakdown
        placeholders = ",".join("?" for _ in atom_ids)
        rows = conn.execute(
            f"SELECT created_at FROM atoms WHERE id IN ({placeholders})",
            atom_ids,
        ).fetchall()

        # Group by ISO week
        week_counts: dict[str, int] = {}
        for row in rows:
            ts = row["created_at"] or ""
            if ts:
                try:
                    dt = datetime.fromisoformat(ts)
                    week_key = dt.strftime("%Y-W%W")
                    week_counts[week_key] = week_counts.get(week_key, 0) + 1
                except ValueError:
                    pass

        # Sort weeks chronologically, keep last 8
        sorted_weeks = sorted(week_counts.items())[-8:]

        expertise.append(ExpertiseArea(
            topic=coll.title,
            atom_count=len(atom_ids),
            weeks=[WeekCount(week=w, count=c) for w, c in sorted_weeks],
        ))

    # Sort by atom count descending, limit to top 10
    expertise.sort(key=lambda e: e.atom_count, reverse=True)
    return expertise[:10]


@router.get("/profile/growth", response_model=list[GrowthTrend])
async def api_profile_growth(conn: DBConn) -> list[GrowthTrend]:
    """Return atom type distribution over recent months."""
    # Get all atom types present
    type_rows = conn.execute(
        "SELECT DISTINCT atom_type FROM atoms"
    ).fetchall()

    # Determine month range: last 6 months
    now = datetime.now(timezone.utc)
    months: list[str] = []
    for i in range(5, -1, -1):
        m = now.month - i
        y = now.year
        while m <= 0:
            m += 12
            y -= 1
        months.append(f"{y}-{m:02d}")

    trends: list[GrowthTrend] = []
    for type_row in type_rows:
        atype = type_row["atom_type"]
        monthly: list[int] = []

        for month_str in months:
            # Count atoms of this type created in this month
            count = conn.execute(
                "SELECT COUNT(*) FROM atoms WHERE atom_type = ? "
                "AND strftime('%Y-%m', created_at) = ?",
                (atype, month_str),
            ).fetchone()[0]
            monthly.append(count)

        trends.append(GrowthTrend(atom_type=atype, monthly_counts=monthly))

    return trends


@router.get("/profile/timeline", response_model=list[TimelineEvent])
async def api_profile_timeline(conn: DBConn) -> list[TimelineEvent]:
    """Return a timeline of collection formation and draft events."""
    events: list[TimelineEvent] = []

    # Collection creation events
    colls = list_collections(conn, limit=100)
    for coll in colls:
        if coll.created_at:
            events.append(TimelineEvent(
                event_type="collection_formed",
                collection_id=coll.id,
                timestamp=coll.created_at,
                description=f"Collection formed: {coll.title or 'Untitled'}",
            ))

    # Draft approval events
    approved_drafts = list_drafts(conn, status="approved", limit=100)
    for draft in approved_drafts:
        if draft.updated_at or draft.created_at:
            events.append(TimelineEvent(
                event_type="draft_approved",
                collection_id=draft.collection_id,
                timestamp=draft.updated_at or draft.created_at or "",
                description=f"Draft approved: {draft.content[:60]}..." if len(draft.content) > 60 else f"Draft approved: {draft.content}",
            ))

    # Sort by timestamp descending
    events.sort(key=lambda e: e.timestamp, reverse=True)
    return events[:50]
