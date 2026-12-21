I now have comprehensive knowledge of the codebase patterns, infrastructure, and constraints. Here is the complete implementation plan.

---

## Social Cove -- Phased Implementation Plan

### 0. Architecture Overview

Two-process architecture matching the BetterClaw pattern:

**Engine** (Python, FastAPI, systemd service): Runs continuously. Handles the ML pipeline, processing loop, API. Located at `/media/heathen-admin/RAID/Development/Projects/portfolio/00-ACTIVE/social-cove/engine/`.

**Portal** (Electron + React, Neo-Noir Glass): Viewer/controller connecting to engine API over localhost HTTP. Located at `/media/heathen-admin/RAID/Development/Projects/portfolio/00-ACTIVE/social-cove/portal/`.

Directory root: `/media/heathen-admin/RAID/Development/Projects/portfolio/00-ACTIVE/social-cove/`

### 0.1 Top-Level Directory Layout

```
social-cove/
  CLAUDE.md
  README.md
  IMPLEMENT.md
  engine/                     # Python FastAPI daemon
    pyproject.toml
    social_cove/              # Python package
      __init__.py
      main.py                 # FastAPI app + uvicorn entrypoint
      config.py               # Pydantic settings, paths, env loading
      db/
        __init__.py
        schema.py             # SQLite schema (atoms, collections, voice, engagement, config)
        migrations.py         # Additive migration runner
        connection.py         # WAL-mode connection factory
      models/
        __init__.py
        atom.py               # Atom dataclass + enum types
        collection.py         # Collection dataclass + arc types
        voice.py              # EditorialVoice + SurfaceStyle
        engagement.py         # EngagementSignal
      pipeline/
        __init__.py
        segmenter.py          # Stage 1: sliding-window topic detection
        extractor.py          # Stage 2: multi-signal candidate extraction
        deduplicator.py       # Stage 3: ChromaDB dedup + merge
        sensitivity.py        # Stage 4: sensitivity classification
        collector.py          # Stage 5: collection building
        ripeness.py           # Stage 6: ripeness scoring
        drafter.py            # Stage 7: template-driven draft generation
        engagement_scraper.py # Stage 8: engagement collection (deferred)
      detectors/
        __init__.py
        protocol.py           # SignalDetector protocol
        ner_density.py        # spaCy NER density detector
        decision_signal.py    # regex decision detector
        quantitative.py       # quantitative claim detector
        opinion_signal.py     # opinion signal detector
      embeddings/
        __init__.py
        store.py              # ChromaDB wrapper (init, query, upsert, delete)
        encoder.py            # sentence-transformers MiniLM wrapper
      graph/
        __init__.py
        concept_graph.py      # NetworkX graph + WAL + checkpoint
      loop/
        __init__.py
        scheduler.py          # 5-minute cycle, time-sliced priority scheduler
        tasks.py              # Task definitions (ingest, collect, draft, maintain)
      ingest/
        __init__.py
        session_parser.py     # Claude session markdown parser
        jsonl_parser.py       # Raw JSONL session parser
        github_parser.py      # GitHub repo parser (commits, PRs, READMEs)
        file_watcher.py       # inotify-based source watcher
      llm/
        __init__.py
        client.py             # Ollama client wrapper with fallback
        templates.py          # Draft templates registry
      api/
        __init__.py
        routes.py             # FastAPI route definitions
        schemas.py            # Pydantic request/response models
    tests/
      conftest.py
      test_segmenter.py
      test_extractor.py
      test_deduplicator.py
      test_sensitivity.py
      test_collector.py
      test_ripeness.py
      test_ingest_session.py
      test_api.py
      test_loop.py
      fixtures/
        sample_session.md
        sample_atoms.json
    social-cove.service       # systemd unit file
  portal/                     # Electron + React app
    package.json
    electron-vite.config.ts
    electron-builder.yml
    tsconfig.json
    tsconfig.node.json
    tsconfig.web.json
    src/
      main/
        index.ts
        window.ts
        ipc/
          index.ts
          handlers.ts
      preload/
        index.ts
      renderer/
        index.html
        src/
          main.tsx
          App.tsx
          styles/
            tokens.css        # Neo-Noir Glass tokens (copy from NEXXUS)
            global.css
          stores/
            engine.ts         # Zustand store: engine connection + data
            ui.ts             # Zustand store: UI state
          lib/
            api-client.ts     # HTTP client for engine API
            ipc.ts            # preload bridge typed wrapper
          components/
            shell/
              TitleBar.tsx
              StatusBar.tsx
              AboutModal.tsx
              Layout.tsx
            treemap/
              Treemap.tsx     # D3 treemap visualization
              TreemapNode.tsx
            collections/
              CollectionList.tsx
              CollectionCard.tsx
              CollectionDetail.tsx
            drafts/
              DraftReview.tsx
              DraftEditor.tsx
              InjectionFlow.tsx
            profile/
              BuilderProfile.tsx
              ExpertiseSparkline.tsx
            ui/
              Button.tsx
              Modal.tsx
              Spinner.tsx
              Badge.tsx
```

### 0.2 Key Constraints Discovered

1. **GPU VRAM Budget**: RTX 3090 has 24GB. Currently ~2.3GB used (Ollama idle). MiniLM loads on CUDA (~91MB fp32). spaCy en_core_web_sm is CPU-only (~50MB). The LLM for draft generation needs to share VRAM. A qwen3:8b (5.2GB) is the safe choice; leaves ~16GB free. We must NOT load the LLM permanently -- load on demand for draft generation, unload after.

2. **Ollama Already Running**: Ollama is installed and serving on localhost:11434 with many models available. The engine should use Ollama's API for draft generation, not load models directly via HuggingFace. This avoids VRAM contention entirely -- Ollama manages its own model loading/unloading.

3. **spaCy Model**: Only `en_core_web_sm` is installed. The spec calls for NER density detection. `en_core_web_sm` works but has lower accuracy than `en_core_web_trf` (transformer). Start with `sm`, upgrade later. The download command is `python -m spacy download en_core_web_trf` but this pulls a ~500MB transformer model that needs GPU memory. Defer to Phase 2.

4. **Knowledge DB**: 887 documents already indexed with FTS5. The engine should read from this DB as a source, NOT write to it. Social Cove gets its own SQLite database.

5. **Session Format**: Claude sessions are markdown with `## User` / `## Assistant` headers, timestamps, tool call logs. The JSONL format has `type` (user/assistant/queue-operation/last-prompt), `content`, `timestamp`, `sessionId`.

6. **Post Queue Integration**: The `postq` script writes to a simple markdown checklist. Social Cove's approved drafts should append to this same file, maintaining compatibility with x-autopilot.

7. **nomic-embed-text already in Ollama**: There is a `nomic-embed-text:latest` (0.3GB) model in Ollama. However, the spec calls for sentence-transformers MiniLM (384-dim) which is already installed and working on CUDA. Use MiniLM directly -- it is faster (no HTTP round-trip) and the 384-dim embeddings are the spec's canonical choice.

---

### PHASE 1: Foundation (Engine Core + Minimal Pipeline)

**Goal**: Ingest Claude sessions from the knowledge DB, extract atoms, store in SQLite + ChromaDB, verify with CLI queries. No portal, no loop, no drafts. Pure data pipeline proving extraction quality.

**Estimated effort**: 2 sub-agent sessions

#### 1A: Data Layer (sub-agent 1)

**Files to create:**

`engine/pyproject.toml` -- Python project config:
```toml
[project]
name = "social-cove"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    "fastapi>=0.136.0",
    "uvicorn>=0.48.0",
    "sentence-transformers>=5.5.0",
    "chromadb>=1.5.0",
    "networkx>=3.6.0",
    "spacy>=3.8.0",
    "hdbscan>=0.8.0",
    "pydantic>=2.0",
    "pydantic-settings>=2.0",
]
[project.optional-dependencies]
dev = ["pytest>=8.0", "pytest-cov>=5.0", "ruff>=0.11.0", "mypy>=1.15", "httpx>=0.28"]
[tool.ruff]
target-version = "py312"
line-length = 120
[tool.ruff.lint]
select = ["E", "F", "W", "I", "UP", "B", "SIM"]
ignore = ["E501", "E402", "SIM108", "SIM102", "SIM105"]
[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["."]
```

`engine/social_cove/config.py`:
```python
# Key settings:
class Settings(BaseSettings):
    db_path: Path  # default: <project_root>/data/social_cove.db
    chroma_path: Path  # default: <project_root>/data/chroma/
    graph_path: Path  # default: <project_root>/data/concept_graph.graphml
    graph_wal_path: Path  # default: <project_root>/data/concept_graph.wal
    knowledge_db_path: Path  # default: ~/.claude/knowledge/db/knowledge.db
    ollama_base_url: str  # default: http://localhost:11434
    ollama_model: str  # default: qwen3:8b
    embedding_model: str  # default: all-MiniLM-L6-v2
    embedding_device: str  # default: cuda
    employer_names: list[str]  # default: [] -- for sensitivity classification
    cycle_interval_seconds: int  # default: 300
    post_queue_path: Path  # default: the existing post-queue.md path
```

