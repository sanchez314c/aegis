# Social Cove

Local-first semantic analysis engine that watches a developer's work, extracts insight "atoms," clusters them into narrative arcs, and generates social media post drafts.

## Architecture

Two-process design:
- **Engine** (Python FastAPI daemon, port 8420) — ML pipeline, processing loop, API
- **Portal** (Electron + React, Neo-Noir Glass) — viewer/controller connecting to engine API

## Stack

| Layer | Tech |
|-------|------|
| Embeddings | sentence-transformers (all-MiniLM-L6-v2, 384-dim, CUDA) |
| NER | spaCy (en_core_web_sm) |
| Vector DB | ChromaDB (PersistentClient, cosine) |
| Graph | NetworkX + Louvain community detection |
| Relational | SQLite3, WAL, FTS5 |
| API | FastAPI + Uvicorn |
| LLM | Ollama (qwen3:8b default) |
| Frontend | Electron 38, React 19, Zustand 5, Tailwind 4, D3 7 |
| Design | Neo-Noir Glass Monitor |

## Key Directories

```
engine/social_cove/
  api/          — FastAPI routes + Pydantic schemas
  db/           — SQLite schema + connection
  detectors/    — Signal detectors (NER, decision, quantitative, opinion)
  embeddings/   — MiniLM encoder + ChromaDB vector store
  graph/        — NetworkX concept graph
  ingest/       — Parsers (session, GitHub, JSONL)
  llm/          — Ollama client + 8 draft templates
  loop/         — 5-minute processing cycle scheduler
  models/       — Atom, Collection, Draft, Voice dataclasses
  pipeline/     — Segmenter → Extractor → Deduplicator → Sensitivity → Collector → Ripeness → Drafter
  voice/        — Voice calibrator + learner

portal/src/
  main/         — Electron main process (frameless, IPC)
  preload/      — contextBridge (window.cove)
  renderer/src/
    components/ — Shell, Treemap, Collections, Drafts, Onboarding, Profile
    stores/     — Zustand (engine state, UI state)
    lib/        — API client (fetch → localhost:8420)
    styles/     — Neo-Noir Glass tokens + globals
```

## Running

```bash
# Engine
cd engine && pip install -e . && python -m social_cove.main

# Portal
cd portal && npm install && npm run dev

# Tests
cd engine && python -m pytest tests/ -v
```

## Ports

- 8420: Engine API (configurable via SOCIAL_COVE_PORT)
- Electron dev: assigned by electron-vite

## Data Model

- **Atom**: 1-3 sentence insight unit. Types: TECHNIQUE, DECISION, METRIC, OPINION, FRUSTRATION, BREAKTHROUGH, COMBINATION
- **Collection**: Thematic cluster of atoms. Arc types: FLASH (<48h), STANDARD (2-14d), SAGA (14d+)
- **Draft**: Post draft from a ripe collection. 8 templates. Status: draft → approved → posted | killed
- **Voice**: Editorial (what to say) + Surface (how to say it). Learns from injections and approvals.

## Processing Pipeline

Segment → Extract (multi-signal, threshold 0.25, bypass 0.55) → Dedup (cosine 0.15) → Classify sensitivity → Collect (Louvain communities) → Score ripeness → Draft (template + two-pass voice)

## Extraction Thresholds

- Composite threshold: 0.25 (weighted average of 4 detectors)
- Single-signal bypass: 0.55 (any detector firing strongly passes regardless)
- Empirically calibrated to ~16% extraction rate from session content
