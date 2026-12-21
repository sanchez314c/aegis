"""Pydantic v2 request/response models for the Social Cove API."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Response models
# ---------------------------------------------------------------------------


class AtomResponse(BaseModel):
    """Single atom returned by the API."""

    id: str
    content: str
    atom_type: str
    specificity: float
    sensitivity: str
    recurrence_count: int
    created_at: str | None = None


class CollectionResponse(BaseModel):
    """Single collection returned by the API."""

    id: str
    title: str | None = None
    arc_type: str
    source_boundary: str
    ripeness_score: float
    atom_count: int
    created_at: str | None = None


class DraftResponse(BaseModel):
    """Single draft returned by the API."""

    id: str
    collection_id: str
    version: int
    content: str
    template_id: str | None = None
    platform: str | None = None
    status: str
    created_at: str | None = None


class StatusResponse(BaseModel):
    """Engine health / status summary."""

    atoms_count: int
    collections_count: int
    drafts_count: int
    last_cycle_at: str | None = None
    uptime_seconds: float
    engine_version: str


# ---------------------------------------------------------------------------
# Request models
# ---------------------------------------------------------------------------


class IngestRequest(BaseModel):
    """Trigger manual ingestion of a source."""

    source_type: str
    source_id: str


class InjectionRequest(BaseModel):
    """Inject editorial feedback into a draft."""

    draft_id: str
    notes: str


# ---------------------------------------------------------------------------
# Pagination wrapper
# ---------------------------------------------------------------------------


class TreemapNodeResponse(BaseModel):
    """Single node in the treemap hierarchy."""

    name: str
    value: int
    recency: float = Field(ge=0.0, le=1.0)
    collectionId: str


class TreemapResponse(BaseModel):
    """D3-compatible treemap hierarchy."""

    name: str = "Social Cove"
    children: list[TreemapNodeResponse] = []


class PaginatedResponse(BaseModel):
    """Generic paginated container."""

    items: list[Any]
    total: int
    page: int = Field(ge=1)
    per_page: int = Field(ge=1)


# ---------------------------------------------------------------------------
# Onboarding models
# ---------------------------------------------------------------------------


class OnboardGitHubRequest(BaseModel):
    """Start GitHub-based onboarding ingestion."""

    username: str
    repos: list[str] | None = None


class OnboardSessionsRequest(BaseModel):
    """Start session-based onboarding ingestion."""

    source: str  # "knowledge_db" or "jsonl_dir"
    path: str | None = None


class OnboardStatusResponse(BaseModel):
    """Current onboarding progress."""

    phase: str  # "idle" | "discovering" | "extracting" | "processing" | "complete"
    progress_pct: float = Field(ge=0.0, le=100.0)
    atoms_found: int
    collections_formed: int


# ---------------------------------------------------------------------------
# Voice calibration models
# ---------------------------------------------------------------------------


class ABPair(BaseModel):
    """Single A/B calibration pair."""

    pair_id: str
    dimension: str
    a_label: str
    b_label: str
    a_text: str
    b_text: str


class VoicePairsResponse(BaseModel):
    """Response containing the 3 calibration pairs."""

    pairs: list[ABPair]


class CalibrationSelection(BaseModel):
    """Single selection from an A/B pair."""

    pair_id: str
    choice: str  # "a" or "b"


class VoiceCalibrateRequest(BaseModel):
    """Request to apply voice calibration selections."""

    selections: list[CalibrationSelection]


class VoiceResponse(BaseModel):
    """Current voice model state."""

    editorial: dict[str, Any]
    surface: dict[str, Any]


# ---------------------------------------------------------------------------
# Builder profile models
# ---------------------------------------------------------------------------


class WeekCount(BaseModel):
    """Atom count for a single week."""

    week: str
    count: int


class ExpertiseArea(BaseModel):
    """Expertise area with weekly atom counts."""

    topic: str
    atom_count: int
    weeks: list[WeekCount]


class GrowthTrend(BaseModel):
    """Growth trend for an atom type over months."""

    atom_type: str
    monthly_counts: list[int]


class TimelineEvent(BaseModel):
    """Timeline event for collection formation."""

    event_type: str
    collection_id: str | None = None
    timestamp: str
    description: str