`engine/social_cove/db/schema.py` -- SQLite schema:
```sql
-- Core tables
CREATE TABLE atoms (
    id TEXT PRIMARY KEY,          -- uuid
    content TEXT NOT NULL,
    atom_type TEXT NOT NULL,      -- TECHNIQUE|DECISION|METRIC|OPINION|FRUSTRATION|BREAKTHROUGH|COMBINATION
    source_ref_json TEXT NOT NULL, -- JSON: {file, line_start, line_end, timestamp, repo}
    source_visibility TEXT NOT NULL, -- PUBLIC_REPO|PRIVATE_REPO|SESSION_LOG|PERSONAL_NOTES
    content_exportable INTEGER NOT NULL DEFAULT 0,
    sensitivity TEXT NOT NULL DEFAULT 'CAUTION', -- PUBLIC|CAUTION|BLOCKED
    confidence REAL NOT NULL DEFAULT 0.5,
    novelty REAL NOT NULL DEFAULT 0.5,
    specificity REAL NOT NULL DEFAULT 0.5,
    recurrence_count INTEGER NOT NULL DEFAULT 1,
    author TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE atom_sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    atom_id TEXT NOT NULL REFERENCES atoms(id),
    source_type TEXT NOT NULL,    -- knowledge_db|jsonl|github|manual
    source_id TEXT NOT NULL,      -- knowledge.id or filepath
    ingested_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(atom_id, source_id)
);

CREATE TABLE collections (
    id TEXT PRIMARY KEY,
    title TEXT,
    arc_type TEXT NOT NULL,       -- FLASH|STANDARD|SAGA
    source_boundary TEXT NOT NULL, -- exportable|internal
    ripeness_score REAL NOT NULL DEFAULT 0.0,
    resonance_score REAL NOT NULL DEFAULT 0.0,
    centroid_json TEXT,           -- JSON array of embedding centroid
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE collection_atoms (
    collection_id TEXT NOT NULL REFERENCES collections(id),
    atom_id TEXT NOT NULL REFERENCES atoms(id),
    added_at TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (collection_id, atom_id)
);

CREATE TABLE drafts (
    id TEXT PRIMARY KEY,
    collection_id TEXT NOT NULL REFERENCES collections(id),
    version INTEGER NOT NULL DEFAULT 1,
    content TEXT NOT NULL,
    template_id TEXT,
    platform TEXT,                -- x|linkedin|instagram|generic
    status TEXT NOT NULL DEFAULT 'draft', -- draft|approved|posted|killed
    injection_notes TEXT,         -- JSON array of injection diffs
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE voice_editorial (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    amplified_types_json TEXT NOT NULL DEFAULT '{}',
    suppressed_types_json TEXT NOT NULL DEFAULT '{}',
    sharpening_rate REAL NOT NULL DEFAULT 0.5,
    context_addition_rate REAL NOT NULL DEFAULT 0.5,
    cross_cluster_merges_json TEXT NOT NULL DEFAULT '[]',
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE voice_surface (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    avg_sentence_length REAL NOT NULL DEFAULT 15.0,
    contraction_rate REAL NOT NULL DEFAULT 0.5,
    forbidden_phrases_json TEXT NOT NULL DEFAULT '[]',
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE ingestion_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_type TEXT NOT NULL,
    source_id TEXT NOT NULL,
    status TEXT NOT NULL,         -- pending|processing|complete|error
    atoms_extracted INTEGER DEFAULT 0,
    error_message TEXT,
    started_at TEXT NOT NULL DEFAULT (datetime('now')),
    completed_at TEXT
);

CREATE TABLE config (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- FTS for atom content search
CREATE VIRTUAL TABLE atoms_fts USING fts5(
    content,
    atom_type,
    content='atoms',
    content_rowid='rowid',
    tokenize='porter unicode61'
);

-- Triggers to keep FTS in sync
CREATE TRIGGER atoms_ai AFTER INSERT ON atoms BEGIN
    INSERT INTO atoms_fts(rowid, content, atom_type) VALUES (new.rowid, new.content, new.atom_type);
END;
CREATE TRIGGER atoms_ad AFTER DELETE ON atoms BEGIN
    INSERT INTO atoms_fts(atoms_fts, rowid, content, atom_type) VALUES ('delete', old.rowid, old.content, old.atom_type);
END;
CREATE TRIGGER atoms_au AFTER UPDATE ON atoms BEGIN
    INSERT INTO atoms_fts(atoms_fts, rowid, content, atom_type) VALUES ('delete', old.rowid, old.content, old.atom_type);
    INSERT INTO atoms_fts(rowid, content, atom_type) VALUES (new.rowid, new.content, new.atom_type);
END;
```

`engine/social_cove/db/connection.py`:
```python
def get_connection(db_path: Path) -> sqlite3.Connection:
    """WAL-mode connection with foreign keys. Pattern from x-autopilot/lib/db_helpers.py."""
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA busy_timeout=5000")
    return conn

def init_db(db_path: Path) -> None:
    """Create tables if not exist, run additive migrations."""
```

`engine/social_cove/models/atom.py`:
```python
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

class AtomType(str, Enum):
    TECHNIQUE = "TECHNIQUE"
    DECISION = "DECISION"
    METRIC = "METRIC"
    OPINION = "OPINION"
    FRUSTRATION = "FRUSTRATION"
    BREAKTHROUGH = "BREAKTHROUGH"
    COMBINATION = "COMBINATION"

class Sensitivity(str, Enum):
    PUBLIC = "PUBLIC"
    CAUTION = "CAUTION"
    BLOCKED = "BLOCKED"

class SourceVisibility(str, Enum):
    PUBLIC_REPO = "PUBLIC_REPO"
    PRIVATE_REPO = "PRIVATE_REPO"
    SESSION_LOG = "SESSION_LOG"
    PERSONAL_NOTES = "PERSONAL_NOTES"

@dataclass
class SourceRef:
    file: str
    line_start: int | None = None
    line_end: int | None = None
    timestamp: str | None = None
    repo: str | None = None

@dataclass
class Atom:
    id: str
    content: str
    atom_type: AtomType
    embedding: list[float] | None = None  # 384-dim, None until embedded
    source_ref: SourceRef = field(default_factory=lambda: SourceRef(file="unknown"))
    source_visibility: SourceVisibility = SourceVisibility.SESSION_LOG
    content_exportable: bool = False
    sensitivity: Sensitivity = Sensitivity.CAUTION
    confidence: float = 0.5
    novelty: float = 0.5
    specificity: float = 0.5
    recurrence_count: int = 1
    author: str | None = None
```

`engine/social_cove/embeddings/encoder.py`:
```python
class EmbeddingEncoder:
    """Lazy-loaded MiniLM encoder. Singleton pattern -- loaded once, reused."""
    _instance: 'EmbeddingEncoder | None' = None
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2", device: str = "cuda"):
        from sentence_transformers import SentenceTransformer
        self.model = SentenceTransformer(model_name, device=device)
        self.dim = self.model.get_sentence_embedding_dimension()  # 384
    
    @classmethod
    def get(cls, model_name: str = "all-MiniLM-L6-v2", device: str = "cuda") -> 'EmbeddingEncoder':
        if cls._instance is None:
            cls._instance = cls(model_name, device)
        return cls._instance
    
    def encode(self, texts: list[str]) -> list[list[float]]:
        """Batch encode. Returns list of 384-dim vectors."""
        embeddings = self.model.encode(texts, convert_to_numpy=True, show_progress_bar=False)
        return embeddings.tolist()
    
    def encode_single(self, text: str) -> list[float]:
        return self.encode([text])[0]
```

`engine/social_cove/embeddings/store.py`:
```python
class VectorStore:
    """ChromaDB wrapper for atom embeddings."""
    
    def __init__(self, persist_path: Path, collection_name: str = "atoms"):
        import chromadb
        self.client = chromadb.PersistentClient(path=str(persist_path))
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"}
        )
    
    def upsert(self, ids: list[str], embeddings: list[list[float]], metadatas: list[dict] | None = None) -> None:
        self.collection.upsert(ids=ids, embeddings=embeddings, metadatas=metadatas)
    
    def query_nearest(self, embedding: list[float], n: int = 10, distance_threshold: float = 0.15) -> list[dict]:
        """Query for nearest neighbors within cosine distance threshold."""
        results = self.collection.query(query_embeddings=[embedding], n_results=n)
        # Filter by distance threshold (ChromaDB returns cosine distance, lower = more similar)
        hits = []
        for i, dist in enumerate(results['distances'][0]):
            if dist <= distance_threshold:
                hits.append({
                    'id': results['ids'][0][i],
                    'distance': dist,
                    'metadata': results['metadatas'][0][i] if results['metadatas'] else {}
                })
        return hits
    
    def count(self) -> int:
        return self.collection.count()
```

