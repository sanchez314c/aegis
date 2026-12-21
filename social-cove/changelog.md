# Social Cove Changelog

## 2026-06-18

### Phase 1: Foundation
- Created engine scaffold: pyproject.toml, config.py, db schema (9 tables, FTS5, triggers)
- Built Atom/Collection/Draft/Voice dataclasses with SQLite CRUD helpers
- Implemented EmbeddingEncoder (MiniLM-L6-v2, 384-dim, CUDA) + ChromaDB VectorStore
- Built SessionParser (markdown → TextChunk)
- Implemented 4 signal detectors: NER density (0.25), decision signal (0.30), quantitative claim (0.25), opinion signal (0.20)
- Built Segmenter (3-sentence sliding window, cosine similarity topic shift at 0.45)
- Built AtomExtractor with multi-signal gating (composite 0.25, single bypass 0.55)
- Built Deduplicator (ChromaDB cosine 0.15) + SensitivityClassifier
- Calibrated extraction rate to 16.4% via empirical score distribution analysis

### Phase 2: Graph + Collections + API
- Implemented ConceptGraph (NetworkX, Louvain communities, GraphML checkpoint)
- Built Collector (arc classification, source boundary, title generation, >50% overlap merge)
- Built RipenessScorer (5-factor weighted composite, arc-aware halflives)
- Built FastAPI server with 13 API endpoints on port 8420
- Built CycleScheduler (5-min time-sliced: 60% reactive, 25% generative, 15% maintenance)
- Created systemd unit file (social-cove.service)

### Phase 3: Draft Generation
- Implemented OllamaClient (async, httpx, 120s timeout)
- Defined 8 draft templates with deterministic selection logic
- Built DraftGenerator (two-pass: editorial voice → template fill → surface style)
- Added post queue integration (approved → postq file)

## 2026-06-19

### Phase 4: Portal MVP
- Scaffolded Electron portal (electron-vite 5, React 19, Zustand 5, Tailwind 4)
- Built Neo-Noir Glass tokens with Social Cove extension tokens
- Created TitleBar (frameless, drag region, view mode toggle, window controls)
- Created StatusBar (engine polling, connection indicator)
- Created AboutModal (glass overlay)
- Created Layout (3-panel CSS Grid: treemap 40%, collections 60%, drafts 35vh collapsible)
- Built D3 Treemap (squarify tiling, recency coloring, ResizeObserver, transitions)
- Built CollectionList (Ready/Developing/Aging sections with ripeness bucketing)
- Built CollectionCard (glass card, arc badges, ripeness bar, SVG icons)
- Built DraftReview (badges, content, action bar with Inject/Approve/Kill)
- Built InjectionFlow (slide-up textarea, Ctrl+Enter submit)
- Added /api/treemap endpoint + TreemapResponse schema
- Wired all components into Layout with Zustand store binding
- Portal builds clean: 609 modules, 684KB JS + 13KB CSS

### Phase 5: Onboarding + Voice + Profile
- Built GitHubParser (gh CLI, commit grouping, PR/README/issue extraction, async subprocess)
- Built JSONLSessionParser (streaming, handles real Claude JSONL format, skips tool_use/tool_result)
- Added 3 onboarding API endpoints (POST github, POST sessions, GET status)
- Built OnboardingWizard (3-step: source select, extraction progress, preview)
- Built SourceSelect (GitHub username input + session import cards)
- Built ExtractionProgress (polling progress bar, auto-advance)
- Built VoiceCalibrator (template-based A/B pairs, no LLM, deterministic)
- Built VoiceLearner (injection diff analysis, approval surface metrics)
- Added 6 voice/profile API endpoints (voice pairs, calibrate, current; profile expertise, growth, timeline)
- Built BuilderProfile (inline SVG sparklines, growth bars, timeline)
- Added engagement_scraper.py stub (Phase 6 deferred)
- Wired onboarding gate into App.tsx (show wizard when atoms_count=0)
- Wired BuilderProfile into Explore view mode
- Final: 162 tests, 614 portal modules, 22 API routes, 48 engine source files
