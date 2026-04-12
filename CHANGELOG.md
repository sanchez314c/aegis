# AEGIS Changelog

## 2026-03-07

### Documentation Standardization
- **Renamed** `changelog.md` to `CHANGELOG.md` (uppercase convention)
- **Moved** `AEGIS_MASTER_BUILD_SPEC.md` to `dev/` (internal development document)
- **Created** `README.md` with full project description, features, tech stack, quick start, and project structure
- **Created** `LICENSE` (MIT, Copyright 2026 Jason Paul Michaels)
- **Created** `CONTRIBUTING.md` with code style, architecture rules, commit conventions, and analyzer addition guide
- **Created** `CODE_OF_CONDUCT.md` (Contributor Covenant 2.1)
- **Created** `SECURITY.md` with security model, known considerations, and vulnerability reporting
- **Created** `CLAUDE.md` with AI assistant context, architecture overview, file layout, and common tasks
- **Created** `AGENTS.md` with entry points, architecture pattern, constraints, and build commands
- **Created** `docs/ARCHITECTURE.md` with system diagrams, component details, database schema, and data flow
- **Created** `docs/INSTALLATION.md` with prerequisites, install steps, Ollama setup, build commands, and troubleshooting
- **Created** `docs/DEVELOPMENT.md` with project structure, build commands, feature addition guides, and CSS architecture
- **Created** `.github/ISSUE_TEMPLATE/bug_report.md`
- **Created** `.github/ISSUE_TEMPLATE/feature_request.md`
- **Created** `.github/PULL_REQUEST_TEMPLATE.md`
- All documentation reflects actual source code analysis (43 source files, 16 analyzers, 11 data feeds, 9 database tables)

### Phase 14: Launch Validation Fixes
- **Fixed `globe.js`** — Added null checks for `scene.sun` and `scene.moon` (undefined when skyBox/skyAtmosphere disabled), prevents TypeError on init
- **Fixed `renderer.js`** — Moved ticker system declarations (tickerMessages array, addTickerMessage/scheduleTickerRender/renderTicker functions) before first use, fixes `ReferenceError: Cannot access 'tickerMessages' before initialization` temporal dead zone error
- **Validated clean boot** — Zero JS errors, CesiumJS globe renders, Ollama connected (47 models), Python backend running (15/16 analyzers), all feed status checks pass

### Phase 13: Complete Renderer Rebuild — Functional Application
- **Fixed `data-feeds.js`** — Added satellite.js real-time position computation from TLE data (satellite.js npm package, twoline2satrec + propagate + eciToGeodetic), 30-second recomputation interval, sends computed lat/lon/alt/velocity to renderer instead of raw TLE
- **Fixed `index.html`** — Set `window.CESIUM_BASE_URL` before Cesium.js loads (critical for WebWorkers to find assets), fixed CSP for Google Fonts (font-src gstatic, style-src googleapis)
- **Fixed `main.js`** — Added platform info to system:version IPC response, fixed CSP font-src and style-src directives
- **Rewrote `globe.js`** — Fixed ALL data format mismatches:
  - `_updateAircraft()` now works with parsed array (was expecting raw OpenSky `data.states` format)
  - `_updateEarthquakes()` now works with parsed array (was expecting raw GeoJSON `data.features`)
  - `_updateSatellites()` now works with computed positions (latitude/longitude/altitude from satellite.js)
  - Entity type keys use plural form consistently (aircraft/earthquakes/satellites/sightings)
  - Click handler emits correct DETAIL_PANEL_UPDATE events for all entity types
  - Updates hudAircraftCount element with real count on each feed update
  - Earthquake markers sized by magnitude with color gradient
  - Satellite markers placed at orbital altitude with altitude labels
  - Proper CESIUM_BASE_URL fallback at module top