**Verification for 1A:**
```bash
cd engine && python -c "
from social_cove.db.connection import init_db, get_connection
from social_cove.models.atom import Atom, AtomType, Sensitivity
from social_cove.embeddings.encoder import EmbeddingEncoder
from social_cove.embeddings.store import VectorStore
from pathlib import Path
import tempfile, os

# Test DB init
with tempfile.TemporaryDirectory() as tmp:
    db_path = Path(tmp) / 'test.db'
    init_db(db_path)
    conn = get_connection(db_path)
    tables = [r[0] for r in conn.execute(\"SELECT name FROM sqlite_master WHERE type='table'\").fetchall()]
    assert 'atoms' in tables
    assert 'collections' in tables
    assert 'drafts' in tables
    print(f'DB tables: {tables}')

# Test encoder
enc = EmbeddingEncoder.get()
vec = enc.encode_single('We switched from Postgres to ClickHouse for analytics')
assert len(vec) == 384
print(f'Embedding dim: {len(vec)}')

# Test vector store
with tempfile.TemporaryDirectory() as tmp:
    store = VectorStore(Path(tmp))
    store.upsert(['test1'], [vec])
    assert store.count() == 1
    hits = store.query_nearest(vec, n=1)
    assert len(hits) == 1 and hits[0]['id'] == 'test1'
    print(f'Vector store: {store.count()} docs, nearest match: {hits[0][\"id\"]}')

print('Phase 1A PASS')
"
```

#### 1B: Ingestion + Extraction Pipeline (sub-agent 2)

**Files to create:**

`engine/social_cove/ingest/session_parser.py`:
```python
class SessionParser:
    """Parse Claude session markdown from knowledge DB into text chunks."""
    
    def parse(self, content: str, source_id: str) -> list[TextChunk]:
        """
        Parse session markdown into chunks.
        Session format:
          # Session: <uuid>
          **Started:** <timestamp>
          ## User *<timestamp>*
          <content>
          ## Assistant *<timestamp>*
          <content>
          > Called Bash: `<command>`
        
        Returns list of TextChunk(text, role, timestamp, source_id, line_start, line_end)
        
        Key decisions:
        - Keep User messages (these contain the developer's intent and decisions)
        - Keep Assistant messages that contain technical analysis (not tool calls)
        - Strip tool call output (> Called Bash: ...) -- noise for atom extraction
        - Merge consecutive same-role messages
        """
```

Algorithm for session parsing:
1. Split on `## User` and `## Assistant` headers
2. For each block, extract timestamp from `*<timestamp>*` pattern
3. Strip lines starting with `> Called` (tool invocations)
4. Strip `[Request interrupted by user]` markers
5. Discard blocks shorter than 20 characters
6. Return `TextChunk` objects with metadata

`engine/social_cove/pipeline/segmenter.py`:
```python
class Segmenter:
    """Stage 1: Sliding-window topic detection via embedding cosine distance."""
    
    def __init__(self, encoder: EmbeddingEncoder, shift_threshold: float = 0.45):
        self.encoder = encoder
        self.shift_threshold = shift_threshold
    
    def segment(self, chunks: list[TextChunk]) -> list[Segment]:
        """
        Split text chunks into semantic segments using sliding 3-sentence windows.
        
        Algorithm:
        1. For each chunk, split into sentences (spaCy sentencizer)
        2. Create overlapping 3-sentence windows
        3. Embed each window
        4. Compute cosine similarity between consecutive windows
        5. Where similarity drops below shift_threshold, insert segment boundary
        6. Classify each segment: TECHNICAL, NARRATIVE, META, NOISE
        7. Drop NOISE segments
        
        Classification heuristic (regex bootstrap):
        - TECHNICAL: contains code tokens, tool names, error messages, CLI commands
        - NARRATIVE: contains decision language, opinion markers, experience signals
        - META: contains session management language ("let me", "I'll", "here's what")
        - NOISE: very short, or purely conversational filler
        """
```

`engine/social_cove/detectors/protocol.py`:
```python
from typing import Protocol, runtime_checkable

@runtime_checkable
class SignalDetector(Protocol):
    """All detectors implement this. Regex ships day one; learned classifiers hot-swap."""
    name: str
    weight: float  # fixed across implementations
    
    def score(self, text: str) -> float:
        """Return 0-1 signal score for the given text."""
        ...
```

`engine/social_cove/detectors/ner_density.py`:
```python
class NERDensityDetector:
    """NER density: spaCy entity count / token count. Weight: 0.25."""
    name = "ner_density"
    weight = 0.25
    
    def __init__(self):
        import spacy
        self.nlp = spacy.load("en_core_web_sm")
    
    def score(self, text: str) -> float:
        doc = self.nlp(text)
        if len(doc) == 0:
            return 0.0
        density = len(doc.ents) / len(doc)
        # Normalize: typical session text has 0.05-0.30 NER density
        # Cap at 1.0, scale so 0.20+ = 1.0
        return min(1.0, density / 0.20)
```

`engine/social_cove/detectors/decision_signal.py`:
```python
class DecisionSignalDetector:
    """Regex bootstrap for decision language. Weight: 0.30."""
    name = "decision_signal"
    weight = 0.30
    
    PATTERNS = [
        r'\b(because|since)\b.*\b(switch|chang|replac|chose|picked|went with|opted)',
        r'\b(instead of|rather than|over)\b',
        r'\b(switched to|migrated to|moved to|replaced .+ with)\b',
        r'\b(decided to|chose to|went with)\b',
        r'\b(tradeoff|trade-off|compromise|constraint)\b',
        r'\b(pros? and cons?|advantage|disadvantage|downside|upside)\b',
    ]
    
    def score(self, text: str) -> float:
        text_lower = text.lower()
        matches = sum(1 for p in self.PATTERNS if re.search(p, text_lower))
        return min(1.0, matches / 2.0)  # 2+ pattern matches = 1.0
```

`engine/social_cove/detectors/quantitative.py`:
```python
class QuantitativeClaimDetector:
    """Percentages, comparisons, before/after framing. Weight: 0.25."""
    name = "quantitative"
    weight = 0.25
    
    PATTERNS = [
        r'\b\d+(\.\d+)?%',                        # percentages
        r'\b\d+x\b',                               # multipliers
        r'\b(faster|slower|larger|smaller|better|worse) (than|by)\b',
        r'\b(before|after).*\b(before|after)\b',   # before/after framing
        r'\b(from \d+.* to \d+)',                   # from X to Y
        r'\b(reduced|increased|improved|decreased) by\b',
        r'\b\d+ (seconds?|minutes?|hours?|ms|milliseconds?)\b',
    ]
```

`engine/social_cove/detectors/opinion_signal.py`:
```python
class OpinionSignalDetector:
    """Opinion markers: should/never/always/better/worse. Weight: 0.20."""
    name = "opinion_signal"
    weight = 0.20
    
    PATTERNS = [
        r'\b(should|shouldn\'t|must|never|always)\b',
        r'\b(better|worse|best|worst|terrible|excellent|amazing|awful)\b',
        r'\b(recommend|avoid|prefer|hate|love)\b',
        r'\b(overrated|underrated|overengineered|over-engineered)\b',
        r'\b(hot take|unpopular opinion|controversial)\b',
        r'\bI (think|believe|feel|suspect)\b',
    ]
```

`engine/social_cove/pipeline/extractor.py`:
```python
class AtomExtractor:
    """Stage 2: Multi-signal candidate extraction."""
    
    def __init__(self, detectors: list[SignalDetector] | None = None, threshold: float = 0.30):
        self.detectors = detectors or [
            NERDensityDetector(),
            DecisionSignalDetector(),
            QuantitativeClaimDetector(),
            OpinionSignalDetector(),
        ]
        self.threshold = threshold
    
    def extract(self, segments: list[Segment]) -> list[AtomCandidate]:
        """
        For each TECHNICAL or NARRATIVE segment:
        1. Compute composite specificity score from all detectors
        2. If composite >= threshold, create AtomCandidate
        3. Classify atom_type based on which detectors scored highest
        4. Return candidates with scores
        """
        candidates = []
        for seg in segments:
            if seg.classification not in ('TECHNICAL', 'NARRATIVE'):
                continue
            
            scores = {}
            composite = 0.0
            for detector in self.detectors:
                s = detector.score(seg.text)
                scores[detector.name] = s
                composite += s * detector.weight
            
            if composite >= self.threshold:
                atom_type = self._classify_type(scores, seg.text)
                candidates.append(AtomCandidate(
                    content=seg.text,
                    atom_type=atom_type,
                    specificity=composite,
                    signal_scores=scores,
                    source_segment=seg,
                ))
        return candidates
    
    def _classify_type(self, scores: dict, text: str) -> AtomType:
        """Heuristic type classification based on dominant signal."""
        # Decision signal dominant -> DECISION
        # Quantitative dominant -> METRIC
        # Opinion dominant -> OPINION
        # NER dominant + technical context -> TECHNIQUE
        # Frustration markers -> FRUSTRATION
        # Strong positive + novelty -> BREAKTHROUGH
```

`engine/social_cove/pipeline/deduplicator.py`:
```python
class Deduplicator:
    """Stage 3: ChromaDB dedup + merge."""
    
    def __init__(self, store: VectorStore, encoder: EmbeddingEncoder, distance_threshold: float = 0.15):
        self.store = store
        self.encoder = encoder
        self.distance_threshold = distance_threshold
    
    def deduplicate(self, candidates: list[AtomCandidate], db_conn: sqlite3.Connection) -> list[Atom]:
        """
        For each candidate:
        1. Encode text -> 384-dim embedding
        2. Query ChromaDB for neighbors within cosine distance 0.15
        3. If match found:
           a. Increment existing atom's recurrence_count in SQLite
           b. Append new source_ref to atom_sources
           c. Skip insertion
        4. If no match:
           a. Create new Atom with uuid
           b. Insert into SQLite
           c. Upsert into ChromaDB
        5. Return list of new atoms (not duplicates)
        """
```

