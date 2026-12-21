"""Central configuration via pydantic-settings."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

_PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    db_path: Path = _PROJECT_ROOT / "data" / "social_cove.db"
    chroma_path: Path = _PROJECT_ROOT / "data" / "chroma"
    graph_path: Path = _PROJECT_ROOT / "data" / "concept_graph.graphml"
    graph_wal_path: Path = _PROJECT_ROOT / "data" / "concept_graph.wal"
    knowledge_db_path: Path = Path.home() / ".claude" / "knowledge" / "db" / "knowledge.db"
    session_exports_dir: Path = Path.home() / ".claude" / "projects" / "-home-heathen-admin" / "session-exports"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen3:8b"
    embedding_model: str = "all-MiniLM-L6-v2"
    embedding_device: str = "cuda"
    employer_names: list[str] = []
    cycle_interval_seconds: int = 300
    post_queue_path: Path = Path(
        "/media/heathen-admin/RAID/Development/Projects/assistant/socials/post-queue.md"
    )
    port: int = 8420

    model_config = SettingsConfigDict(env_prefix="SOCIAL_COVE_")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached singleton Settings instance."""
    return Settings()