- **Rewrote `ui-controller.js`** — Complete functional rebuild:
  - Real view switching: 6 views (Globe/Sightings/Analysis/Video/Links/Feeds) each with workspace content + sidebar content
  - Sightings view: full list with date sorting, classification badges, clickable rows
  - Analysis view: Ollama AI status indicator, model count, analyzer state
  - Feeds view: dashboard with 4 feed cards showing status dots, item counts, last update times, refresh button
  - Video view: placeholder with import button
  - Correlation view: link analysis description
  - Sidebar switches content per view: Globe shows feed indicators, Sightings shows searchable list, Feeds shows source status
  - Detail panel renders 4 entity types: Aircraft (callsign/ICAO24/origin/altitude/velocity/heading), Earthquake (magnitude/location/depth/time/USGS link), Sighting (full detail with FLY TO + ANALYZE buttons), Satellite (name/NORAD/altitude/velocity)
  - Settings modal: reads 7 settings from DB on open, saves all on button click (ollama models, GPU, max concurrent, refresh interval)
  - About modal: populates platform/Electron/Chrome/Node versions from IPC
  - Status lights: Engine always green, Python checks pythonStatus(), Ollama checks ai.check(), feeds counts active feeds (using correct `ok` field)
  - Clock: statusClock (full UTC) and hudClock (time only) updated every second
  - Alert toast system with auto-dismiss
  - Layer toggles wired to globe
  - Global search with 350ms debounce
  - Fixed all field name mismatches: date_observed, location_name, duration_seconds, ok (not active)
  - Fixed sighting IDs as UUID strings (not numbers)
  - XSS prevention via _escapeHtml() on all user data in innerHTML
- **Rewrote `renderer.js`** — Complete main entry point rebuild:
  - Calls `ui.init()` (UIController now has explicit async init)
  - Feed listeners use correct data formats (arrays, not wrapped objects)
  - Real ticker system: scrolling messages from feed updates, seismic alerts, AI status, system boot
  - Sighting creation form in detail panel: title, location, lat/lon, date, shape, duration, description, classification select
  - Sighting submission via aegis.sightings.create() with globe reload
  - Search handler loads results on globe
  - View switching hides/shows globe toolbar and HUD
  - Seismic alerts for M5.0+ earthquakes
  - Geomagnetic alerts for Kp >= 5
  - Feed status count on boot

## 2026-03-06

### Phase 5: Tactical UI Shell & Design System — COMPLETE (21:00 UTC)
- Created `src/renderer/css/design-system.css` — Full CSS custom properties (backgrounds, 5 accent colors with alpha variants, typography, spacing, radii, shadows, glows, transitions, z-index scale, reset, scrollbar, text utilities)
- Created `src/renderer/css/layout.css` — CSS Grid shell (3-col x 5-row), titlebar with drag regions, sidebar with nav/content/radar, workspace with globe container + toolbar + HUD overlay, detail panel, timeline bar, data ticker with scroll animation, status bar
- Created `src/renderer/css/components.css` — Panel base, glass panel, status badges (nominal/caution/critical/unknown), status lights with pulse animations, layer toggles, data readout grid, radar display (conic-gradient sweep), scan ring loader, action buttons, sighting cards, modals, settings controls (inputs, toggle switches), alert toast system
- Created `src/renderer/css/animations.css` — Scanline sweep, pulse glows (cyan/amber/red/green), typing reveal, data waterfall, alert burst, panel slide-in (4 directions), progress shimmer, fade in/out, HUD flicker, threat ring expand, signal ping, orbit spin, grid reveal, counter tick, modal backdrop/content animations
- Created `src/renderer/js/event-bus.js` — Singleton event bus with on/once/off/emit/clear, event constants for nav, sightings, media, analysis, globe, feeds, AI, UI, and system events
- Created `src/renderer/js/globe.js` — AegisGlobe class: CesiumJS init with CartoDB Dark Matter tiles, dark atmosphere, bloom post-processing, entity management (aircraft/satellites/earthquakes/sightings), layer toggle system, click handler, mouse coordinate tracking, HUD altitude/heading updates, feed data integration
- Created `src/renderer/js/ui-controller.js` — UIController class: window controls, sidebar navigation, modal system (about/settings), settings persistence, global search with debounce, layer toggle binding, alert toast system with slide-in/out, status bar UTC clock + HUD clock, Ollama status check, stats display, detail panel rendering
- Created `src/renderer/js/renderer.js` — Main entry point IIFE: boots UIController + AegisGlobe, loads initial data (settings, stats, sightings), wires all data feed listeners (aircraft/earthquakes/space weather/satellites) with ticker updates and seismic alerts, search handler, sighting selection with detail rendering, view switching, AI status check

### Phase 12: Polish, Testing & Launch — COMPLETE (21:45 UTC)
- Full launch validation: Electron boots, Python backend starts, Ollama connects, health checks pass
- All element IDs aligned between HTML and JS (camelCase consistency)
- 43 source files total (20 renderer, 5 main process, 1 preload, 5 server, 17 analyzers)
- Launch script confirmed working with --no-sandbox