`engine/social_cove/pipeline/sensitivity.py`:
```python
class SensitivityClassifier:
    """Stage 4: Automatic sensitivity classification."""
    
    SECRET_PATTERNS = [
        r'(?i)(api[_-]?key|secret[_-]?key|access[_-]?token|password|auth[_-]?token)\s*[=:]\s*\S+',
        r'(?i)(sk-|pk-|ghp_|gho_|github_pat_)\S{20,}',
        r'-----BEGIN (RSA |EC )?PRIVATE KEY-----',
        r'(?i)bearer\s+[A-Za-z0-9\-._~+/]+=*',
    ]
    
    def __init__(self, employer_names: list[str] | None = None):
        self.employer_names = [n.lower() for n in (employer_names or [])]
    
    def classify(self, atom: Atom) -> Sensitivity:
        text = atom.content.lower()
        
        # BLOCKED: secrets/credentials
        for pattern in self.SECRET_PATTERNS:
            if re.search(pattern, atom.content):
                return Sensitivity.BLOCKED
        
        # CAUTION: employer references
        for name in self.employer_names:
            if name in text:
                return Sensitivity.CAUTION
        
        # CAUTION: third-party names (any ORG entity from spaCy)
        doc = self.nlp(atom.content)
        for ent in doc.ents:
            if ent.label_ in ('ORG', 'PERSON'):
                return Sensitivity.CAUTION
        
        # PUBLIC: everything else
        return Sensitivity.PUBLIC
```

**Verification for 1B:**
```bash
cd engine && python -c "
from social_cove.ingest.session_parser import SessionParser
from social_cove.pipeline.segmenter import Segmenter
from social_cove.pipeline.extractor import AtomExtractor
from social_cove.pipeline.deduplicator import Deduplicator
from social_cove.pipeline.sensitivity import SensitivityClassifier
from social_cove.embeddings.encoder import EmbeddingEncoder
from social_cove.embeddings.store import VectorStore
from social_cove.db.connection import init_db, get_connection
import sqlite3, tempfile
from pathlib import Path

# Load a real session from knowledge DB
kdb = sqlite3.connect(str(Path.home() / '.claude/knowledge/db/knowledge.db'))
row = kdb.execute('SELECT content FROM knowledge WHERE source_type=\"session\" AND LENGTH(content) BETWEEN 5000 AND 20000 ORDER BY RANDOM() LIMIT 1').fetchone()
kdb.close()

# Parse
parser = SessionParser()
chunks = parser.parse(row[0], 'test-session')
print(f'Parsed {len(chunks)} chunks')

# Segment
enc = EmbeddingEncoder.get()
seg = Segmenter(enc)
segments = seg.segment(chunks)
print(f'Segmented into {len(segments)} segments: {[s.classification for s in segments]}')

# Extract
ext = AtomExtractor()
candidates = ext.extract(segments)
print(f'Extracted {len(candidates)} atom candidates')
for c in candidates[:3]:
    print(f'  [{c.atom_type}] {c.content[:80]}... (specificity={c.specificity:.3f})')

# Dedup + store
with tempfile.TemporaryDirectory() as tmp:
    db_path = Path(tmp) / 'test.db'
    init_db(db_path)
    conn = get_connection(db_path)
    store = VectorStore(Path(tmp) / 'chroma')
    dedup = Deduplicator(store, enc)
    new_atoms = dedup.deduplicate(candidates, conn)
    print(f'New atoms after dedup: {len(new_atoms)} (from {len(candidates)} candidates)')
    print(f'ChromaDB count: {store.count()}')

    # Sensitivity
    sc = SensitivityClassifier()
    for atom in new_atoms[:3]:
        s = sc.classify(atom)
        print(f'  Sensitivity: {s.value} -- {atom.content[:60]}...')

print('Phase 1B PASS')
"
```

Also run the pipeline against 10 random sessions to check extraction rates:
```bash
cd engine && python -c "
# Batch test: 10 random sessions, report extraction stats
import sqlite3
from pathlib import Path
from social_cove.ingest.session_parser import SessionParser
from social_cove.pipeline.segmenter import Segmenter
from social_cove.pipeline.extractor import AtomExtractor
from social_cove.embeddings.encoder import EmbeddingEncoder

kdb = sqlite3.connect(str(Path.home() / '.claude/knowledge/db/knowledge.db'))
rows = kdb.execute('SELECT id, content, LENGTH(content) as len FROM knowledge WHERE source_type=\"session\" AND LENGTH(content) > 2000 ORDER BY RANDOM() LIMIT 10').fetchall()
kdb.close()

parser = SessionParser()
enc = EmbeddingEncoder.get()
seg = Segmenter(enc)
ext = AtomExtractor()

total_chunks, total_segments, total_candidates = 0, 0, 0
for row in rows:
    chunks = parser.parse(row[1], str(row[0]))
    segments = seg.segment(chunks)
    candidates = ext.extract(segments)
    total_chunks += len(chunks)
    total_segments += len(segments)
    total_candidates += len(candidates)
    print(f'Session {row[0]} ({row[2]} chars): {len(chunks)} chunks -> {len(segments)} segments -> {len(candidates)} atoms')

print(f'\\nTotals: {total_chunks} chunks -> {total_segments} segments -> {total_candidates} atoms')
print(f'Extraction rate: {total_candidates/max(total_segments,1):.1%} of segments become atoms')
"
```

---

### PHASE 2: Graph + Collections + API

**Goal**: Build the concept graph, implement collection clustering, add ripeness scoring, expose everything via FastAPI. At the end of this phase, `curl localhost:8420/api/atoms` returns real data.

**Estimated effort**: 2 sub-agent sessions

#### 2A: Concept Graph + Collection Building (sub-agent 3)

`engine/social_cove/graph/concept_graph.py`:
```python
class ConceptGraph:
    """NetworkX graph with WAL for crash safety. Checkpoints every 5 minutes."""
    
    def __init__(self, graph_path: Path, wal_path: Path):
        self.graph_path = graph_path
        self.wal_path = wal_path
        self.G = self._load_or_create()
        self._wal_fd = None
    
    def _load_or_create(self) -> nx.Graph:
        """Load from GraphML, then replay WAL entries after last checkpoint."""
        if self.graph_path.exists():
            G = nx.read_graphml(str(self.graph_path))
            self._replay_wal(G)
            return G
        return nx.Graph()
    
    def add_atom(self, atom: Atom) -> None:
        """Add atom as node. Write to WAL first."""
        entry = {"op": "add_node", "id": atom.id, "type": atom.atom_type.value, "ts": datetime.now(UTC).isoformat()}
        self._wal_write(entry)
        self.G.add_node(atom.id, atom_type=atom.atom_type.value, created=atom.source_ref.timestamp)
    
    def add_edge(self, atom_id_1: str, atom_id_2: str, weight: float, edge_type: str = "cosine") -> None:
        """Add weighted edge between atoms. Types: cosine, temporal, user_merged."""
        entry = {"op": "add_edge", "a": atom_id_1, "b": atom_id_2, "w": weight, "t": edge_type}
        self._wal_write(entry)
        if self.G.has_edge(atom_id_1, atom_id_2):
            self.G[atom_id_1][atom_id_2]['weight'] = max(self.G[atom_id_1][atom_id_2]['weight'], weight)
        else:
            self.G.add_edge(atom_id_1, atom_id_2, weight=weight, edge_type=edge_type)
    
    def checkpoint(self) -> None:
        """Write GraphML, truncate WAL."""
        nx.write_graphml(self.G, str(self.graph_path))
        self.wal_path.write_text("")  # truncate
    
    def _wal_write(self, entry: dict) -> None:
        """Append JSON line to WAL. flush() before in-memory mutation."""
        with open(self.wal_path, 'a') as f:
            f.write(json.dumps(entry) + '\n')
            f.flush()
            os.fsync(f.fileno())
    
    def get_neighbors(self, atom_id: str, min_weight: float = 0.3) -> list[tuple[str, float]]:
        """Return neighbors with edge weight >= min_weight."""
    
    def get_clusters(self, min_size: int = 3) -> list[set[str]]:
        """Community detection for collection building. Uses Louvain or label propagation."""
```

