# AEGIS - AI Assistant Context

## Project Overview

AEGIS (Aerial Event Global Intelligence System) is an Electron 27 desktop app with a Python FastAPI backend sidecar. It's a UAP/UFO intelligence platform with a dark tactical UI, 3D globe, real-time data feeds, video forensics, and AI-powered analysis.

## Architecture

- **Electron main process** (`src/main/`) handles window management, SQLite database, Ollama AI service, Python bridge, and data feed polling
- **Preload bridge** (`src/preload.js`) exposes `window.aegis.*` API via contextBridge. All renderer-to-main communication goes through here.
- **Renderer** (`src/renderer/`) is vanilla JS with no framework. Key classes: AegisGlobe, UIController, VideoForensicsLab, AIAssistant, AegisCharts, PanelManager
- **Python backend** (`python/`) is a FastAPI server spawned as a child process on a random port with bearer token auth. It runs 16 analysis modules.
- **Database** is SQLite via better-sqlite3 with WAL mode and FTS5. 9 tables: sightings, media, analyses, annotations, data_feeds, projects, project_sightings, sighting_embeddings, settings.

## Key Technical Details

- `contextIsolation: true`, `nodeIntegration: false`, `sandbox: false` (required for better-sqlite3)
- CesiumJS uses CartoDB Dark Matter tiles (free, no API key). No Cesium ion dependency.
- Data feeds poll external APIs: OpenSky (10s), USGS earthquakes (60s), NOAA space weather (5min), CelesTrak satellites (daily TLE + 30s position recompute via satellite.js)
- Ollama models: qwen3-vl:8b (vision), qwen3-nothink:8b (text), nomic-embed-text (embeddings), qwen3:30b-nothink (reports)
- The Python bridge spawns `python3 -m aegis_server` in dev mode, or a PyInstaller binary in production
- All CSS uses BEM naming with custom properties defined in `design-system.css`
- The event bus (`event-bus.js`) is the central communication mechanism between renderer modules

## Build & Run

```bash
npm install --build-from-source
pip install -r python/requirements.txt
./run-source-linux.sh        # or: npx electron . --no-sandbox
npm run dev                  # with DevTools
```

## File Layout

```
src/main/main.js            - Electron entry, IPC handlers, service init
src/main/database.js         - SQLite manager, all CRUD operations
src/main/python-bridge.js    - FastAPI sidecar lifecycle
src/main/ollama-service.js   - Ollama client wrapper
src/main/data-feeds.js       - 11 data feed sources with polling
src/preload.js               - contextBridge API (window.aegis.*)
src/renderer/index.html      - Single HTML file with all markup
src/renderer/css/            - Design system, layout, components, animations
src/renderer/js/             - Globe, UI controller, video forensics, AI, charts, renderer
python/aegis_server/         - FastAPI app, analysis manager, analyzer registry
python/analyzers/            - 16 analyzer wrapper modules
```

## Common Tasks

- **Adding an IPC handler**: Add handler in `main.js`, expose in `preload.js`, call from renderer via `window.aegis.*`
- **Adding a data feed**: Add fetch method and interval in `data-feeds.js`, add IPC handler in `main.js`, expose in `preload.js`
- **Adding an analyzer**: Create wrapper in `python/analyzers/`, add to `ANALYZER_CATALOG` in `analyzer_registry.py`
- **UI changes**: Edit `index.html` for markup, CSS files for styling, `ui-controller.js` for behavior

## Gotchas

- Electron on Linux needs `--no-sandbox` or `kernel.unprivileged_userns_clone=1`
- The `time` file in project root is a large binary artifact (12MB), not source code
- `build_resources/icons/` and `resources/` directories are empty placeholders
- Python analyzers import from a separate `uap-analysis` project. Most load as stubs if the source isn't available.