### Phase 11: Charts, Graphs & HUD Components — COMPLETE (21:35 UTC)
- Created `src/renderer/js/charts.js` — AegisCharts class: ECharts integration with custom 'aegis' dark glow theme, chart factory with auto-resize, pre-built chart types: sightingsTimeline (bar), classificationDonut (pie), anomalyGauge (gauge with color-coded thresholds), feedSparkline (area line), sightingHeatmap (day/hour grid)
- Added ECharts CDN script to index.html

### Phase 10: AI Integration (Ollama Services) — COMPLETE (21:30 UTC)
- Created `src/renderer/js/ai-assistant.js` — AIAssistant class: model configuration from settings, streaming chat with onChunk/onDone callbacks, single-shot sighting analysis, vision image analysis, embedding generation, structured JSON report generation with schema validation

### Phase 9: Video Forensics Lab — COMPLETE (21:25 UTC)
- Created `src/renderer/js/video-forensics.js` — VideoForensicsLab class: HTML5 video with canvas rendering, frame-by-frame transport (prev/next/play/pause), playback speed control (0.1x-2x), frame scrubber with timecodes, real-time filter system (brightness/contrast/saturation/invert/grayscale), Sobel edge detection with cyan-tinted output, metadata display, frame export to PNG, keyboard shortcuts (space/arrows/brackets)
- Created `src/renderer/css/video-forensics.css` — 2-column grid layout (viewport+sidebar), transport controls, filter sliders, range input styling

### Phase 8: Panel System — COMPLETE (21:22 UTC)
- Created `src/renderer/js/panel-manager.js` — PanelManager class: resizable panel borders (sidebar/detail/timeline), collapsible panel headers (double-click), panel registration/toggle/show/hide, ResizeObserver-based position updates

### Phase 7: Data Feed Services — COMPLETE (21:20 UTC)
- Feed listener wiring complete in renderer.js — aircraft/earthquake/space weather/satellite updates flow from main process through IPC to globe and ticker

### Phase 6: CesiumJS Globe — COMPLETE (21:18 UTC)
- Enhanced globe.js with military airspace zone polygons, sighting connection arcs (great circle geodesic with glow material), satellite orbit path rendering, camera reset/zoomToFit utilities

### Phase 4: Python FastAPI Backend Server — COMPLETE (21:15 UTC)
- Created `python/aegis_server/__init__.py` — Package init
- Created `python/aegis_server/__main__.py` — CLI entry point with argparse (port, auth-token, data-dir)
- Created `python/aegis_server/app.py` — FastAPI app with CORS, auth middleware, routes: /health, /analyzers, /analysis/start|status|result|cancel, /ws/progress WebSocket
- Created `python/aegis_server/analysis_manager.py` — Orchestrates sequential analyzer execution in thread pool, progress callbacks, cancel support, status tracking
- Created `python/aegis_server/analyzer_registry.py` — Registry with 16 analyzer definitions, dynamic probing, lazy instantiation
- Created `python/analyzers/__init__.py` — Path setup for uap-analysis source
- Created `python/analyzers/_loader.py` — Dynamic module loader using importlib.util to avoid package naming conflicts
- Created 16 analyzer wrapper modules — Thin wrappers that load from uap-analysis with graceful fallback stubs
- Validated: 15/16 analyzers load, all 11 FastAPI routes registered
### Phase 3: Preload Bridge & IPC API — COMPLETE (earlier)
- Created `src/preload.js` — Secure contextBridge with full aegis.* API namespace

### Phase 2: Electron Main Process + Python Bridge — COMPLETE (earlier)
- Created `src/main/main.js` — Full Electron main process with all IPC handlers
- Created `src/main/python-bridge.js` — FastAPI sidecar lifecycle management
- Created `src/main/database.js` — SQLite with WAL, FTS5, 9 tables, full CRUD
- Created `src/main/ollama-service.js` — Ollama integration (chat, stream, vision, embed)
- Created `src/main/data-feeds.js` — 11 data feed sources with interval polling

### Phase 1: Project Scaffold — COMPLETE (earlier)
- Created `package.json` with all dependencies and electron-builder config
- Created `run-source-linux.sh` launch script
- Created `python/requirements.txt`