`engine/social_cove/pipeline/collector.py`:
```python
class CollectionBuilder:
    """Stage 5: Build collections from atom clusters."""
    
    def __init__(self, graph: ConceptGraph, store: VectorStore, db_conn: sqlite3.Connection):
        self.graph = graph
        self.store = store
        self.conn = db_conn
    
    def build_collections(self) -> list[Collection]:
        """
        Algorithm:
        1. Partition atoms by source_visibility boundary:
           - exportable: PUBLIC_REPO + PERSONAL_NOTES
           - internal: PRIVATE_REPO + SESSION_LOG
        2. Within each partition, detect communities in the concept graph
           (networkx.community.louvain_communities, resolution=1.0)
        3. For each community with >= 3 atoms:
           a. Compute centroid embedding (mean of atom embeddings from ChromaDB)
           b. Compute temporal span (earliest - latest atom timestamp)
           c. Classify arc_type:
              - FLASH: span < 48 hours
              - SAGA: span > 14 days AND centroid cosine similarity > 0.72
              - STANDARD: everything else
           d. Check if this overlaps an existing collection (centroid cosine < 0.20)
              - If yes: merge atoms into existing collection, update metadata
              - If no: create new collection
        4. Return list of new/updated collections
        """
```

`engine/social_cove/pipeline/ripeness.py`:
```python
class RipenessScorer:
    """Stage 6: Composite ripeness scoring."""
    
    ARC_HALFLIVES = {
        ArcType.FLASH: 168,     # hours (7 days)
        ArcType.STANDARD: 336,  # hours (14 days)
        ArcType.SAGA: 1440,     # hours (60 days)
    }
    
    def score(self, collection: Collection, all_atoms: list[Atom]) -> float:
        """
        Composite score:
        - arc_completeness (0.35): does the collection have beginning/middle/end atoms?
          Proxy: diversity of atom_types (min 2 distinct types for 0.5, min 3 for 1.0)
        - atom_count_factor (0.20): log2(count)/log2(10), capped at 1.0
          (1 atom = 0.0, 3 atoms = 0.47, 10+ atoms = 1.0)
        - recency_boost (0.15): exponential decay based on most recent atom timestamp
          halflife varies by arc_type
        - source_diversity (0.15): distinct source files / total atoms, capped at 1.0
        - staleness_penalty (0.15): 1.0 - (hours_since_last_atom / staleness_window)
          clamped to [0, 1], staleness_window varies by arc_type
        """
    
    def compute_resonance(self, collection: Collection, all_atoms: list[Atom]) -> float:
        """
        Revisitation signal: how many distinct temporal gaps exist between atoms?
        - Single burst (all atoms within 1 hour): 0.2
        - Two distinct visits (gap > 24h): 0.6
        - Three+ distinct visits: 1.0
        """
```

**Verification for 2A:**
```bash
# After ingesting 10 sessions (from Phase 1B test), verify:
# 1. Concept graph has nodes and edges
# 2. Collections form from clusters
# 3. Ripeness scores are computed
# Expected: 3-8 collections from 10 sessions, ripeness 0.2-0.7 range
```

#### 2B: FastAPI Server + Processing Loop (sub-agent 4)

`engine/social_cove/api/schemas.py`:
```python
# Pydantic models for API request/response
class AtomResponse(BaseModel):
    id: str
    content: str
    atom_type: str
    sensitivity: str
    confidence: float
    novelty: float
    specificity: float
    recurrence_count: int
    created_at: str

class CollectionResponse(BaseModel):
    id: str
    title: str | None
    arc_type: str
    source_boundary: str
    ripeness_score: float
    resonance_score: float
    atom_count: int
    atoms: list[AtomResponse] | None = None  # included when detail=true

class DraftResponse(BaseModel):
    id: str
    collection_id: str
    version: int
    content: str
    template_id: str | None
    platform: str | None
    status: str
    created_at: str

class EngineStatusResponse(BaseModel):
    status: str  # running|paused|error
    last_cycle_at: str | None
    atoms_total: int
    atoms_today: int
    collections_total: int
    collections_approaching_ripeness: int
    cycle_interval_seconds: int

class IngestRequest(BaseModel):
    source_type: str  # knowledge_db|file|github
    source_path: str | None = None
    github_username: str | None = None
    github_repos: list[str] | None = None
```

`engine/social_cove/api/routes.py`:
```python
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Social Cove Engine", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# GET /api/status -- engine status
# GET /api/atoms -- list atoms (pagination, filters: type, sensitivity, date range)
# GET /api/atoms/{id} -- single atom with full detail
# GET /api/atoms/search?q= -- FTS5 search across atom content
# GET /api/collections -- list collections (filters: arc_type, boundary, ripeness range)
# GET /api/collections/{id} -- single collection with atoms
# GET /api/collections/{id}/drafts -- drafts for a collection
# POST /api/drafts/{id}/inject -- submit injection feedback
# POST /api/drafts/{id}/approve -- approve to post queue
# POST /api/drafts/{id}/kill -- kill a draft
# GET /api/drafts -- list all drafts (filters: status, collection_id)
# POST /api/ingest -- trigger manual ingestion
# GET /api/graph/stats -- graph topology stats (node count, edge count, density)
# GET /api/treemap -- treemap data (nested rectangles for D3)
# GET /api/profile -- builder profile data
# POST /api/config -- update engine config (employer names, etc)
# POST /api/loop/pause -- pause processing loop
# POST /api/loop/resume -- resume processing loop
```

`engine/social_cove/main.py`:
```python
"""
Social Cove Engine entrypoint.
Usage: python -m social_cove.main
Or: uvicorn social_cove.main:app --host 127.0.0.1 --port 8420
"""
import asyncio
from contextlib import asynccontextmanager
from social_cove.api.routes import app
from social_cove.loop.scheduler import ProcessingLoop
from social_cove.config import get_settings

@asynccontextmanager
async def lifespan(app):
    # Startup: init DB, load models, start processing loop
    settings = get_settings()
    init_db(settings.db_path)
    loop = ProcessingLoop(settings)
    task = asyncio.create_task(loop.run())
    app.state.loop = loop
    app.state.settings = settings
    yield
    # Shutdown: stop loop, checkpoint graph
    loop.stop()
    await task

app.router.lifespan_context = lifespan

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8420)
```

`engine/social_cove/loop/scheduler.py`:
```python
class ProcessingLoop:
    """5-minute cycle, time-sliced priority scheduler."""
    
    CYCLE_SECONDS = 300  # 5 minutes
    # Time allocation: 60% reactive, 25% generative, 15% maintenance
    REACTIVE_BUDGET = 0.60
    GENERATIVE_BUDGET = 0.25
    MAINTENANCE_BUDGET = 0.15
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.running = True
        self.last_cycle_at: datetime | None = None
    
    async def run(self) -> None:
        """Main loop. Runs until stop() is called."""
        while self.running:
            cycle_start = time.monotonic()
            cycle_budget = self.CYCLE_SECONDS
            
            # P0: Process injections (user feedback on drafts)
            await self._process_injections(budget=cycle_budget * 0.10)
            
            # P1: Ingest new sources (file watcher events, manual triggers)
            await self._process_ingestion(budget=cycle_budget * 0.50)
            
            # P2: Refresh collections (re-cluster, re-score ripeness)
            await self._refresh_collections(budget=cycle_budget * 0.15)
            
            # P3: Generate drafts for ripe collections
            await self._generate_drafts(budget=cycle_budget * 0.10)
            
            # P4-P6: Engagement scrape + graph maintenance + checkpoint
            await self._maintenance(budget=cycle_budget * 0.15)
            
            self.last_cycle_at = datetime.now(UTC)
            
            # Sleep remaining cycle time
            elapsed = time.monotonic() - cycle_start
            sleep_time = max(0, self.CYCLE_SECONDS - elapsed)
            await asyncio.sleep(sleep_time)
    
    def stop(self) -> None:
        self.running = False
```

`engine/social-cove.service`:
```ini
[Unit]
Description=Social Cove Engine
After=network.target

[Service]
Type=simple
User=heathen-admin
Group=heathen-admin
WorkingDirectory=/media/heathen-admin/RAID/Development/Projects/portfolio/00-ACTIVE/social-cove/engine
Environment="PATH=/home/heathen-admin/miniconda3/bin:/usr/local/bin:/usr/bin:/bin"
ExecStart=/home/heathen-admin/miniconda3/bin/python -m social_cove.main
Restart=on-failure
RestartSec=10
TimeoutStopSec=30
KillMode=mixed
KillSignal=SIGTERM
StandardOutput=journal
StandardError=journal
SyslogIdentifier=social-cove
NoNewPrivileges=true
PrivateTmp=true

[Install]
WantedBy=multi-user.target
```

**Verification for Phase 2:**
```bash
# Start the engine
cd engine && python -m social_cove.main &

# Wait for startup
sleep 5

# Test API endpoints
curl -s http://localhost:8420/api/status | python3 -m json.tool
curl -s http://localhost:8420/api/atoms | python3 -m json.tool
curl -s http://localhost:8420/api/collections | python3 -m json.tool
curl -s "http://localhost:8420/api/atoms/search?q=postgres+migration" | python3 -m json.tool

# Trigger manual ingestion of knowledge DB
curl -s -X POST http://localhost:8420/api/ingest -H 'Content-Type: application/json' \
  -d '{"source_type": "knowledge_db"}' | python3 -m json.tool

# Wait for processing cycle
sleep 310

# Check results
curl -s http://localhost:8420/api/status | python3 -m json.tool
# Expected: atoms_total > 0, collections_total > 0
```

---

### PHASE 3: Draft Generation + LLM Integration

