# AEGIS Architecture

## System Overview

AEGIS is a multi-process desktop application built on Electron with a Python sidecar backend.

```
+-----------------------------------------------------------+
|                    Electron Application                     |
|                                                             |
|  +------------------+     IPC      +---------------------+  |
|  |  Main Process    |<------------>| Renderer Process    |  |
|  |  (Node.js)       |  preload.js  | (Chromium)          |  |
|  |                   |              |                     |  |
|  |  - main.js        |              | - index.html        |  |
|  |  - database.js    |              | - globe.js          |  |
|  |  - ollama-svc.js  |              | - ui-controller.js  |  |
|  |  - data-feeds.js  |              | - renderer.js       |  |
|  |  - python-bridge  |              | - video-forensics   |  |
|  +--------+----------+              | - ai-assistant.js   |  |
|           |                         | - charts.js         |  |
|           |                         | - panel-manager.js  |  |
|           |                         | - event-bus.js      |  |
|           |                         +---------------------+  |
|           |                                                  |
+-----------------------------------------------------------+
            |
            | HTTP/WebSocket (localhost, random port, bearer auth)
            |
  +---------v-----------+       +---------------------------+
  | Python FastAPI       |       | Ollama                    |
  | (aegis_server)       |       | (localhost:11434)         |
  |                      |       |                           |
  | - app.py             |       | - Vision (qwen3-vl)      |
  | - analysis_manager   |       | - Text (qwen3-nothink)   |
  | - analyzer_registry  |       | - Embeddings (nomic)     |
  | - 16 analyzers       |       | - Reports (qwen3:30b)    |
  +----------------------+       +---------------------------+
```

## Main Process (`src/main/`)

### main.js
Application entry point. Creates the BrowserWindow with frameless config, sets up CSP headers, initializes all services (database, Ollama, Python bridge, data feeds), and registers 30+ IPC handlers for sightings CRUD, media import, analysis control, AI operations, feed data, and system info.

### database.js
SQLite database via better-sqlite3 with WAL mode and 64MB cache. 9 tables:

| Table | Purpose |
|-------|---------|
| sightings | UAP case records with geo coords, classification, metadata |
| media | Imported video/photo files with hashes and metadata |
| analyses | Analysis run results with status tracking |
| annotations | User/auto annotations on media frames |
| data_feeds | Cached external feed data |
| projects | Grouped sighting collections |
| project_sightings | Many-to-many project/sighting join |
| sighting_embeddings | Vector storage for RAG search |
| settings | Key-value configuration store |

FTS5 virtual tables on sightings (title, description, location, notes, tags) and data_feeds (title, content) with auto-sync triggers.

### python-bridge.js
Manages the Python FastAPI sidecar lifecycle. Finds a random available port, spawns the process (PyInstaller binary in production, `python3 -m aegis_server` in dev), waits for health check, monitors with 5-second heartbeat, auto-restarts after 3 consecutive failures.

### ollama-service.js
Wraps the Ollama npm client. Provides: connection check, model listing, chat (sync + async generator stream), vision image analysis (base64 encoding), embedding generation, and structured JSON output with schema validation.

### data-feeds.js
Polls 4 external APIs on intervals:
- **Aircraft**: OpenSky Network ADS-B (10s) - parses state vectors into position/velocity objects
- **Earthquakes**: USGS GeoJSON (60s) - extracts magnitude, location, depth
- **Space Weather**: NOAA SWPC Kp index (5min) - parses planetary K-index data
- **Satellites**: CelesTrak TLE (daily fetch) + satellite.js position computation (30s)

Results are pushed to the renderer via `webContents.send()`.

## Preload Bridge (`src/preload.js`)

Exposes `window.aegis` API via contextBridge with these namespaces:
- `aegis.minimize/maximize/close/isMaximized` - Window controls
- `aegis.sightings.*` - CRUD + search
- `aegis.media.*` - Import + CRUD
- `aegis.analyses.*` - List + get + update
- `aegis.settings.*` - Get/set/all
- `aegis.projects.*` - List + create + addSighting
- `aegis.stats()` - Database counts
- `aegis.analysis.*` - Python analysis control
- `aegis.ai.*` - Ollama operations (chat, stream, vision, embed, JSON)
- `aegis.feeds.*` - Status, refresh, data access, real-time listeners
- `aegis.system.*` - Paths, Python status, version info

## Renderer (`src/renderer/`)

### Module Structure
All modules are loaded as global classes via script tags (no bundler):

| Module | Class | Responsibility |
|--------|-------|---------------|
| event-bus.js | EventBus | Singleton pub/sub for inter-module communication |
| globe.js | AegisGlobe | CesiumJS 3D globe, entity rendering, layer management |
| ui-controller.js | UIController | View switching, modals, settings, sidebar, status bar |
| renderer.js | (IIFE) | Boot sequence, feed wiring, ticker, search, sighting creation |
| video-forensics.js | VideoForensicsLab | Frame-by-frame playback, filters, edge detection |
| ai-assistant.js | AIAssistant | Streaming chat, sighting analysis, vision, reports |
| charts.js | AegisCharts | ECharts integration with custom dark theme |
| panel-manager.js | PanelManager | Resizable/collapsible panel borders |

### CSS Architecture
4 CSS files using BEM naming with custom properties:
- `design-system.css` - Colors, typography, spacing, shadows, resets
- `layout.css` - CSS Grid shell (3-col x 5-row), titlebar, sidebar, workspace, panels
- `components.css` - Panel styles, badges, toggles, buttons, modals, settings
- `animations.css` - Scanline, pulses, slides, fades, radar sweep

## Python Backend (`python/`)

### FastAPI Application
Routes: `/health`, `/analyzers`, `/analysis/start`, `/analysis/{id}/status`, `/analysis/{id}/result`, `/analysis/{id}/cancel`, `/ws/progress`

### Analysis Pipeline
AnalysisManager runs analyzers sequentially in a thread pool executor. Each analyzer gets the media path and options dict, returns a result dict. Progress updates broadcast to all WebSocket clients.

### Analyzer Registry
16 analyzers in 5 categories: kinematics (motion, physics, trajectory), electromagnetic (luminosity, signature, multispectral), spatial (depth, reconstruction, stereo vision, dimensional, light reconstruction), environmental (atmospheric, environmental), classification (ML classifier, database matcher), acoustic.

## Data Flow

1. User imports media or views globe
2. Renderer calls `window.aegis.*` API
3. Preload bridge forwards via `ipcRenderer.invoke/send`
4. Main process handles: direct DB operations, delegates to Python/Ollama
5. Results return through IPC to renderer
6. Real-time feed data pushed from main to renderer via `webContents.send`
7. Event bus distributes updates to globe, UI, and other modules