**Goal**: Template-driven draft generation using Ollama. Approved drafts write to the post queue. Voice model seeds from A/B calibration.

**Estimated effort**: 1 sub-agent session

#### 3A: LLM Client + Templates + Drafter (sub-agent 5)

`engine/social_cove/llm/client.py`:
```python
class OllamaClient:
    """Ollama HTTP client with retry and fallback."""
    
    def __init__(self, base_url: str = "http://localhost:11434", model: str = "qwen3:8b"):
        self.base_url = base_url
        self.model = model
    
    async def generate(self, prompt: str, system: str = "", max_tokens: int = 2048, temperature: float = 0.7) -> str:
        """Generate text. Falls back gracefully if Ollama is unavailable."""
        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                resp = await client.post(f"{self.base_url}/api/generate", json={
                    "model": self.model,
                    "prompt": prompt,
                    "system": system,
                    "stream": False,
                    "options": {"num_predict": max_tokens, "temperature": temperature}
                })
                resp.raise_for_status()
                return resp.json()["response"]
        except (httpx.ConnectError, httpx.TimeoutException) as e:
            raise LLMUnavailableError(f"Ollama unavailable: {e}") from e
    
    async def is_available(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(f"{self.base_url}/api/tags")
                return resp.status_code == 200
        except:
            return False
```

`engine/social_cove/llm/templates.py`:
```python
@dataclass
class DraftTemplate:
    id: str
    name: str
    arc_types: list[ArcType]            # which arc types this template fits
    min_atoms: int
    max_atoms: int
    progression_pattern: str            # e.g. "problem-solution", "evolution", "comparison"
    structure: str                      # template structure with {slots}
    tone_directive: str

TEMPLATES = [
    DraftTemplate(
        id="problem_solution",
        name="Problem → Solution",
        arc_types=[ArcType.FLASH, ArcType.STANDARD],
        min_atoms=2, max_atoms=5,
        progression_pattern="problem-solution",
        structure="Hook: {problem_statement}\nBody: {solution_narrative}\nCloser: {takeaway}",
        tone_directive="Direct, specific. Name the actual tools/techniques. No hedging."
    ),
    DraftTemplate(
        id="evolution_arc",
        name="Evolution Arc",
        arc_types=[ArcType.STANDARD, ArcType.SAGA],
        min_atoms=3, max_atoms=8,
        progression_pattern="evolution",
        structure="Hook: {where_started}\nJourney: {key_changes}\nCurrent: {where_now}\nInsight: {what_learned}",
        tone_directive="Reflective but concrete. Each stage needs specific evidence."
    ),
    DraftTemplate(
        id="comparison",
        name="A vs B Comparison",
        arc_types=[ArcType.FLASH, ArcType.STANDARD],
        min_atoms=2, max_atoms=4,
        progression_pattern="comparison",
        structure="Hook: {framing_question}\nOption A: {option_a_evidence}\nOption B: {option_b_evidence}\nVerdict: {recommendation}",
        tone_directive="Balanced but opinionated. State your actual preference."
    ),
    DraftTemplate(
        id="metric_highlight",
        name="Metric / Result Spotlight",
        arc_types=[ArcType.FLASH],
        min_atoms=1, max_atoms=3,
        progression_pattern="metric",
        structure="Hook: {metric_statement}\nContext: {what_and_why}\nCloser: {implication}",
        tone_directive="Lead with the number. Provide enough context to be credible."
    ),
    DraftTemplate(
        id="frustration_to_fix",
        name="Frustration → Fix",
        arc_types=[ArcType.FLASH, ArcType.STANDARD],
        min_atoms=2, max_atoms=5,
        progression_pattern="frustration-fix",
        structure="Hook: {frustration_hook}\nContext: {what_broke}\nFix: {what_worked}\nLesson: {generalization}",
        tone_directive="Honest frustration, not whining. The fix is the payload."
    ),
    DraftTemplate(
        id="technique_spotlight",
        name="Technique Deep-Dive",
        arc_types=[ArcType.STANDARD, ArcType.SAGA],
        min_atoms=3, max_atoms=6,
        progression_pattern="technique",
        structure="Hook: {technique_name_and_claim}\nSetup: {when_to_use}\nDetails: {how_it_works}\nEvidence: {concrete_results}",
        tone_directive="Authoritative. Assume the reader is technical. Skip the basics."
    ),
    DraftTemplate(
        id="hot_take",
        name="Hot Take / Opinion",
        arc_types=[ArcType.FLASH],
        min_atoms=1, max_atoms=3,
        progression_pattern="opinion",
        structure="Hook: {provocative_claim}\nSupport: {evidence_from_experience}\nQualifier: {when_this_doesnt_apply}",
        tone_directive="Confident but not arrogant. The qualifier shows depth."
    ),
    DraftTemplate(
        id="saga_retrospective",
        name="Saga Retrospective",
        arc_types=[ArcType.SAGA],
        min_atoms=5, max_atoms=10,
        progression_pattern="retrospective",
        structure="Hook: {scope_statement}\nTimeline: {key_milestones}\nTurning Points: {pivots}\nOutcome: {current_state}\nWisdom: {transferable_lessons}",
        tone_directive="Long-form thread-worthy. Each milestone is specific and dated."
    ),
]

def select_template(collection: Collection, atoms: list[Atom]) -> DraftTemplate:
    """Deterministic template selection by (arc_type, atom progression pattern)."""
    # Filter templates matching arc_type
    candidates = [t for t in TEMPLATES if collection.arc_type in t.arc_types]
    # Filter by atom count
    candidates = [t for t in candidates if t.min_atoms <= len(atoms) <= t.max_atoms]
    # Score by progression pattern match
    # ... pattern detection logic ...
    # Return best match, or TEMPLATES[0] as fallback
```

`engine/social_cove/pipeline/drafter.py`:
```python
class DraftGenerator:
    """Stage 7: Template-driven draft generation."""
    
    def __init__(self, llm: OllamaClient, templates: list[DraftTemplate]):
        self.llm = llm
        self.templates = templates
    
    async def generate(self, collection: Collection, atoms: list[Atom], 
                       voice: EditorialVoice | None = None, 
                       style: SurfaceStyle | None = None) -> Draft:
        """
        Two-pass generation:
        1. Editorial voice pass: select and weight atoms
        2. Template fill: LLM fills template slots with selected atoms
        3. Surface style pass: adjust grammar, contractions, forbidden phrases
        """
        # Select template
        template = select_template(collection, atoms)
        
        # Build LLM prompt
        atom_texts = "\n".join([f"[{a.atom_type.value}] {a.content}" for a in atoms])
        
        system_prompt = f"""You are drafting a social media post for a developer. 
Use ONLY information from the provided atoms. Do not add claims not supported by the atoms.
Follow this structure exactly:
{template.structure}

Tone: {template.tone_directive}
{self._voice_directive(voice, style) if voice else ''}"""
        
        user_prompt = f"""Source atoms:
{atom_texts}

Write a post following the structure above. Keep it under 280 characters for X, 
or under 1000 characters for LinkedIn. Output only the post text."""
        
        content = await self.llm.generate(user_prompt, system=system_prompt)
        
        # Apply surface style
        if style:
            content = self._apply_surface_style(content, style)
        
        return Draft(
            id=str(uuid4()),
            collection_id=collection.id,
            version=1,
            content=content,
            template_id=template.id,
            platform="generic",
            status="draft",
        )
```

**Post queue integration** (in the draft approval handler):
```python
async def approve_draft(draft_id: str, db_conn, settings):
    """Approve draft -> append to post queue file."""
    draft = get_draft(db_conn, draft_id)
    draft.status = "approved"
    update_draft(db_conn, draft)
    
    # Append to postq format
    queue_path = settings.post_queue_path
    with open(queue_path, 'a') as f:
        today = date.today().isoformat()
        f.write(f"- [ ] {today} | {draft.content}\n")
```

**Verification for Phase 3:**
```bash
# 1. Test Ollama connectivity
curl -s http://localhost:11434/api/tags | python3 -c "import sys,json; print([m['name'] for m in json.loads(sys.stdin.read())['models'] if 'qwen3:8b' in m['name']])"

# 2. Test template selection
cd engine && python -c "
from social_cove.llm.templates import select_template, TEMPLATES
from social_cove.models.collection import Collection, ArcType
from social_cove.models.atom import Atom, AtomType

# Mock a FLASH collection with 2 atoms
coll = Collection(id='test', arc_type=ArcType.FLASH, source_boundary='exportable', ripeness_score=0.8, resonance_score=0.6)
atoms = [
    Atom(id='1', content='Switched from Postgres to ClickHouse', atom_type=AtomType.DECISION),
    Atom(id='2', content='Query time dropped from 2.3s to 45ms', atom_type=AtomType.METRIC),
]
template = select_template(coll, atoms)
print(f'Selected: {template.name} ({template.id})')
print(f'Structure: {template.structure}')
"

# 3. Test end-to-end draft generation (requires Ollama running)
cd engine && python -c "
import asyncio
from social_cove.llm.client import OllamaClient
from social_cove.pipeline.drafter import DraftGenerator
from social_cove.llm.templates import TEMPLATES
# ... generate a real draft from atoms
"

# 4. Verify post queue integration
cat /media/heathen-admin/RAID/Development/Projects/assistant/socials/post-queue.md | tail -5
```

---

### PHASE 4: Portal MVP

**Goal**: Electron app that connects to the running engine API. Treemap visualization, collection list, draft review panel. Neo-Noir Glass design system.

**Estimated effort**: 2 sub-agent sessions

#### 4A: Electron Shell + Engine Connection (sub-agent 6)

**Scaffold the Electron project following NEXXUS-OPUS48 patterns exactly:**

`portal/package.json`: Depends on electron@38+, electron-vite@5+, react@19, zustand@5, tailwind@4, d3@7+, @tanstack/react-virtual. Dev depends on typescript, vitest, @types/d3.

`portal/electron-vite.config.ts`: Copy the NEXXUS-OPUS48 pattern (main/preload/renderer build targets, react plugin, path aliases).

`portal/src/main/index.ts`: BrowserWindow creation with Neo-Noir Glass settings (frameless, dark background #0a0b0e, minimum size 960x640). IPC handler registration.

`portal/src/preload/index.ts`: Expose `window.cove` bridge with `invoke(channel, req)` typed wrapper. Similar to NEXXUS `window.nexus` bridge.

`portal/src/renderer/src/styles/tokens.css`: Copy the NEXXUS-OPUS48 tokens.css file. Add Social Cove extension tokens:
```css
/* Social Cove extension tokens */
--cove-ripeness-low: #4a5568;     /* gray, not ready */
--cove-ripeness-mid: #f59e0b;     /* amber, developing */
--cove-ripeness-high: #14b8a6;    /* teal, ready */
--cove-sensitivity-public: #10b981;
--cove-sensitivity-caution: #f59e0b;
--cove-sensitivity-blocked: #ef4444;
--cove-arc-flash: #06b6d4;       /* cyan */
--cove-arc-standard: #8b5cf6;    /* purple */
--cove-arc-saga: #f59e0b;        /* amber */
--treemap-warm: #14b8a6;         /* active/recent */
--treemap-cool: #4a5568;         /* dormant */
```

`portal/src/renderer/src/lib/api-client.ts`:
```typescript
const BASE_URL = 'http://127.0.0.1:8420'

export const api = {
  status: () => fetch(`${BASE_URL}/api/status`).then(r => r.json()),
  atoms: (params?: { type?: string; sensitivity?: string; page?: number }) =>
    fetch(`${BASE_URL}/api/atoms?${new URLSearchParams(params as any)}`).then(r => r.json()),
  collections: (params?: { arc_type?: string; min_ripeness?: number }) =>
    fetch(`${BASE_URL}/api/collections?${new URLSearchParams(params as any)}`).then(r => r.json()),
  collectionDetail: (id: string) =>
    fetch(`${BASE_URL}/api/collections/${id}`).then(r => r.json()),
  drafts: (params?: { status?: string }) =>
    fetch(`${BASE_URL}/api/drafts?${new URLSearchParams(params as any)}`).then(r => r.json()),
  treemapData: () => fetch(`${BASE_URL}/api/treemap`).then(r => r.json()),
  injectDraft: (id: string, feedback: string) =>
    fetch(`${BASE_URL}/api/drafts/${id}/inject`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ feedback }) }).then(r => r.json()),
  approveDraft: (id: string) =>
    fetch(`${BASE_URL}/api/drafts/${id}/approve`, { method: 'POST' }).then(r => r.json()),
  killDraft: (id: string) =>
    fetch(`${BASE_URL}/api/drafts/${id}/kill`, { method: 'POST' }).then(r => r.json()),
}
```

`portal/src/renderer/src/stores/engine.ts`:
```typescript
import { create } from 'zustand'

interface EngineState {
  connected: boolean
  status: EngineStatus | null
  atoms: Atom[]
  collections: Collection[]
  drafts: Draft[]
  treemapData: TreemapNode | null
  selectedCollection: string | null
  // Actions
  fetchStatus: () => Promise<void>
  fetchAtoms: () => Promise<void>
  fetchCollections: () => Promise<void>
  fetchTreemap: () => Promise<void>
  selectCollection: (id: string | null) => void
  pollStatus: () => void  // 30-second polling interval
}
```

`portal/src/renderer/src/components/shell/Layout.tsx`: Three-panel layout matching spec:
- LEFT: Treemap (resizable)
- RIGHT: Collection list or Builder Profile (mode toggle)
- BOTTOM: Draft review panel (collapsible)
- FOOTER: Status bar (always visible)

`portal/src/renderer/src/components/shell/StatusBar.tsx`: 
```
"Last processed: 12m ago . 47 atoms today . 2 collections approaching ripeness"
```
Follows NEXXUS StatusBar pattern (dot + label + pipe + count).

`portal/src/renderer/src/components/shell/TitleBar.tsx`:
```
[cove-icon] [Social Cove teal] [Your builder mirror muted]  ...spacer...  [mode-toggle] [About] (gap10) [─][□][✕→red]
```

#### 4B: Treemap + Collections + Draft Review (sub-agent 7)

`portal/src/renderer/src/components/treemap/Treemap.tsx`:
```typescript
/**
 * D3 treemap visualization of the atom graph.
 * - Rectangles sized by atom count
 * - Colored by recency (warm teal = active, cool gray = dormant)
 * - Labeled with top keyword
 * - Click filters collection list
 * 
 * Uses D3 treemap layout with squarify tiling.
 * Responds to container resize via ResizeObserver.
 */
import * as d3 from 'd3'

interface TreemapNode {
  name: string          // cluster keyword
  value: number         // atom count
  recency: number       // 0-1, maps to color
  collectionId: string
  children?: TreemapNode[]
}
```

The treemap API endpoint (`/api/treemap`) should return:
```json
{
  "name": "root",
  "children": [
    {
      "name": "database migration",
      "value": 12,
      "recency": 0.85,
      "collectionId": "col-uuid-1"
    },
    {
      "name": "electron packaging",
      "value": 8,
      "recency": 0.42,
      "collectionId": "col-uuid-2"
    }
  ]
}
```

`portal/src/renderer/src/components/collections/CollectionList.tsx`:
Three sections: "Ready to post" (ripeness > 0.7 and not stale), "Developing" (ripeness 0.3-0.7), "Aging out" (ripeness > 0.7 and stale).

`portal/src/renderer/src/components/drafts/DraftReview.tsx`:
Shows rendered draft text, source atom links, sensitivity badge, platform targets, arc/format label. Three action buttons: Inject Feedback, Approve to Queue, Kill.

`portal/src/renderer/src/components/drafts/InjectionFlow.tsx`:
After feedback submission, panel splits showing current vs rewrite. Three options: Use Rewrite, Keep Original, Edit Directly.

**Verification for Phase 4:**
```bash
# 1. Build and launch portal
cd portal && npm install && npm run dev

# 2. Verify engine connection (engine must be running from Phase 2)
# Portal status bar should show "Connected" and atom/collection counts

# 3. Visual checks:
# - Treemap renders with colored rectangles
# - Collection list shows Ready/Developing/Aging sections
# - Clicking a treemap rectangle filters the collection list
# - Draft review panel shows content with action buttons
# - Neo-Noir Glass design system applied (dark glass, teal accents, no backdrop-filter)
# - Title bar has drag region, window controls work
# - Status bar shows "Last processed: Xm ago . N atoms today . M collections..."
```

---

### PHASE 5: Cold Start + Voice + Polish

**Goal**: Onboarding flow (GitHub-first or session import), voice calibration, engagement collection stub, Builder Profile.

**Estimated effort**: 2 sub-agent sessions

#### 5A: Cold Start / Onboarding (sub-agent 8)

`engine/social_cove/ingest/github_parser.py`:
```python
class GitHubParser:
    """Parse public GitHub repos for atoms."""
    
    def __init__(self, username: str, repos: list[str] | None = None):
        self.username = username
        self.repos = repos  # if None, auto-detect top 3 by recent activity
    
    async def discover_repos(self) -> list[dict]:
        """Fetch user's public repos sorted by pushed_at. Use gh CLI."""
    
    async def extract_from_repo(self, repo: str) -> list[TextChunk]:
        """
        Extract text from:
        1. Commit messages (last 100)
        2. PR descriptions and comments by the user
        3. README.md content
        4. Issue comments by the user
        
        Each becomes a TextChunk with source_visibility=PUBLIC_REPO
        """
```

`engine/social_cove/ingest/jsonl_parser.py`:
```python
class JSONLSessionParser:
    """Parse raw Claude JSONL sessions. Handles the 1190 raw sessions."""
    
    def parse(self, filepath: Path) -> list[TextChunk]:
        """
        JSONL format: {type, operation, timestamp, sessionId, content}
        type: user|assistant|queue-operation|last-prompt
        
        Keep user messages (developer's intent) and assistant messages
        with substantive content (not just tool calls).
        """
```

Onboarding API endpoints:
```
POST /api/onboard/github   -- {username, repos?: string[]}
POST /api/onboard/sessions -- {source: "knowledge_db" | "jsonl_dir", path?: string}
POST /api/onboard/voice    -- {selections: [{pair_id, choice: "a"|"b"}]}
GET  /api/onboard/status   -- {phase, progress, atoms_found, collections_formed}
GET  /api/onboard/voice-pairs -- returns 3 A/B calibration pairs
```

Portal onboarding flow:
```
portal/src/renderer/src/components/onboarding/
  OnboardingWizard.tsx      -- step container
  SourceSelect.tsx          -- GitHub username or session import
  ExtractionProgress.tsx    -- live treemap population
  VoiceCalibration.tsx      -- 3 A/B pairs
  FirstDraft.tsx            -- auto-generated draft from best proto-collection
```

#### 5B: Voice Model + Builder Profile + Engagement Stub (sub-agent 9)

`engine/social_cove/voice/calibrator.py`:
```python
class VoiceCalibrator:
    """A/B calibration seeding for voice model. 3 pairs covering confidence, depth, tone."""
    
    def generate_pairs(self, proto_collections: list[Collection], atoms: list[Atom]) -> list[ABPair]:
        """
        Generate 3 A/B pairs from the best proto-collections.
        Each pair presents the same atoms in two voice variants:
        Pair 1: Confident vs Hedged
        Pair 2: Deep/Technical vs Accessible/Brief
        Pair 3: Opinionated vs Neutral
        """
    
    def apply_selections(self, selections: list[dict]) -> tuple[EditorialVoice, SurfaceStyle]:
        """Convert A/B selections into initial voice model weights."""
```

`engine/social_cove/voice/learner.py`:
```python
class VoiceLearner:
    """Learn from injection diffs and approved drafts."""
    
    def learn_from_injection(self, original: str, rewrite: str, atoms: list[Atom]) -> None:
        """
        Compare original vs rewrite:
        - What atom types were amplified/suppressed?
        - Were claims sharpened or softened?
        - Were cross-cluster connections added?
        Update editorial voice weights.
        """
    
    def learn_from_approval(self, draft: Draft) -> None:
        """
        Analyze approved draft surface:
        - Average sentence length
        - Contraction rate
        - Forbidden phrase detection
        Update surface style model.
        """
```

`portal/src/renderer/src/components/profile/BuilderProfile.tsx`:
- Expertise areas with 12-week sparklines (atom count per week per topic cluster)
- Growth trends (new atom types appearing over time)
- Timeline of cluster formation/merges
- Network graph for topology exploration (optional, D3 force layout)

Builder Profile API:
```
GET /api/profile/expertise -- [{topic, atom_count, weeks: [{week, count}]}]
GET /api/profile/growth    -- [{atom_type, monthly_counts: []}]
GET /api/profile/timeline  -- [{event_type, collection_id, timestamp, description}]
GET /api/profile/graph     -- {nodes: [{id, type, ...}], edges: [{source, target, weight}]}
```

Engagement stub (deferred full implementation):
```python
# engine/social_cove/pipeline/engagement_scraper.py
class EngagementScraper:
    """Stub for Phase 5. Full implementation deferred to Phase 6."""
    
    async def schedule_scrape(self, draft_id: str, posted_url: str) -> None:
        """Schedule 24h and 7d scrape. For now, just log the intent."""
        # TODO: Playwright-based scraping via x-autopilot integration
        pass
```

---

### PHASE 6: Integration + Hardening (Deferred)

This phase is documented but not immediately built:

- Full engagement scraping via x-autopilot Playwright bridge
- Audience model (bootstrap from social history)
- Detector evolution (fine-tuned DistilBERT at 500+ atoms)
- Context inference (200+ atom threshold)
- Multi-platform draft variants (X 280 char, LinkedIn 1000 char, thread mode)
- Export (JSON-LD atoms, JGF graph, markdown profile)
- Free/paid tier logic

---

### Gotchas and Mitigations

1. **Ollama VRAM contention**: The engine loads MiniLM on CUDA (~91MB). When Ollama loads qwen3:8b for draft generation (~5.2GB), both fit easily. However, if the user manually loads a large model (qwen3.6:35b at 24GB), it could OOM. Mitigation: the LLM client should check Ollama's /api/ps endpoint before generating and warn if insufficient VRAM.

2. **spaCy en_core_web_sm accuracy**: The small model misclassifies some entities (PostgreSQL as GPE instead of software). This affects NER density scoring. Mitigation: add a supplementary entity list for common tech names (databases, frameworks, languages) that spaCy misses. Upgrade to en_core_web_trf in Phase 5.

3. **ChromaDB persistence path**: ChromaDB 1.5.7 uses PersistentClient. The data directory must be on a real filesystem (not tmpfs). Store under `engine/data/chroma/`. Add to `.gitignore`.

4. **Session content truncation**: The knowledge DB truncates content at 512,000 characters. Some sessions are much longer. For complete coverage, also parse the raw JSONL files. The JSONL parser (Phase 5A) handles this.

5. **NetworkX memory**: For ~500K atoms with edges, the in-memory graph could use ~2GB RAM. At the dogfood scale (tens of thousands of atoms), this is fine. Add a size check in the graph module that warns at 100K nodes.

6. **FastAPI + asyncio + SQLite**: SQLite is not async-safe. Use `asyncio.to_thread()` to run SQLite operations on the thread pool, or use a single-writer pattern with a queue. The x-autopilot pattern (synchronous db_helpers) works fine for the single-user case -- just call from sync context within `to_thread`.

7. **Electron + Python IPC**: The portal connects to the engine via HTTP (localhost:8420), not process spawning. This is intentional -- the engine runs independently as a systemd service. The portal is purely a viewer. If the engine is not running, the portal shows "Engine offline" in the status bar.

8. **Port conflict**: Use port 8420 (unlikely to conflict). Make configurable via `SOCIAL_COVE_PORT` env var.

9. **Git-ignored data files**: `engine/data/` must be in `.gitignore`. It contains the SQLite database, ChromaDB directory, and graph files. These are user-specific and can be large.

10. **First-run model download**: `all-MiniLM-L6-v2` is already cached (verified: it loads instantly). But on a fresh install, the first run would download ~90MB. The onboarding flow should show a "Downloading embedding model..." step.

---

### Sub-Agent Parallelization Strategy

Agents can work in parallel within phases, not across phases:

- **Phase 1**: 1A (data layer) and 1B (pipeline) can run in parallel. 1B depends on 1A's model definitions but those are small enough to inline as stubs.
- **Phase 2**: 2A (graph + collections) and 2B (API + loop) can run in parallel. 2B depends on 2A's collection building but can stub the endpoints and wire them later.
- **Phase 3**: Single agent. LLM integration touches multiple layers.
- **Phase 4**: 4A (electron shell) and 4B (treemap + components) can run in parallel. 4A produces the shell; 4B produces the React components to slot in.
- **Phase 5**: 5A (cold start) and 5B (voice + profile) can run in parallel.

Maximum concurrency: 2 agents working simultaneously per phase.

Files each agent should NOT touch (to avoid merge conflicts):
- Agent 1A owns: `db/`, `models/`, `embeddings/`, `config.py`
- Agent 1B owns: `pipeline/`, `detectors/`, `ingest/session_parser.py`
- Agent 2A owns: `graph/`, `pipeline/collector.py`, `pipeline/ripeness.py`
- Agent 2B owns: `api/`, `loop/`, `main.py`, `social-cove.service`
- Agent 3 owns: `llm/`, `pipeline/drafter.py`
- Agent 4A owns: `portal/src/main/`, `portal/src/preload/`, shell components, stores
- Agent 4B owns: treemap, collections, drafts components
- Agent 5A owns: `ingest/github_parser.py`, `ingest/jsonl_parser.py`, onboarding components
- Agent 5B owns: `voice/`, profile components, engagement stub

---

### Critical Files for Implementation

- `/media/heathen-admin/RAID/Development/Projects/portfolio/00-ACTIVE/social-cove/engine/social_cove/pipeline/extractor.py` -- The atom extraction pipeline is the core value proposition. If extraction quality is poor, nothing downstream works. This file needs the most iteration and testing.

- `/media/heathen-admin/RAID/Development/Projects/portfolio/00-ACTIVE/social-cove/engine/social_cove/db/schema.py` -- The SQLite schema is the foundation everything reads from and writes to. Getting the schema right in Phase 1 prevents painful migrations later.

- `/media/heathen-admin/RAID/Development/Projects/portfolio/00-ACTIVE/social-cove/engine/social_cove/embeddings/store.py` -- The ChromaDB wrapper handles deduplication (cosine 0.15 threshold) and nearest-neighbor queries for collection building. The distance threshold tuning directly affects atom quality.

- `/media/heathen-admin/RAID/Development/Projects/portfolio/00-ACTIVE/social-cove/engine/social_cove/llm/templates.py` -- The 8 draft templates define the structural constraints that prevent the LLM from regressing to generic internet voice. Template selection logic determines draft quality.

- `/media/heathen-admin/RAID/Development/Projects/portfolio/00-ACTIVE/social-cove/portal/src/renderer/src/components/treemap/Treemap.tsx` -- The treemap visualization is the product's spatial anchor and the first thing users see. D3 integration in React with the Neo-Noir Glass design tokens needs to be right for the "mirror" experience to land.