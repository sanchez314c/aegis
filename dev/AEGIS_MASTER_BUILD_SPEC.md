# AEGIS — COMPLETE BUILD SPECIFICATION & RESEARCH
# Aerial Event Global Intelligence System
# Master Document — All Research, Architecture, and Implementation Details
# Generated: 2026-03-06

---

# APP CONCEPT — AEGIS: Aerial Event Global Intelligence System

## Vision
A Palantir-style worldview intelligence platform for tracking, analyzing, and investigating Unidentified Aerial Phenomena (UAPs). Cross-platform Electron desktop application with Python FastAPI backend sidecar. Think: the screens from Arrival, Prometheus, Iron Man's JARVIS, War Games, CIA operations centers — but real, functional, and loaded with live data.

## Core Value Proposition
The first civilian intelligence platform that combines real-time aerospace data feeds, forensic media analysis, AI-powered classification, and link analysis into a single tactical command center interface. Import footage, extract metadata, overlay enriched data, run 19 specialized analyzers, and visualize correlations across time, space, and phenomena.

## Platform
- **Electron 27+** — Cross-platform: macOS (DMG, x64+arm64), Windows (NSIS, x64), Linux (AppImage+DEB, x64)
- **Frameless window** with custom title bar, contextIsolation=true, nodeIntegration=false
- **No React/Vue** — Vanilla JS with Web Components or direct DOM manipulation

## Architecture

### Frontend Stack
- **CesiumJS 1.139+** — 3D globe engine (Apache 2.0 license, NO Cesium ion dependency)
  - CartoDB Dark Matter tiles: `https://basemaps.cartocdn.com/dark_nolabels/{z}/{x}/{y}.png` (free, no API key)
  - Bloom glow post-processing, dark atmosphere, no skybox/sun/moon
  - Custom entity rendering for aircraft, satellites, UAP sightings, military zones
- **Dockview** — Bloomberg Terminal-style dockable panel layout (zero deps, save/restore layout state)
- **Apache ECharts** — Charts, gauges, heatmaps with dark glow theme + custom cyan/amber palette
- **Cytoscape.js + cytoscape-fcose** — Link analysis network graphs with PageRank, community detection
- **D3.js** (d3-scale, d3-zoom, d3-axis, d3-selection) — Custom zoomable timeline with event markers
- **satellite.js 5.0+** — Real-time satellite position computation from CelesTrak TLE data

### Backend Stack
- **Python FastAPI + uvicorn** as PyInstaller sidecar binary
- Electron spawns on random localhost port at startup
- REST API for control, WebSocket for real-time analysis progress streaming
- Auth token generated at startup, passed via --auth-token flag
- Health check every 5 seconds with auto-restart on crash
- **19 existing Python analyzers** integrated from uap-analysis project

### AI Layer (Ollama — localhost:11434)
- **Vision Classification**: qwen3-vl:8b — UAP image/video frame classification
- **Text/Query**: qwen3-nothink:8b — Natural language querying of sighting data
- **Embeddings**: nomic-embed-text — RAG over sighting database, reports, analysis results
- **Report Generation**: qwen3:30b-nothink — Intelligence report synthesis
- **Anomaly Detection**: Statistical + ML hybrid on imported media
- Graceful offline mode when Ollama not running

### Database
- **SQLite via better-sqlite3** (Node.js side), WAL mode for concurrent reads
- **FTS5** for full-text search across sightings, reports, annotations
- **8 tables**: sightings, media, analyses, annotations, data_feeds, projects, project_sightings, settings

### Build System
- **electron-builder** with extraResources for Python sidecar binary
- macOS: DMG (x64+arm64 universal), Windows: NSIS (x64), Linux: AppImage+DEB (x64)
- Bundle ffmpeg-static for video processing

## NPM Dependencies
cesium@^1.139.1, better-sqlite3, ollama@^0.6.3, exiftool-vendored@^28.0.0, exifr@^7.1.3, fluent-ffmpeg@^2.1.3, ffmpeg-static@^5.2.0, ffprobe-static@^3.1.0, sharp@^0.33.0, dockview, echarts, cytoscape, cytoscape-fcose, d3-scale, d3-zoom, d3-axis, d3-selection, satellite.js@^5.0.0

## Python Dependencies
fastapi, uvicorn, opencv-python>=4.8.0, numpy>=1.21.0, scipy>=1.7.0, matplotlib>=3.5.0, torch (CPU-only), scikit-learn, Pillow>=8.3.0, PyYAML>=6.0

## Real-Time Data Feeds (11 Sources, 7 Need NO API Key)

| # | Feed | Source | Key Required | Update Rate |
|---|------|--------|-------------|-------------|
| 1 | Aircraft ADS-B | OpenSky Network API | No | 5-10s poll |
| 2 | Weather | Open-Meteo API | No | On-demand |
| 3 | Radar | NOAA WMTS tiles | No | 5-min |
| 4 | UAP Sightings | NUFORC GitHub dataset | No | Batch import (100K+ geocoded) |
| 5 | Satellites | CelesTrak + satellite.js | No | TLE refresh daily, compute real-time |
| 6 | Near-Earth Objects | NASA NEO API | DEMO_KEY | Daily |
| 7 | Space Weather | NOAA SWPC Kp index | No | 3-hour |
| 8 | Earthquakes | USGS GeoJSON feed | No | Real-time |
| 9 | Geomagnetic | NOAA SWPC planetary K-index | No | 3-hour |
| 10 | Military Airspace | FAA ADDS ArcGIS | No | Cache locally |
| 11 | Satellite Imagery | NASA GIBS WMTS | No | Daily composites |

## Video/Photo Forensics Lab

### Import & Metadata
- **exiftool-vendored** — Deep metadata extraction (EXIF, IPTC, XMP, MakerNotes) for photos + video
- **exifr** — Fast photo EXIF parsing for file browser thumbnails
- **fluent-ffmpeg + ffmpeg-static** — Frame extraction, thumbnail generation, format info

### Playback & Overlay
- HTML5 `<video>` + `requestVideoFrameCallback` for frame-synchronized canvas overlays
- Multi-layer overlay system: tracking boxes, trajectories, motion vectors, metadata text, analysis annotations
- Frame-by-frame scrubbing with synchronized data display

### 19 Python Analyzers (via FastAPI Bridge)
Motion tracking, atmospheric analysis, physics simulation, signature detection, ML classifier, dimensional analysis, trajectory prediction, stereo vision, multispectral analysis, acoustic analysis, environmental correlation, database matching, depth estimation, luminosity analysis, light reconstruction, and more.

**API Pattern:**
- REST: `POST /api/analysis/start`, `GET /api/analysis/{id}/status`, `GET /api/analysis/{id}/result`
- WebSocket: `ws://127.0.0.1:{port}/ws/{task_id}` for real-time progress streaming

## UI Design System

### Color Palette
- **Backgrounds**: #05080f (void), #0a0e17 (primary), #0d1321 (elevated), #111827 (surface), #1a2035 (overlay)
- **Accent Colors**: Cyan #00f0ff (active data), Amber #f5a623 (caution), Red #ff3333 (threat), Green #00ff88 (nominal), Violet #9b59b6 (unknown/anomalous)
- **Text**: #e0e6ed (primary), #8899aa (secondary), #556677 (muted)
- **Borders**: rgba(0,240,255,0.08) subtle, rgba(0,240,255,0.25) active

### Typography
- **Headers**: Orbitron (Google Fonts) — military/sci-fi display
- **UI Body**: Rajdhani — clean technical sans
- **Data Readouts**: Share Tech Mono — monospace data display
- **Logs/Code**: JetBrains Mono — developer-grade monospace

### Layout
```
+--[TITLE BAR]------------------------------------------------[Controls]--+
| [FEEDS]  | [3D GLOBE - CesiumJS]                    | [DETAIL PANEL]    |
|          | Dark globe, glowing markers, aircraft     | Context-sensitive |
|          | tracks, military zones, satellites        | entity details    |
|          | [Globe Toolbar: Layers|Time|Filters]      |                   |
+----------+-------------------------------------------+-------------------+
| [TIMELINE SCRUBBER - D3.js zoomable with event markers]                  |
+--------------------------------------------------------------------------+
| [DATA TICKER: scrolling events, alerts, new sightings]                   |
+--------------------------------------------------------------------------+
| [STATUS: Engine:OK | Ollama:OK | Feeds:11/11 | GPU:67% | v1.0.0]        |
+--------------------------------------------------------------------------+
```

### Key UI Components
- **Frameless window** with custom title bar: [Icon] [AEGIS] [tagline] ...spacer... [About] [Settings] [-] [□] [X]
- **Dockview panels**: Globe (center), Feed List (left), Detail Panel (right), Timeline (bottom), Data Ticker, Status Bar
- **Radar sweep display** — Custom Canvas animation with rotating sweep line
- **Scan line overlay** — Subtle CRT effect via CSS animation
- **Alert system**: INFO (cyan) / CAUTION (amber) / WARNING (red) / CRITICAL (red pulse) with toast notifications
- **Tactical HUD elements**: corner brackets, grid overlays, glow effects, animated borders

### Visual Effects
- CesiumJS bloom post-processing for glowing markers and atmosphere
- CSS glow effects on borders, text, and interactive elements
- Animated data transitions and pulse effects
- Dark tactical theme throughout — no white backgrounds anywhere

## Existing Code Integration

### From uap-analysis (Python Analyzers)
**Source**: `/home/user/RAID/Development/Projects/00_github/uap-analysis/src/analyzers/`
- 19 analyzer files to integrate into FastAPI backend
- Uses: OpenCV, NumPy, SciPy, Matplotlib, PyTorch, scikit-learn, Pillow
- GPU accelerated (CUDA/Metal/ROCm/OpenCL)
- Outputs: enhanced videos with tracking overlays, motion data (JSON), analysis reports (MD), spectral charts

### From uap-invaders (Electron Build Reference)
**Source**: `/home/user/RAID/Development/Projects/00_github/uap-invaders/package.json`
- Electron 27.3 build configuration reference
- electron-builder config for DMG/NSIS/AppImage/DEB/RPM/snap
- Main process, preload, renderer pattern
- Cross-platform build targets

## Security Requirements
- Content Security Policy headers in Electron
- contextIsolation=true, nodeIntegration=false
- Auth token for Python sidecar communication
- Path sanitization for all file operations
- No remote code execution vectors

## Performance Targets
- 500+ aircraft entities rendered at 60fps on globe
- Bloom post-processing under 15% GPU overhead
- Sub-second metadata extraction on import
- Real-time WebSocket analysis progress updates
- Smooth panel resize/dock operations

## Quality Requirements
- **No simulation/mocks** — Real API calls, real data processing, real analysis
- **Cross-platform** — Must work on macOS, Windows, Linux without modification
- **Offline-capable** — Core features work without internet (cached data, local analysis)
- **Production-grade** — Error handling, logging, crash recovery, data persistence


---


# NERO CONTEXT — AEGIS Build Intelligence

## App: AEGIS — Aerial Event Global Intelligence System
Palantir-style UAP intelligence platform. Electron cross-platform (macOS/Windows/Linux) with Python FastAPI backend.

## CRITICAL ARCHITECTURE DECISIONS (HONOR THESE)

### Frontend Stack
- **Electron 27+** frameless window, contextIsolation=true, nodeIntegration=false
- **CesiumJS 1.139+** for 3D globe (Apache 2.0, NO Cesium ion needed)
- **CartoDB Dark Matter tiles** for dark tactical map (free, no API key): `https://basemaps.cartocdn.com/dark_nolabels/{z}/{x}/{y}.png`
- **Dockview** for Bloomberg Terminal-style panel layout (zero deps, save/restore)
- **Apache ECharts** for charts/gauges with dark theme + glow
- **Cytoscape.js** for link analysis network graphs
- **D3.js** (d3-scale, d3-zoom, d3-axis) for custom timeline
- **No React/Vue** — vanilla JS with Web Components or direct DOM for simplicity

### Backend Stack
- **Python FastAPI + uvicorn** as PyInstaller sidecar binary
- Electron spawns on random localhost port at startup
- REST API for control, WebSocket for real-time analysis progress
- Auth token generated at startup, passed via --auth-token flag
- Health check every 5 seconds with auto-restart
- **19 existing Python analyzers** from uap-analysis project to integrate

### AI Layer
- **Ollama** on localhost:11434 (graceful offline when not running)
- Vision: qwen3-vl:8b, Text: qwen3-nothink:8b
- Embeddings: nomic-embed-text for RAG
- Reports: qwen3:30b-nothink

### Database
- **SQLite via better-sqlite3** (Node.js side only), WAL mode
- FTS5 for full-text search
- 8 tables: sightings, media, analyses, annotations, data_feeds, projects, project_sightings, settings

### Build System
- **electron-builder** with extraResources for Python sidecar
- macOS: DMG (x64+arm64), Windows: NSIS (x64), Linux: AppImage+DEB (x64)
- Bundle ffmpeg-static for video processing

## NPM DEPENDENCIES (EXACT)
cesium@^1.139.1, better-sqlite3, ollama@^0.6.3, exiftool-vendored@^28.0.0, exifr@^7.1.3, fluent-ffmpeg@^2.1.3, ffmpeg-static@^5.2.0, ffprobe-static@^3.1.0, sharp@^0.33.0, dockview, echarts, cytoscape, cytoscape-fcose, d3-scale, d3-zoom, d3-axis, d3-selection, satellite.js@^5.0.0

## PYTHON DEPENDENCIES
fastapi, uvicorn, opencv-python>=4.8.0, numpy>=1.21.0, scipy>=1.7.0, matplotlib>=3.5.0, torch (CPU-only), scikit-learn, Pillow>=8.3.0, PyYAML>=6.0

## DATA FEEDS (11 sources, 7 need NO API key)
1. Aircraft: OpenSky Network `https://opensky-network.org/api/states/all` (poll 5-10s)
2. Weather: Open-Meteo `https://api.open-meteo.com/v1/forecast` (no key)
3. Radar: NOAA WMTS tiles
4. UAP Sightings: NUFORC GitHub dataset (100K+ geocoded, batch import)
5. Satellites: CelesTrak `https://celestrak.org/NORAD/elements/gp.php` + satellite.js
6. NEOs: NASA NEO API (DEMO_KEY)
7. Space Weather: NOAA SWPC `https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json`
8. Earthquakes: USGS `https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_day.geojson`
9. Geomagnetic: NOAA SWPC Kp index
10. Military Airspace: FAA ADDS ArcGIS (GeoJSON, cache locally)
11. Satellite Imagery: NASA GIBS WMTS

## UI DESIGN SYSTEM

### Color Palette
- Backgrounds: #05080f (void), #0a0e17 (primary), #0d1321 (elevated), #111827 (surface), #1a2035 (overlay)
- Cyan: #00f0ff (active data), Amber: #f5a623 (caution), Red: #ff3333 (threat), Green: #00ff88 (nominal), Violet: #9b59b6 (unknown)
- Text: #e0e6ed (primary), #8899aa (secondary), #556677 (muted)
- Borders: rgba(0,240,255,0.08) subtle, rgba(0,240,255,0.25) active

### Typography
- Headers: Orbitron (Google Fonts)
- UI Body: Rajdhani
- Data Readouts: Share Tech Mono
- Logs/Code: JetBrains Mono

### Key UI Components
- Frameless window with custom title bar: [Icon] [AEGIS] [tagline] ...spacer... [About] [Settings] [-] [*] [X]
- Dockview panels: Globe (center), Feed List (left), Detail Panel (right), Timeline (bottom), Data Ticker, Status Bar
- CesiumJS globe with bloom post-processing, dark atmosphere, no skybox/sun/moon
- Radar sweep display (custom Canvas animation)
- Scan line overlay (subtle CRT effect via CSS)
- Alert system: INFO/CAUTION/WARNING/CRITICAL with toast notifications

### Layout
```
+--[TITLE BAR]------------------------------------------------[Controls]--+
| [FEEDS] | [3D GLOBE - CesiumJS]                    | [DETAIL PANEL]     |
|         | Dark globe, glowing markers, aircraft     | Context-sensitive  |
|         | tracks, military zones, satellites        | entity details     |
|         | [Globe Toolbar: Layers|Time|Filters]      |                    |
+---------+-------------------------------------------+--------------------+
| [TIMELINE SCRUBBER - D3.js zoomable with event markers]                  |
+--------------------------------------------------------------------------+
| [DATA TICKER: scrolling events, alerts, new sightings]                   |
+--------------------------------------------------------------------------+
| [STATUS: Engine:OK | Ollama:OK | Feeds:11/11 | GPU:67% | v1.0.0]        |
+--------------------------------------------------------------------------+
```

## EXISTING CODE TO INTEGRATE
- Python analyzers: /home/user/RAID/Development/Projects/00_github/uap-analysis/src/analyzers/ (19 files)
- Electron build reference: /home/user/RAID/Development/Projects/00_github/uap-invaders/package.json

## VIDEO FORENSICS
- exiftool-vendored for deep metadata (photo+video)
- exifr for fast photo EXIF in file browser
- fluent-ffmpeg + ffmpeg-static for frame extraction/thumbnails
- HTML5 video + requestVideoFrameCallback for frame-sync canvas overlays
- Multi-layer overlay: tracking boxes, trajectories, motion vectors, metadata text

## PYTHON BRIDGE (Electron <-> FastAPI)
- Electron spawns PyInstaller binary on random port
- PythonBridge class handles lifecycle, health checks, crash recovery
- REST: POST /api/analysis/start, GET /api/analysis/{id}/status, GET /api/analysis/{id}/result
- WebSocket: ws://127.0.0.1:{port}/ws/{task_id} for progress streaming
- All file paths relative with forward slashes, resolved against shared data dir

## QUALITY REQUIREMENTS
- No simulation/mocks — real API calls, real data processing
- Cross-platform: must work on macOS, Windows, Linux
- Security: CSP headers, contextIsolation, auth tokens, path sanitization
- Performance: 500+ aircraft at 60fps, bloom under 15% GPU overhead


---


# AEGIS Globe Rendering Research Report
**Date:** 2026-03-05
**Purpose:** Evaluate 3D globe/map rendering options for Palantir-style UAP intelligence platform in Electron

---

## 1. CANDIDATE ANALYSIS

### 1.1 CesiumJS

**npm:** `cesium@1.139.1` | Unpacked: ~75 MB | Modular: `@cesium/engine@23.0.1` (~23 MB) + `@cesium/widgets@14.4.1`
**License:** Apache 2.0 — fully open source, free for commercial and non-commercial use.

**Strengths:**
- Purpose-built for global-scale 3D geospatial visualization. The de facto standard.
- Built-in satellite imagery, terrain, 3D Tiles streaming (Cesium ion or self-hosted).
- First-class time-dynamic simulation: satellite orbits, flight paths, telemetry streaming.
- `camera.flyTo()` with easing functions, orbit animations, heading/pitch/roll control — cinematic out of the box.
- Post-processing pipeline: **Bloom**, Depth of Field, Lens Flare, Ambient Occlusion, Silhouettes via `PostProcessStageLibrary`.
- Custom data layers: GeoJSON, CZML (time-dynamic), KML, 3D Tiles, WMS/WMTS overlays.
- Proven in military/defense/intelligence applications (Palantir, DARPA, NASA, AWS OSML).
- Runs in Electron without plugins (pure WebGL + WASM). AWS has a reference Electron+Cesium+React app.
- `atmosphereBrightnessShift: -1.0` for full darkness + custom imagery for dark base map.

**Weaknesses:**
- Large bundle (~75 MB full, ~23 MB engine-only with tree-shaking).
- Cesium ion (hosted tile service) free tier is limited. But CesiumJS works WITHOUT ion — you can use free tile providers (OpenStreetMap, Stamen, Natural Earth, Mapbox) directly.
- Dark theme requires manual configuration (not a single toggle) — darken atmosphere, swap imagery provider to dark tiles.
- Memory-heavy: 200-400 MB RAM for a full globe scene with terrain.

**AEGIS Requirements Scorecard:**
| Requirement | Support |
|---|---|
| 500+ real-time aircraft positions (5s updates) | YES — SampledPositionProperty, CZML, native flight tracker tutorial |
| Glowing pulsing UAP markers | YES — Bloom post-processing + billboard/point primitives with custom shaders |
| Animated arc lines (flight paths) | YES — PolylineGlowMaterialProperty, path interpolation |
| Weather radar overlay | YES — WMS/WMTS layers, custom imagery providers |
| Military airspace 3D volumes | YES — native 3D polygon extrusion, wall entities |
| Cinematic fly-to animations | YES — camera.flyTo(), lookAt(), orbit transforms |
| Dark background with glow | YES — atmosphere shift + bloom + dark tile provider |
| Offline/cached tiles | PARTIAL — custom tile providers, no built-in MBTiles, but can serve local tiles |

---

### 1.2 MapLibre GL JS

**npm:** `maplibre-gl@5.19.0` | Unpacked: ~43 MB
**License:** BSD 3-Clause — fully open source, no restrictions.

**Strengths:**
- 100% free, no API keys needed. Community fork of Mapbox GL JS.
- Globe projection added in v5.0.0 (Jan 2025) — true 3D globe view with atmosphere.
- GPU-accelerated vector rendering — millions of points, heatmaps, 3D buildings at 60fps.
- Dark styles available out of the box (CartoCDN Dark Matter, free tile providers).
- Offline support via `addProtocol()` — MBTiles, PMTiles, local tile servers.
- Small learning curve. Huge ecosystem of plugins.
- Fastest FCP (0.8s) and zero Total Blocking Time in benchmarks.
- `flyTo()`, `easeTo()`, `rotateTo()` camera animations built in.

**Weaknesses:**
- Globe view is relatively new (v5) — not as mature as CesiumJS for 3D globe features.
- No native time-dynamic data support — you build that yourself.
- No post-processing pipeline (no bloom/glow effects without external shaders).
- 3D polygon extrusion exists for buildings but no true volumetric airspace rendering.
- No built-in CZML/KML support.
- Primarily a 2D map engine with globe projection bolted on — not a true 3D engine.

**AEGIS Requirements Scorecard:**
| Requirement | Support |
|---|---|
| 500+ real-time aircraft positions | YES — with manual data update loop |
| Glowing pulsing UAP markers | PARTIAL — CSS/canvas-based, no native bloom |
| Animated arc lines | PARTIAL — with deck.gl overlay or custom implementation |
| Weather radar overlay | YES — raster tile layers |
| Military airspace 3D volumes | NO — 2.5D extrusion only, not true 3D volumes |
| Cinematic fly-to animations | YES — flyTo() with easing |
| Dark background with glow | PARTIAL — dark tiles yes, glow effects no |
| Offline/cached tiles | YES — MBTiles, PMTiles, addProtocol() |

---

### 1.3 Three.js Custom Globe (three-globe / globe.gl)

**npm:** `three-globe@2.45.0` (~24 MB) | `globe.gl@2.45.0` (~38 MB) | `three@0.183.2` (~36 MB)
**License:** MIT — no restrictions.

**Strengths:**
- Full creative control — custom shaders, glow, scan lines, pulse animations.
- Built-in support for points, arcs, polygons, heatmaps, hex bins, labels.
- Dark background is the default — space black with optional atmosphere glow.
- Lightweight rendering — the globe itself is just a textured sphere.
- Perfect for the "War Games / NORAD" cinematic aesthetic.
- `react-globe.gl@2.37.0` available for React integration.
- Performance option to merge point meshes into single Three.js object.

**Weaknesses:**
- No real map data — it's a visualization globe, not a GIS system.
- No satellite imagery, no terrain, no street-level detail.
- No tile system — you texture the globe with a single image or custom geometry.
- No flyTo/camera animation API — you build it with Three.js camera controls.
- No weather overlay, no WMS/WMTS, no GeoJSON styling.
- Building anything beyond basic globe visualization requires significant Three.js expertise.
- Not suitable as a primary mapping solution — it's a data viz tool.

**AEGIS Requirements Scorecard:**
| Requirement | Support |
|---|---|
| 500+ real-time aircraft positions | YES — point mesh merging for perf |
| Glowing pulsing UAP markers | YES — custom shaders, bloom, emissive materials |
| Animated arc lines | YES — built-in arc layer with animation |
| Weather radar overlay | NO — no tile/raster layer system |
| Military airspace 3D volumes | PARTIAL — manual Three.js geometry |
| Cinematic fly-to animations | PARTIAL — manual Three.js camera work |
| Dark background with glow | YES — native dark aesthetic |
| Offline/cached tiles | N/A — no tile system |

---

### 1.4 deck.gl

**npm:** `deck.gl@9.2.11` (~5 MB)
**License:** MIT — no restrictions.

**Strengths:**
- Purpose-built for large-scale data visualization on maps.
- ArcLayer, ScatterplotLayer, HexagonLayer, HeatmapLayer, IconLayer — all built in.
- Handles 1M+ data points at 60fps. 500 aircraft is trivial.
- Interleaves with MapLibre GL JS — renders deck.gl layers directly in MapLibre's WebGL context.
- Small bundle size (~5 MB).
- Actively maintained by the vis.gl community (originally Uber Engineering).

**Weaknesses:**
- NOT a standalone globe/map — it's a data layer engine that sits on top of a base map.
- Requires MapLibre, Mapbox, or Google Maps as the underlying renderer.
- No post-processing (bloom, glow) — that's the base map's job.
- No camera animation API — delegates to the base map.

**Verdict:** Excellent data layer complement, not a standalone solution. Best paired with MapLibre or CesiumJS.

---

### 1.5 Globe.gl

**npm:** `globe.gl@2.45.0` (~38 MB)
**License:** MIT

This is a convenience wrapper around `three-globe`. Same strengths and weaknesses as Three.js Custom Globe above, with a simpler API. Good for quick prototypes. Not suitable as a primary GIS/mapping solution for AEGIS. Lacks tile systems, real cartographic data, and GIS features.

---

## 2. RECOMMENDATION

### Primary: CesiumJS — The Only Real Contender

For a Palantir-style tactical intelligence platform, **CesiumJS is the clear winner**. Here's why:

1. **It's what Palantir actually uses.** CesiumJS is the engine behind military/intelligence geospatial platforms. It was literally built for this use case.

2. **Time-dynamic data is native.** CZML format handles moving aircraft, interpolated positions, time-series sightings. You don't build this from scratch.

3. **3D airspace volumes, terrain, satellite imagery** — all built in. MapLibre can't do volumetric airspace. Globe.gl can't do terrain.

4. **Post-processing pipeline** gives you bloom/glow on specific entities without writing custom shaders.

5. **Camera animations** (flyTo, orbit, lookAt) are first-class API calls with easing, not manual Three.js camera math.

6. **Apache 2.0** — fully free for an open-source desktop app. No Cesium ion account required if you use free tile providers.

### Secondary Enhancement: Globe.gl for the "Hero" View

For a cinematic intro screen or a dedicated "threat overview" panel that doesn't need GIS precision, **globe.gl** gives you the War Games aesthetic with minimal code. Glowing arcs, pulsing dots, dark space background. Use it as a secondary visualization, not the primary map.

### Data Layer Boost: deck.gl (Optional)

If you need to render massive datasets (heatmaps of 100K+ sightings, hex-binned density maps), **deck.gl** can overlay on CesiumJS or run standalone in a secondary panel. But for 500 aircraft + a few thousand sighting markers, CesiumJS handles it natively.

### What NOT to Choose

- **MapLibre GL JS** — Great map engine, but globe view is immature, no post-processing, no volumetric airspace. It's a map, not a command center globe.
- **Three.js custom globe** — Maximum creative freedom, but you'd spend months rebuilding what CesiumJS gives you out of the box. Not practical.

---

## 3. NPM PACKAGES AND VERSIONS

```json
{
  "dependencies": {
    "cesium": "^1.139.1",
    "globe.gl": "^2.45.0",
    "three": "^0.183.2"
  },
  "optionalDependencies": {
    "deck.gl": "^9.2.11"
  }
}
```

Use `cesium` (full package) for simplicity, or `@cesium/engine@23.0.1` + `@cesium/widgets@14.4.1` for a leaner build with tree-shaking.

---

## 4. SKELETON CODE — CESIUM IN ELECTRON WITH DARK THEME

### main.js (Electron Main Process)
```javascript
const { app, BrowserWindow } = require('electron');
const path = require('path');

function createWindow() {
  const win = new BrowserWindow({
    width: 1920,
    height: 1080,
    frame: false,
    backgroundColor: '#000000',
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false
    }
  });

  win.loadFile('index.html');
  win.webContents.on('did-finish-load', () => {
    win.webContents.setZoomFactor(1);
  });
}

app.whenReady().then(createWindow);
app.on('window-all-closed', () => app.quit());
```

### index.html
```html
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <title>AEGIS Command</title>
  <link rel="stylesheet" href="node_modules/cesium/Build/Cesium/Widgets/widgets.css">
  <style>
    * { margin: 0; padding: 0; box-sizing: border-box; }
    html, body, #cesiumContainer {
      width: 100%; height: 100%;
      background: #000;
      overflow: hidden;
    }
    /* Hide Cesium default UI chrome for tactical look */
    .cesium-viewer-bottom,
    .cesium-viewer-animationContainer,
    .cesium-viewer-timelineContainer,
    .cesium-viewer-fullscreenContainer { display: none !important; }
    /* Custom HUD overlay */
    #hud-overlay {
      position: absolute; top: 0; left: 0; right: 0;
      padding: 12px 20px;
      font-family: 'Courier New', monospace;
      color: #00ffd5;
      font-size: 13px;
      text-shadow: 0 0 8px rgba(0, 255, 213, 0.6);
      pointer-events: none;
      z-index: 100;
    }
  </style>
</head>
<body>
  <div id="cesiumContainer"></div>
  <div id="hud-overlay">
    AEGIS COMMAND // GLOBAL THREAT MONITOR // <span id="clock"></span>
  </div>
  <script src="node_modules/cesium/Build/Cesium/Cesium.js"></script>
  <script src="renderer.js"></script>
</body>
</html>
```

### renderer.js
```javascript
// No Cesium ion token needed — using free tile providers
Cesium.Ion.defaultAccessToken = undefined;

const viewer = new Cesium.Viewer('cesiumContainer', {
  // Use free dark imagery instead of Cesium ion
  baseLayer: new Cesium.ImageryLayer(
    new Cesium.UrlTemplateImageryProvider({
      // Dark CartoDB tiles — free, no API key
      url: 'https://basemaps.cartocdn.com/dark_nolabels/{z}/{x}/{y}.png',
      credit: 'CartoDB Dark Matter'
    })
  ),
  baseLayerPicker: false,
  geocoder: false,
  homeButton: false,
  sceneModePicker: false,
  navigationHelpButton: false,
  animation: false,
  timeline: false,
  fullscreenButton: false,
  vrButton: false,
  selectionIndicator: false,
  infoBox: false,
  requestRenderMode: false, // continuous rendering for animations
  maximumRenderTimeChange: Infinity
});

// ── DARK ATMOSPHERE ──
const scene = viewer.scene;
scene.backgroundColor = Cesium.Color.BLACK;
scene.globe.baseColor = Cesium.Color.BLACK;
scene.globe.showGroundAtmosphere = false;
scene.skyAtmosphere.show = false;
scene.sun.show = false;
scene.moon.show = false;
scene.skyBox.show = false;
scene.fog.enabled = false;

// ── BLOOM / GLOW POST-PROCESSING ──
scene.postProcessStages.bloom.enabled = true;
scene.postProcessStages.bloom.uniforms.brightness = 0.05;
scene.postProcessStages.bloom.uniforms.contrast = 128;
scene.postProcessStages.bloom.uniforms.glowOnly = false;
scene.postProcessStages.bloom.uniforms.delta = 1.5;
scene.postProcessStages.bloom.uniforms.sigma = 3.0;
scene.postProcessStages.bloom.uniforms.stepSize = 2.0;

// ── CINEMATIC INITIAL CAMERA POSITION ──
viewer.camera.flyTo({
  destination: Cesium.Cartesian3.fromDegrees(-98.5, 39.8, 12000000), // US overview
  orientation: {
    heading: Cesium.Math.toRadians(0),
    pitch: Cesium.Math.toRadians(-90),
    roll: 0
  },
  duration: 3,
  easingFunction: Cesium.EasingFunction.CUBIC_IN_OUT
});

// ── UAP SIGHTING MARKERS (Pulsing Glow) ──
function addUAPSighting(lon, lat, label) {
  viewer.entities.add({
    position: Cesium.Cartesian3.fromDegrees(lon, lat, 500),
    point: {
      pixelSize: 12,
      color: Cesium.Color.fromCssColorString('#ff003c'),
      outlineColor: Cesium.Color.fromCssColorString('#ff003c').withAlpha(0.3),
      outlineWidth: 6,
      heightReference: Cesium.HeightReference.RELATIVE_TO_GROUND,
      disableDepthTestDistance: Number.POSITIVE_INFINITY
    },
    label: {
      text: label,
      font: '11px Courier New',
      fillColor: Cesium.Color.fromCssColorString('#ff003c'),
      outlineColor: Cesium.Color.BLACK,
      outlineWidth: 2,
      style: Cesium.LabelStyle.FILL_AND_OUTLINE,
      pixelOffset: new Cesium.Cartesian2(0, -20),
      disableDepthTestDistance: Number.POSITIVE_INFINITY
    }
  });
}

// Example sightings
addUAPSighting(-118.2, 34.0, 'UAP-2024-0312');
addUAPSighting(-87.6, 41.8, 'UAP-2024-0445');
addUAPSighting(-73.9, 40.7, 'UAP-2024-0518');

// ── AIRCRAFT TRACKING (Real-time positions) ──
const aircraftEntities = new Map();

function updateAircraft(aircraftList) {
  // aircraftList = [{ id, callsign, lon, lat, alt, heading }]
  aircraftList.forEach(ac => {
    const pos = Cesium.Cartesian3.fromDegrees(ac.lon, ac.lat, ac.alt);
    if (aircraftEntities.has(ac.id)) {
      aircraftEntities.get(ac.id).position = pos;
    } else {
      const entity = viewer.entities.add({
        position: pos,
        point: {
          pixelSize: 6,
          color: Cesium.Color.fromCssColorString('#00ffd5'),
          disableDepthTestDistance: Number.POSITIVE_INFINITY
        },
        label: {
          text: ac.callsign,
          font: '9px Courier New',
          fillColor: Cesium.Color.fromCssColorString('#00ffd5').withAlpha(0.7),
          pixelOffset: new Cesium.Cartesian2(10, 0),
          disableDepthTestDistance: Number.POSITIVE_INFINITY
        }
      });
      aircraftEntities.set(ac.id, entity);
    }
  });
}

// ── ANIMATED ARC LINES (connections between sightings) ──
function addArc(startLon, startLat, endLon, endLat) {
  viewer.entities.add({
    polyline: {
      positions: Cesium.Cartesian3.fromDegreesArrayHeights([
        startLon, startLat, 0,
        (startLon + endLon) / 2, (startLat + endLat) / 2, 500000, // arc apex
        endLon, endLat, 0
      ]),
      width: 2,
      material: new Cesium.PolylineGlowMaterialProperty({
        glowPower: 0.3,
        color: Cesium.Color.fromCssColorString('#00ffd5').withAlpha(0.6)
      }),
      clampToGround: false
    }
  });
}

addArc(-118.2, 34.0, -73.9, 40.7);
addArc(-87.6, 41.8, -73.9, 40.7);

// ── MILITARY RESTRICTED AIRSPACE (3D volume) ──
function addRestrictedAirspace(coords, name, minAlt, maxAlt) {
  viewer.entities.add({
    polygon: {
      hierarchy: Cesium.Cartesian3.fromDegreesArray(coords),
      height: minAlt,
      extrudedHeight: maxAlt,
      material: Cesium.Color.fromCssColorString('#ff003c').withAlpha(0.08),
      outline: true,
      outlineColor: Cesium.Color.fromCssColorString('#ff003c').withAlpha(0.3),
      outlineWidth: 1
    },
    label: {
      text: name,
      font: '10px Courier New',
      fillColor: Cesium.Color.fromCssColorString('#ff003c').withAlpha(0.5),
      position: Cesium.Cartesian3.fromDegrees(coords[0], coords[1], maxAlt)
    }
  });
}

// Example: Area 51 restricted zone
addRestrictedAirspace(
  [-116.0, 37.3, -115.5, 37.3, -115.5, 37.0, -116.0, 37.0],
  'R-4808N', 0, 30000
);

// ── FLY-TO ON CLICK ──
viewer.screenSpaceEventHandler.setInputAction((click) => {
  const picked = viewer.scene.pick(click.position);
  if (Cesium.defined(picked) && picked.id && picked.id.position) {
    const pos = picked.id.position.getValue
      ? picked.id.position.getValue(viewer.clock.currentTime)
      : picked.id.position;
    viewer.camera.flyTo({
      destination: Cesium.Cartesian3.fromDegrees(
        Cesium.Math.toDegrees(Cesium.Cartographic.fromCartesian(pos).longitude),
        Cesium.Math.toDegrees(Cesium.Cartographic.fromCartesian(pos).latitude),
        150000
      ),
      orientation: {
        heading: 0,
        pitch: Cesium.Math.toRadians(-45),
        roll: 0
      },
      duration: 2,
      easingFunction: Cesium.EasingFunction.CUBIC_IN_OUT
    });
  }
}, Cesium.ScreenSpaceEventType.LEFT_CLICK);

// ── HUD CLOCK ──
setInterval(() => {
  document.getElementById('clock').textContent =
    new Date().toISOString().replace('T', ' ').slice(0, 19) + ' UTC';
}, 1000);
```

---

## 5. PERFORMANCE EXPECTATIONS

| Metric | Expected Value |
|---|---|
| Initial load (Electron cold start) | 3-5 seconds |
| Globe render with dark tiles | 1-2 seconds after load |
| 500 aircraft point entities at 5s update | 60fps, <50MB additional RAM |
| 2,000 UAP sighting markers (static) | 60fps, negligible impact |
| 50 animated arc polylines with glow | 55-60fps |
| Bloom post-processing active | ~10-15% GPU overhead |
| Total RAM usage (globe + data layers) | 300-500 MB in Electron |
| Fly-to animation | Smooth 60fps with easing |

CesiumJS was benchmarked rendering 1M+ points with 3D Tiles. 500 aircraft is well within comfortable limits. The bloom post-processing is the most expensive visual effect but stays under 15% GPU overhead on modern hardware.

---

## 6. LICENSING SUMMARY

| Package | License | Commercial Use | Cost |
|---|---|---|---|
| `cesium` | Apache 2.0 | YES | FREE |
| `globe.gl` | MIT | YES | FREE |
| `three` | MIT | YES | FREE |
| `deck.gl` | MIT | YES | FREE |
| `maplibre-gl` | BSD 3-Clause | YES | FREE |
| CartoDB Dark Matter tiles | CC BY 3.0 | YES | FREE with attribution |
| OpenStreetMap tiles | ODbL | YES | FREE with attribution |

**Cesium ion** (hosted tile service) has a free tier with limited usage. But it is NOT required. CesiumJS runs with any tile provider. For AEGIS, use CartoDB Dark Matter tiles (free, dark theme, no API key) or host your own tiles with MBTiles/PMTiles for offline capability.

**No licensing risk for a free open-source desktop app.** All recommended packages are permissive open-source.

---

## 7. TILE PROVIDERS FOR DARK TACTICAL THEME (No API Key Required)

| Provider | URL Template | Style |
|---|---|---|
| CartoDB Dark Matter (no labels) | `https://basemaps.cartocdn.com/dark_nolabels/{z}/{x}/{y}.png` | Pure dark |
| CartoDB Dark Matter (labels) | `https://basemaps.cartocdn.com/dark_all/{z}/{x}/{y}.png` | Dark + labels |
| Stamen Toner | `https://tiles.stadiamaps.com/tiles/stamen_toner/{z}/{x}/{y}.png` | High contrast B&W |
| ESRI World Imagery (dark) | Uses ESRI REST API | Satellite (dark at night) |
| Natural Earth (offline) | Local raster file | Simple country outlines |

For true offline support, download a Natural Earth GeoTIFF or generate MBTiles from OpenStreetMap data and serve locally within the Electron app.

---

## FINAL VERDICT

**Use CesiumJS as the primary globe engine.** It handles every AEGIS requirement natively. Pair with CartoDB Dark Matter tiles for the tactical dark aesthetic. Use the bloom post-processing pipeline for glowing data points. Optionally add a globe.gl "hero view" for cinematic intro screens.

Do not split the architecture across multiple map engines. CesiumJS alone covers aircraft tracking, UAP markers, animated arcs, 3D airspace volumes, weather overlays, fly-to animations, and offline tiles. Adding MapLibre or deck.gl creates unnecessary complexity for this use case.


---


# AEGIS Architecture Research: Electron + Python Backend

**Date:** 2026-03-05
**Researcher:** Master Control
**Subject:** Palantir-style UAP intelligence platform - Electron frontend, Python analysis backend

---

## 1. ARCHITECTURE PATTERN RECOMMENDATION

### Analysis of All Three Options

#### Option A: Embedded Python Server (FastAPI on localhost)
- Electron spawns a FastAPI/uvicorn server on startup
- Communication via REST + WebSocket on localhost
- Electron manages server lifecycle (start, health check, restart, shutdown)

**Port Discovery:**
```javascript
// In main process
const net = require('net');
function getAvailablePort() {
  return new Promise((resolve) => {
    const server = net.createServer();
    server.listen(0, () => {
      const port = server.address().port;
      server.close(() => resolve(port));
    });
  });
}
```

**Server Crash Handling:**
- Health check ping every 5 seconds via HTTP GET `/health`
- If 3 consecutive failures, restart the server process
- Queue pending requests and replay after restart
- Notify renderer via IPC that server restarted

**Pros:**
- Natural fit for WebSocket real-time progress (analyzers push updates)
- Single server handles all 19 analyzers concurrently via async
- FastAPI's native async + background tasks handle long-running analyses perfectly
- Clean REST API is testable independently of Electron
- WebSocket multiplexing means one connection handles all 19 analyzer progress streams

**Cons:**
- Must manage server lifecycle carefully
- Port conflicts possible (mitigated by dynamic port allocation)
- Slightly more complex startup sequence

#### Option B: Child Process Per Analysis
- `child_process.spawn('python', ['run_analysis.py', '--type', 'motion', '--input', '/path/to/file'])`
- stdout for progress JSON lines, stderr for errors

**Pros:**
- Simplest to implement
- Natural process isolation (one crash doesn't kill others)

**Cons:**
- 19 concurrent analyses = 19 Python processes = 19x Python interpreter overhead
- Each process loads OpenCV/PyTorch independently (massive memory waste)
- No shared model cache between analyses
- Python path discovery is a nightmare cross-platform
- Progress reporting via stdout is fragile (buffering issues, mixed output)
- Windows has different process spawning behavior

#### Option C: PyInstaller Sidecar Binary
- Pre-compiled Python into standalone executable
- Runs alongside Electron, communicates via IPC/named pipes

**Pros:**
- No Python installation needed
- Clean separation of concerns

**Cons:**
- PyInstaller bundles are enormous (PyTorch alone = 1.8 GB, plus OpenCV 80 MB, NumPy 42 MB)
- Cross-compilation with PyInstaller is not supported (must build on each target OS)
- Named pipes are platform-specific (Unix domain sockets vs Windows named pipes)
- Debugging compiled Python is painful
- Still need a server pattern inside the binary for concurrent analyses

### RECOMMENDED: Option A - Embedded FastAPI Server (Hybrid)

**The clear winner for AEGIS.** Here's why:

1. **19 heavy analyzers** that run 30s-minutes each need concurrent execution. A single FastAPI server with async workers handles this natively. Spawning 19 separate Python processes would eat 30+ GB RAM loading PyTorch 19 times.

2. **Real-time progress** is WebSocket's bread and butter. Each analysis gets a WebSocket channel. The frontend subscribes to progress events. This is exactly what WebSocket was built for.

3. **Cross-platform consistency.** A localhost HTTP server works identically on macOS, Windows, and Linux. No platform-specific IPC gymnastics.

4. **PyTorch model sharing.** A single server process loads models once into GPU/CPU memory. All 19 analyzers share the loaded models. This is critical for memory efficiency.

5. **Output flexibility.** REST endpoints can return JSON metadata AND serve enhanced video files. WebSocket handles progress. Clean separation.

**Hybrid enhancement:** For video output generation (which is CPU-bound and blocks the event loop), use Python's `concurrent.futures.ProcessPoolExecutor` within the FastAPI server to offload heavy frame processing to worker processes that inherit the loaded models.

---

## 2. IPC MESSAGE PROTOCOL SPECIFICATION

### Transport Layer

| Channel | Protocol | Purpose |
|---------|----------|---------|
| Control | REST (HTTP) | Start/stop analyses, get results, manage sightings |
| Progress | WebSocket | Real-time progress updates, log streaming |
| Health | REST (HTTP) | Server health checks from Electron |

### Base URL
```
http://127.0.0.1:{dynamic_port}
ws://127.0.0.1:{dynamic_port}/ws
```

### REST Endpoints

```
POST   /api/analysis/start          Start an analysis run
GET    /api/analysis/{id}/status    Get analysis status
GET    /api/analysis/{id}/result    Get analysis results
POST   /api/analysis/{id}/cancel    Cancel running analysis
GET    /api/analysis/types          List available analyzers

POST   /api/media/import            Import media file
GET    /api/media/{id}              Get media metadata
GET    /api/media/{id}/file         Serve media file
DELETE /api/media/{id}              Remove media

GET    /api/sightings               List sightings
POST   /api/sightings               Create sighting
GET    /api/sightings/{id}          Get sighting detail
PUT    /api/sightings/{id}          Update sighting
DELETE /api/sightings/{id}          Delete sighting

GET    /api/feeds                   List data feeds
POST   /api/feeds/refresh           Refresh feed data

GET    /health                      Health check
GET    /api/system/gpu              GPU availability info
```

### WebSocket Message Protocol

All messages are JSON with this envelope:

```json
{
  "type": "string",
  "id": "uuid",
  "timestamp": "ISO-8601",
  "payload": {}
}
```

#### Client -> Server Messages

```json
// Subscribe to analysis progress
{
  "type": "subscribe",
  "id": "msg-uuid",
  "timestamp": "2026-03-05T10:00:00Z",
  "payload": {
    "channel": "analysis",
    "analysis_id": "analysis-uuid"
  }
}

// Subscribe to all active analyses
{
  "type": "subscribe",
  "id": "msg-uuid",
  "timestamp": "2026-03-05T10:00:00Z",
  "payload": {
    "channel": "analysis_all"
  }
}

// Unsubscribe
{
  "type": "unsubscribe",
  "id": "msg-uuid",
  "timestamp": "2026-03-05T10:00:00Z",
  "payload": {
    "channel": "analysis",
    "analysis_id": "analysis-uuid"
  }
}
```

#### Server -> Client Messages

```json
// Analysis progress update
{
  "type": "analysis.progress",
  "id": "msg-uuid",
  "timestamp": "2026-03-05T10:00:05Z",
  "payload": {
    "analysis_id": "analysis-uuid",
    "analyzer": "motion_vector",
    "phase": "processing",
    "progress": 0.45,
    "current_frame": 1350,
    "total_frames": 3000,
    "eta_seconds": 32,
    "message": "Analyzing motion vectors in segment 3/7"
  }
}

// Analysis complete
{
  "type": "analysis.complete",
  "id": "msg-uuid",
  "timestamp": "2026-03-05T10:01:00Z",
  "payload": {
    "analysis_id": "analysis-uuid",
    "analyzer": "motion_vector",
    "duration_seconds": 55,
    "result_summary": {
      "anomalies_detected": 3,
      "confidence": 0.87,
      "output_files": ["enhanced_video.mp4", "heatmap.png"]
    }
  }
}

// Analysis error
{
  "type": "analysis.error",
  "id": "msg-uuid",
  "timestamp": "2026-03-05T10:00:30Z",
  "payload": {
    "analysis_id": "analysis-uuid",
    "analyzer": "motion_vector",
    "error_code": "GPU_OOM",
    "message": "CUDA out of memory. Falling back to CPU processing.",
    "recoverable": true
  }
}

// Server status
{
  "type": "server.status",
  "id": "msg-uuid",
  "timestamp": "2026-03-05T10:00:00Z",
  "payload": {
    "active_analyses": 3,
    "gpu_available": true,
    "gpu_memory_used_mb": 2048,
    "gpu_memory_total_mb": 8192,
    "cpu_percent": 45.2,
    "memory_percent": 62.1
  }
}

// Log streaming
{
  "type": "log",
  "id": "msg-uuid",
  "timestamp": "2026-03-05T10:00:05Z",
  "payload": {
    "level": "info",
    "source": "motion_vector",
    "message": "Loaded optical flow model (ResNet backbone)"
  }
}
```

### Analysis Start Request/Response

```json
// POST /api/analysis/start
// Request:
{
  "media_id": "media-uuid",
  "analyzers": ["motion_vector", "object_detection", "thermal_analysis"],
  "options": {
    "gpu_preferred": true,
    "output_enhanced_video": true,
    "confidence_threshold": 0.5,
    "frame_skip": 1
  }
}

// Response:
{
  "analysis_id": "analysis-uuid",
  "status": "queued",
  "analyzers_queued": 3,
  "estimated_duration_seconds": 180,
  "ws_channel": "analysis:analysis-uuid"
}
```

### Cross-Platform File Path Handling

All file paths in the protocol use **forward slashes** and are **relative to the app data directory**. The Python server and Electron app both resolve paths against their known app data root.

```json
// CORRECT - relative, forward slashes
{ "path": "media/imports/2026/03/video_001.mp4" }

// WRONG - absolute, backslashes
{ "path": "C:\\Users\\user\\AppData\\AEGIS\\media\\video_001.mp4" }
```

Both sides resolve:
```javascript
// Electron (Node.js)
const fullPath = path.join(appDataPath, relativePath);

// Python
full_path = app_data_path / PurePosixPath(relative_path)
```

---

## 3. DATABASE SCHEMA

```sql
-- AEGIS Database Schema
-- Engine: SQLite via better-sqlite3 (Node.js side)
-- The Python server does NOT touch the database directly.
-- All DB operations go through Electron's main process via IPC.

PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

-- ============================================================
-- SIGHTINGS - Core UAP case records
-- ============================================================
CREATE TABLE sightings (
    id              TEXT PRIMARY KEY,  -- UUID v4
    title           TEXT NOT NULL,
    description     TEXT,
    date_observed   TEXT,              -- ISO-8601 date
    time_observed   TEXT,              -- HH:MM:SS or null
    duration_seconds REAL,
    location_name   TEXT,
    latitude        REAL,
    longitude       REAL,
    altitude_meters REAL,
    source          TEXT,              -- 'manual', 'nuforc', 'mufon', 'import'
    source_url      TEXT,
    classification  TEXT,              -- 'unknown', 'identified', 'insufficient_data'
    shape           TEXT,              -- 'sphere', 'triangle', 'disc', 'tic-tac', 'orb', 'other'
    color           TEXT,
    size_estimate   TEXT,
    witness_count   INTEGER DEFAULT 1,
    credibility     REAL,              -- 0.0 - 1.0 computed score
    tags            TEXT,              -- JSON array of strings
    notes           TEXT,
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX idx_sightings_date ON sightings(date_observed);
CREATE INDEX idx_sightings_location ON sightings(latitude, longitude);
CREATE INDEX idx_sightings_classification ON sightings(classification);
CREATE INDEX idx_sightings_source ON sightings(source);

-- ============================================================
-- MEDIA - Video/photo files associated with sightings
-- ============================================================
CREATE TABLE media (
    id              TEXT PRIMARY KEY,  -- UUID v4
    sighting_id     TEXT,
    file_name       TEXT NOT NULL,
    file_path       TEXT NOT NULL,     -- Relative to app data dir
    file_size_bytes INTEGER,
    mime_type       TEXT NOT NULL,      -- 'video/mp4', 'image/jpeg', etc.
    media_type      TEXT NOT NULL,      -- 'video', 'image'
    width           INTEGER,
    height          INTEGER,
    duration_seconds REAL,             -- Video only
    frame_count     INTEGER,           -- Video only
    fps             REAL,              -- Video only
    codec           TEXT,
    hash_sha256     TEXT,              -- Deduplication
    is_reference    INTEGER DEFAULT 0, -- 1 = file stored in-place (not copied)
    thumbnail_path  TEXT,              -- Relative path to generated thumbnail
    metadata_json   TEXT,              -- EXIF/embedded metadata as JSON
    imported_at     TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (sighting_id) REFERENCES sightings(id) ON DELETE SET NULL
);

CREATE INDEX idx_media_sighting ON media(sighting_id);
CREATE INDEX idx_media_hash ON media(hash_sha256);
CREATE INDEX idx_media_type ON media(media_type);

-- ============================================================
-- ANALYSES - Analysis runs and results
-- ============================================================
CREATE TABLE analyses (
    id              TEXT PRIMARY KEY,  -- UUID v4
    media_id        TEXT NOT NULL,
    sighting_id     TEXT,
    analyzer_type   TEXT NOT NULL,     -- 'motion_vector', 'object_detection', etc.
    status          TEXT NOT NULL DEFAULT 'queued',  -- 'queued','running','complete','failed','cancelled'
    progress        REAL DEFAULT 0.0,  -- 0.0 - 1.0
    started_at      TEXT,
    completed_at    TEXT,
    duration_seconds REAL,
    gpu_used        INTEGER DEFAULT 0,
    error_message   TEXT,
    -- Results
    result_json     TEXT,              -- Full analysis result as JSON
    confidence      REAL,              -- Overall confidence 0.0 - 1.0
    anomaly_count   INTEGER DEFAULT 0,
    -- Output files
    output_video_path TEXT,            -- Enhanced video (relative path)
    output_files_json TEXT,            -- JSON array of {path, type, description}
    -- Config used
    options_json    TEXT,              -- Options passed at start
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (media_id) REFERENCES media(id) ON DELETE CASCADE,
    FOREIGN KEY (sighting_id) REFERENCES sightings(id) ON DELETE SET NULL
);

CREATE INDEX idx_analyses_media ON analyses(media_id);
CREATE INDEX idx_analyses_sighting ON analyses(sighting_id);
CREATE INDEX idx_analyses_type ON analyses(analyzer_type);
CREATE INDEX idx_analyses_status ON analyses(status);

-- ============================================================
-- ANNOTATIONS - User annotations on media (markers, regions, notes)
-- ============================================================
CREATE TABLE annotations (
    id              TEXT PRIMARY KEY,  -- UUID v4
    media_id        TEXT NOT NULL,
    analysis_id     TEXT,              -- Null if user-created, set if auto-generated
    annotation_type TEXT NOT NULL,     -- 'marker', 'region', 'timeline_note', 'bounding_box'
    label           TEXT,
    description     TEXT,
    -- Spatial (image/video frame coordinates, normalized 0-1)
    x               REAL,
    y               REAL,
    width           REAL,
    height          REAL,
    -- Temporal (video only)
    frame_start     INTEGER,
    frame_end       INTEGER,
    time_start      REAL,             -- Seconds
    time_end        REAL,             -- Seconds
    -- Style
    color           TEXT DEFAULT '#00ff00',
    -- Data
    data_json       TEXT,             -- Arbitrary annotation data
    is_auto         INTEGER DEFAULT 0,-- 1 = generated by analyzer
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at      TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (media_id) REFERENCES media(id) ON DELETE CASCADE,
    FOREIGN KEY (analysis_id) REFERENCES analyses(id) ON DELETE SET NULL
);

CREATE INDEX idx_annotations_media ON annotations(media_id);
CREATE INDEX idx_annotations_analysis ON annotations(analysis_id);

-- ============================================================
-- DATA_FEEDS - Cached external data feed entries
-- ============================================================
CREATE TABLE data_feeds (
    id              TEXT PRIMARY KEY,  -- UUID v4
    feed_source     TEXT NOT NULL,     -- 'nuforc', 'mufon', 'faa', 'adsb', 'satellite'
    feed_type       TEXT NOT NULL,     -- 'sighting_report', 'flight_track', 'weather', 'notam'
    title           TEXT,
    content         TEXT,
    url             TEXT,
    date_published  TEXT,
    latitude        REAL,
    longitude       REAL,
    raw_json        TEXT,              -- Original feed data
    is_read         INTEGER DEFAULT 0,
    is_bookmarked   INTEGER DEFAULT 0,
    linked_sighting_id TEXT,
    fetched_at      TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (linked_sighting_id) REFERENCES sightings(id) ON DELETE SET NULL
);

CREATE INDEX idx_feeds_source ON data_feeds(feed_source);
CREATE INDEX idx_feeds_date ON data_feeds(date_published);
CREATE INDEX idx_feeds_location ON data_feeds(latitude, longitude);

-- ============================================================
-- PROJECTS - Group sightings into investigation projects
-- ============================================================
CREATE TABLE projects (
    id              TEXT PRIMARY KEY,
    name            TEXT NOT NULL,
    description     TEXT,
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE project_sightings (
    project_id      TEXT NOT NULL,
    sighting_id     TEXT NOT NULL,
    added_at        TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (project_id, sighting_id),
    FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
    FOREIGN KEY (sighting_id) REFERENCES sightings(id) ON DELETE CASCADE
);

-- ============================================================
-- FULL-TEXT SEARCH (FTS5)
-- ============================================================
CREATE VIRTUAL TABLE sightings_fts USING fts5(
    title,
    description,
    location_name,
    notes,
    tags,
    content='sightings',
    content_rowid='rowid'
);

-- Triggers to keep FTS in sync
CREATE TRIGGER sightings_ai AFTER INSERT ON sightings BEGIN
    INSERT INTO sightings_fts(rowid, title, description, location_name, notes, tags)
    VALUES (new.rowid, new.title, new.description, new.location_name, new.notes, new.tags);
END;

CREATE TRIGGER sightings_ad AFTER DELETE ON sightings BEGIN
    INSERT INTO sightings_fts(sightings_fts, rowid, title, description, location_name, notes, tags)
    VALUES ('delete', old.rowid, old.title, old.description, old.location_name, old.notes, old.tags);
END;

CREATE TRIGGER sightings_au AFTER UPDATE ON sightings BEGIN
    INSERT INTO sightings_fts(sightings_fts, rowid, title, description, location_name, notes, tags)
    VALUES ('delete', old.rowid, old.title, old.description, old.location_name, old.notes, old.tags);
    INSERT INTO sightings_fts(rowid, title, description, location_name, notes, tags)
    VALUES (new.rowid, new.title, new.description, new.location_name, new.notes, new.tags);
END;

CREATE VIRTUAL TABLE feeds_fts USING fts5(
    title,
    content,
    content='data_feeds',
    content_rowid='rowid'
);

CREATE TRIGGER feeds_ai AFTER INSERT ON data_feeds BEGIN
    INSERT INTO feeds_fts(rowid, title, content) VALUES (new.rowid, new.title, new.content);
END;

CREATE TRIGGER feeds_ad AFTER DELETE ON data_feeds BEGIN
    INSERT INTO feeds_fts(feeds_fts, rowid, title, content) VALUES ('delete', old.rowid, old.title, old.content);
END;

-- ============================================================
-- APP SETTINGS - Key-value store for app configuration
-- ============================================================
CREATE TABLE settings (
    key             TEXT PRIMARY KEY,
    value           TEXT,
    updated_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Default settings
INSERT INTO settings (key, value) VALUES
    ('app.version', '1.0.0'),
    ('analysis.gpu_preferred', 'true'),
    ('analysis.max_concurrent', '3'),
    ('analysis.default_confidence_threshold', '0.5'),
    ('media.auto_thumbnail', 'true'),
    ('media.copy_on_import', 'true'),
    ('feeds.auto_refresh_minutes', '60');
```

---

## 4. PYTHON BUNDLING STRATEGY

### Recommended: Option B - PyInstaller Sidecar

After analyzing actual package sizes on this system:

| Package | Size |
|---------|------|
| PyTorch | 1.8 GB |
| OpenCV  | 80 MB |
| NumPy   | 42 MB |
| FastAPI + uvicorn | ~5 MB |
| Other deps | ~50 MB |
| Python runtime | ~30 MB |
| **Total (uncompressed)** | **~2.0 GB** |

**Why PyInstaller sidecar wins:**

1. **Zero user setup.** No "install Python 3.11 and run pip install..." wizard. The app just works.
2. **Version pinning.** You control exactly which Python, PyTorch, and OpenCV versions ship. No "works on my machine" issues.
3. **PyInstaller is already available** (v6.18.0 on this system).
4. **Size is acceptable.** 2 GB compressed to ~800 MB-1 GB is standard for ML-powered desktop apps. Photoshop is 4 GB. DaVinci Resolve is 3 GB. Users expect this for serious analysis tools.

**Cross-compilation reality:** PyInstaller cannot cross-compile. You must build on each target OS. This is solved with CI/CD:

```yaml
# GitHub Actions - build sidecar on each platform
jobs:
  build-python-sidecar:
    strategy:
      matrix:
        os: [ubuntu-latest, macos-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - run: pip install -r requirements.txt
      - run: pyinstaller aegis_server.spec
      - uses: actions/upload-artifact@v4
        with:
          name: sidecar-${{ matrix.os }}
          path: dist/aegis_server/
```

**PyInstaller spec file:**
```python
# aegis_server.spec
a = Analysis(
    ['aegis_server/main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('aegis_server/models', 'models'),        # Pre-trained model weights
        ('aegis_server/analyzers', 'analyzers'),
    ],
    hiddenimports=[
        'cv2', 'torch', 'numpy', 'fastapi', 'uvicorn',
        'uvicorn.logging', 'uvicorn.loops', 'uvicorn.loops.auto',
        'uvicorn.protocols', 'uvicorn.protocols.http',
        'uvicorn.protocols.http.auto', 'uvicorn.protocols.websockets',
        'uvicorn.protocols.websockets.auto', 'uvicorn.lifespan',
        'uvicorn.lifespan.on',
    ],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name='aegis_server',
    debug=False,
    strip=False,
    upx=True,
    console=False,     # No console window on Windows
)

coll = COLLECT(
    exe, a.binaries, a.datas,
    strip=False,
    upx=True,
    name='aegis_server',
)
```

**PyTorch size reduction:** Use `torch` CPU-only build for distribution (~400 MB instead of 1.8 GB). Users with NVIDIA GPUs can download the CUDA version through an in-app settings panel:

```bash
# CPU-only PyTorch for distribution builds
pip install torch --index-url https://download.pytorch.org/whl/cpu
# Reduces PyTorch from 1.8 GB to ~400 MB
```

**Revised size estimate with CPU-only torch:**

| Package | Size |
|---------|------|
| PyTorch (CPU) | 400 MB |
| OpenCV  | 80 MB |
| NumPy + others | 100 MB |
| Python runtime | 30 MB |
| **Total uncompressed** | **~610 MB** |
| **Compressed (UPX + zip)** | **~300-400 MB** |

This is very reasonable for a professional analysis tool.

---

## 5. BUILD SYSTEM CONFIGURATION

### electron-builder config with Python sidecar

```json
// electron-builder.config.json
{
  "appId": "com.aegis.uap-intelligence",
  "productName": "AEGIS",
  "directories": {
    "output": "dist",
    "buildResources": "build"
  },
  "files": [
    "src/**/*",
    "node_modules/**/*",
    "package.json"
  ],
  "extraResources": [
    {
      "from": "python-sidecar/${os}/",
      "to": "python-sidecar",
      "filter": ["**/*"]
    }
  ],
  "asarUnpack": [
    "node_modules/better-sqlite3/**/*"
  ],
  "mac": {
    "category": "public.app-category.utilities",
    "target": [
      { "target": "dmg", "arch": ["x64", "arm64"] }
    ],
    "icon": "build/icon.icns",
    "hardenedRuntime": true,
    "gatekeeperAssess": false,
    "entitlements": "build/entitlements.mac.plist",
    "entitlementsInherit": "build/entitlements.mac.plist",
    "extendInfo": {
      "NSCameraUsageDescription": "AEGIS needs camera access for live capture analysis",
      "NSMicrophoneUsageDescription": "AEGIS needs microphone for audio spectrum analysis"
    }
  },
  "win": {
    "target": [
      { "target": "nsis", "arch": ["x64"] }
    ],
    "icon": "build/icon.ico"
  },
  "nsis": {
    "oneClick": false,
    "perMachine": true,
    "allowToChangeInstallationDirectory": true,
    "installerIcon": "build/icon.ico",
    "installerSidebar": "build/installerSidebar.bmp"
  },
  "linux": {
    "target": [
      { "target": "AppImage", "arch": ["x64"] },
      { "target": "deb", "arch": ["x64"] }
    ],
    "icon": "build/icons",
    "category": "Science"
  },
  "publish": {
    "provider": "github",
    "owner": "your-org",
    "repo": "aegis"
  }
}
```

### Sidecar Directory Structure (pre-build)

```
python-sidecar/
  linux/
    aegis_server          # PyInstaller output for Linux
    ...bundled libs...
  darwin/
    aegis_server          # PyInstaller output for macOS
    ...bundled libs...
  win32/
    aegis_server.exe      # PyInstaller output for Windows
    ...bundled libs...
```

### Electron Main Process - Sidecar Launcher

```javascript
// src/main/python-bridge.js
const { app } = require('electron');
const path = require('path');
const { spawn } = require('child_process');
const net = require('net');

class PythonBridge {
  constructor() {
    this.process = null;
    this.port = null;
    this.healthCheckInterval = null;
    this.consecutiveFailures = 0;
  }

  getSidecarPath() {
    const platform = process.platform; // 'linux', 'darwin', 'win32'
    const exe = platform === 'win32' ? 'aegis_server.exe' : 'aegis_server';

    if (app.isPackaged) {
      return path.join(process.resourcesPath, 'python-sidecar', exe);
    } else {
      // Development: use system Python
      return null; // Signal to use `python -m aegis_server`
    }
  }

  async findAvailablePort() {
    return new Promise((resolve) => {
      const server = net.createServer();
      server.listen(0, '127.0.0.1', () => {
        const port = server.address().port;
        server.close(() => resolve(port));
      });
    });
  }

  async start() {
    this.port = await this.findAvailablePort();
    const sidecarPath = this.getSidecarPath();
    const appDataPath = path.join(app.getPath('userData'), 'data');

    const args = [
      '--port', String(this.port),
      '--data-dir', appDataPath,
    ];

    if (sidecarPath) {
      // Production: run compiled sidecar
      this.process = spawn(sidecarPath, args, {
        stdio: ['ignore', 'pipe', 'pipe'],
        windowsHide: true,
      });
    } else {
      // Development: run from source
      this.process = spawn('python', ['-m', 'aegis_server', ...args], {
        stdio: ['ignore', 'pipe', 'pipe'],
        cwd: path.join(__dirname, '../../python'),
        windowsHide: true,
      });
    }

    this.process.stderr.on('data', (data) => {
      console.error(`[Python] ${data.toString().trim()}`);
    });

    this.process.on('exit', (code) => {
      console.log(`[Python] Server exited with code ${code}`);
    });

    // Wait for server to be ready
    await this.waitForReady();

    // Start health monitoring
    this.startHealthCheck();

    return this.port;
  }

  async waitForReady(timeoutMs = 30000) {
    const start = Date.now();
    while (Date.now() - start < timeoutMs) {
      try {
        const res = await fetch(`http://127.0.0.1:${this.port}/health`);
        if (res.ok) return;
      } catch {}
      await new Promise((r) => setTimeout(r, 500));
    }
    throw new Error('Python server failed to start within timeout');
  }

  startHealthCheck() {
    this.healthCheckInterval = setInterval(async () => {
      try {
        const res = await fetch(`http://127.0.0.1:${this.port}/health`);
        if (res.ok) {
          this.consecutiveFailures = 0;
        } else {
          this.consecutiveFailures++;
        }
      } catch {
        this.consecutiveFailures++;
      }

      if (this.consecutiveFailures >= 3) {
        console.error('[Python] Server unresponsive. Restarting...');
        this.kill();
        await this.start();
      }
    }, 5000);
  }

  kill() {
    if (this.healthCheckInterval) {
      clearInterval(this.healthCheckInterval);
      this.healthCheckInterval = null;
    }
    if (this.process) {
      this.process.kill('SIGTERM');
      // Force kill after 5 seconds if still alive
      setTimeout(() => {
        if (this.process && !this.process.killed) {
          this.process.kill('SIGKILL');
        }
      }, 5000);
      this.process = null;
    }
  }
}

module.exports = { PythonBridge };
```

---

## 6. CROSS-PLATFORM FILE PATH STRATEGY

### App Data Locations

```javascript
// Electron provides this natively
const { app } = require('electron');

const paths = {
  // User data (database, settings)
  userData: app.getPath('userData'),
  // macOS:   ~/Library/Application Support/AEGIS/
  // Windows: C:\Users\<user>\AppData\Roaming\AEGIS\
  // Linux:   ~/.config/AEGIS/

  // Temp files (processing intermediates)
  temp: app.getPath('temp'),

  // Logs
  logs: app.getPath('logs'),
};
```

### Internal Directory Structure

```
{userData}/
  data/
    db/
      aegis.db              # SQLite database
      aegis.db-wal          # WAL journal
    media/
      imports/              # Imported media files (copied)
        {year}/
          {month}/
            {uuid}_{original_name}.mp4
      thumbnails/           # Auto-generated thumbnails
        {media_id}.jpg
      references/           # Symlinks/references to in-place files
    analysis_output/        # Analysis results
      {analysis_id}/
        enhanced_video.mp4
        heatmap.png
        motion_vectors.json
    models/                 # Downloaded ML models (GPU versions, etc.)
    feeds/                  # Cached feed data
    exports/                # User exports
  config/
    settings.json           # App settings (mirrors DB settings table)
  logs/
    aegis.log
    python_server.log
```

### File Handling Rules

1. **Large video files:** Give users the choice on import. Default: copy into app data. Option: "Reference in place" stores the original path and creates an entry with `is_reference=1`. Display a warning that moving/deleting the original will break the reference.

2. **Path normalization:** All internal paths stored with forward slashes, relative to `{userData}/data/`. Resolved at runtime using `path.join()` (Node) or `pathlib.PurePosixPath` (Python).

3. **Path passing to Python:** The Electron main process sends `--data-dir` to the Python server at startup. All REST/WebSocket messages use relative paths. Both sides resolve against the same root.

4. **Thumbnail generation:** On import, Electron extracts a thumbnail using ffmpeg (bundled via `ffmpeg-static` npm package) and stores it. This avoids needing the Python server for basic UI operations.

---

## 7. SECURITY CHECKLIST

### Process Spawning

- [ ] **Never construct shell commands from user input.** Use `spawn()` with argument arrays, never `exec()` with string interpolation.
- [ ] **Validate all file paths** before passing to Python server. Reject paths containing `..`, null bytes, or absolute paths outside the data directory.
- [ ] **Sidecar binary integrity.** On startup, verify the sidecar binary hash against a known-good value embedded in the Electron app. Prevents binary replacement attacks.
- [ ] **No shell: true.** Never pass `{ shell: true }` to `spawn()`. This prevents command injection even if args are somehow tainted.

### API Key Storage

```javascript
// Use Electron's safeStorage API (OS-level encryption)
const { safeStorage } = require('electron');

function storeApiKey(service, key) {
  if (safeStorage.isEncryptionAvailable()) {
    const encrypted = safeStorage.encryptString(key);
    // Store encrypted buffer in settings DB or file
    db.prepare('INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)')
      .run(`apikey.${service}`, encrypted.toString('base64'));
  }
}

function getApiKey(service) {
  const row = db.prepare('SELECT value FROM settings WHERE key = ?')
    .get(`apikey.${service}`);
  if (row && safeStorage.isEncryptionAvailable()) {
    const encrypted = Buffer.from(row.value, 'base64');
    return safeStorage.decryptString(encrypted);
  }
  return null;
}
```

### Network Security

- [ ] **Localhost only.** The FastAPI server binds to `127.0.0.1`, never `0.0.0.0`. This prevents network-accessible endpoints.
- [ ] **No CORS wildcard.** If CORS is needed (it shouldn't be for localhost), use explicit origin matching.
- [ ] **WebSocket origin check.** Verify the WebSocket connection origin matches the Electron app's expected origin.
- [ ] **Request authentication.** Generate a random token at startup, pass it to the Python server as `--auth-token`. All REST/WS requests must include this token in the `Authorization` header. This prevents other local processes from accessing the analysis server.

```javascript
// Generate auth token at startup
const crypto = require('crypto');
const authToken = crypto.randomBytes(32).toString('hex');
// Pass to sidecar: --auth-token <token>
// All fetch() calls include: Authorization: Bearer <token>
```

### File Path Sanitization

```javascript
const path = require('path');

function sanitizePath(userPath, baseDir) {
  // Resolve to absolute
  const resolved = path.resolve(baseDir, userPath);
  // Verify it's still within the base directory
  if (!resolved.startsWith(path.resolve(baseDir) + path.sep)) {
    throw new Error('Path traversal attempt detected');
  }
  // Reject null bytes
  if (userPath.includes('\0')) {
    throw new Error('Null byte in path');
  }
  return resolved;
}
```

### Content Security Policy

```javascript
// In main.js when creating BrowserWindow
const mainWindow = new BrowserWindow({
  webPreferences: {
    contextIsolation: true,        // REQUIRED
    nodeIntegration: false,        // REQUIRED
    sandbox: true,                 // REQUIRED (unless Linux sandbox issue)
    preload: path.join(__dirname, 'preload.js'),
  },
});

// Set CSP header
session.defaultSession.webRequest.onHeadersReceived((details, callback) => {
  callback({
    responseHeaders: {
      ...details.responseHeaders,
      'Content-Security-Policy': [
        "default-src 'self'; " +
        "script-src 'self'; " +
        "style-src 'self' 'unsafe-inline'; " +
        "img-src 'self' data: blob:; " +
        "media-src 'self' blob:; " +
        "connect-src 'self' ws://127.0.0.1:* http://127.0.0.1:*; " +
        "font-src 'self';"
      ]
    }
  });
});
```

### Additional Security Measures

- [ ] **Disable remote module.** Already deprecated but ensure `enableRemoteModule: false`.
- [ ] **No `shell.openExternal()` with unsanitized URLs.** Validate URLs before opening.
- [ ] **SQLite injection prevention.** Always use parameterized queries with `better-sqlite3` (it does this by default with `.prepare()`).
- [ ] **Dependency audit.** Run `npm audit` and `pip audit` in CI/CD pipeline.
- [ ] **Code signing.** Sign the Electron app and the PyInstaller binary on macOS (required for Gatekeeper) and Windows (recommended for SmartScreen).
- [ ] **Auto-update signature verification.** `electron-updater` verifies signatures by default when configured with code signing.

---

## 8. SUMMARY: RECOMMENDED ARCHITECTURE

```
+------------------------------------------------------------------+
|                        ELECTRON APP                               |
|                                                                   |
|  +------------------+    IPC     +---------------------------+    |
|  |  Renderer Process | <-------> |     Main Process          |    |
|  |  (React/Vue/HTML) |           |                           |    |
|  |                   |           |  - BrowserWindow mgmt     |    |
|  |  - Dashboard UI   |           |  - SQLite (better-sqlite3)|    |
|  |  - Video player   |           |  - File management        |    |
|  |  - Analysis views  |           |  - Python bridge          |    |
|  |  - Map view       |           |  - Auto-updater           |    |
|  |  - Feed reader    |           |  - safeStorage for keys   |    |
|  +------------------+           +-------------+-------------+    |
|                                               |                   |
+-----------------------------------------------|-------------------+
                                                |
                              spawn + health check + auth token
                                                |
                                +---------------v-----------------+
                                |     PYTHON SIDECAR (FastAPI)    |
                                |     PyInstaller compiled        |
                                |                                 |
                                |  - 19 analyzers                 |
                                |  - REST API for control         |
                                |  - WebSocket for progress       |
                                |  - OpenCV + PyTorch             |
                                |  - ProcessPoolExecutor workers  |
                                |  - Binds 127.0.0.1:{random}    |
                                +---------------------------------+
```

### Key Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Architecture | Embedded FastAPI server (PyInstaller sidecar) | Concurrent analysis, shared model memory, real-time progress via WebSocket |
| Python bundling | PyInstaller with CPU-only PyTorch | ~300-400 MB compressed, zero user setup, per-platform CI builds |
| IPC | REST + WebSocket on localhost | Cross-platform, debuggable, standard protocols |
| Database | SQLite via better-sqlite3 (Node side only) | Single file, WAL mode for concurrent reads, FTS5 for search |
| File storage | App data directory with relative paths | Forward-slash normalized, user choice to copy or reference |
| Security | Auth token, localhost-only, CSP, contextIsolation | Defense in depth, no exposed network surface |
| Build | electron-builder + extraResources for sidecar | Standard tooling, per-platform CI/CD for PyInstaller |
| GPU support | Ship CPU-only, optional CUDA download in-app | Keeps initial download small, supports all hardware |

---

**END OF RESEARCH DOCUMENT**


---


# AEGIS TACTICAL UI DESIGN SYSTEM
## Cinematic Intelligence Platform - Complete Design Reference

---

# TABLE OF CONTENTS

1. [Design Philosophy](#1-design-philosophy)
2. [Color Palette](#2-color-palette)
3. [Typography Stack](#3-typography-stack)
4. [CSS Design System Variables](#4-css-design-system-variables)
5. [Base Styles](#5-base-styles)
6. [Layout Architecture](#6-layout-architecture)
7. [HUD Elements](#7-hud-elements)
8. [Tactical Grid and Overlay Effects](#8-tactical-grid-and-overlay-effects)
9. [Animation Patterns](#9-animation-patterns)
10. [Component Specifications](#10-component-specifications)
11. [Real-Time Data Display Patterns](#11-real-time-data-display-patterns)
12. [Performance Guidelines](#12-performance-guidelines)
13. [Implementation Roadmap](#13-implementation-roadmap)

---

# 1. DESIGN PHILOSOPHY

## What Makes Palantir Look "Intelligence" vs "Generic Dashboard"

The difference between Palantir Gotham and a generic admin panel comes down to five principles:

**Information Density Without Chaos.** Bloomberg Terminal fits hundreds of data points per screen. Palantir does the same but with spatial hierarchy. Every pixel earns its place. White space is deliberate, not decorative.

**Contextual Revelation.** Palantir's workspace model shows exactly what's needed at each analysis stage. Detail panels slide in when an entity is selected. Timelines expand when temporal analysis begins. The UI breathes with the analyst's workflow rather than forcing a fixed layout.

**Dark Environments with Surgical Highlights.** The background is near-black. Data points glow. The analyst's eye is drawn to anomalies because the color system reserves bright tones for things that matter. A screen full of teal is useless. A single teal pulse on black means "look here."

**Connected Data, Visible Connections.** Animated lines between correlated entities. Pulsing nodes on a graph. The UI makes relationships visible, not just data points. This is what separates an intelligence platform from a spreadsheet.

**Military Precision in Typography.** Monospaced data readouts. ALL-CAPS labels. Consistent alignment grids. Everything looks like it belongs on a command center display because every character sits on an invisible grid.

## Cinematic References and What to Steal

| Film/System | What to Take | What to Avoid |
|---|---|---|
| **Palantir Gotham** | Multi-panel workspace, entity cards, link analysis graph, timeline scrubber | Over-complex menus, enterprise-y breadcrumbs |
| **Iron Man JARVIS** | Holographic layering, radial diagnostics, targeting reticles, transparent HUD overlays | Too much animation (this is a work tool) |
| **Arrival** | Clean geometric shapes, subtle gradients, muted palette with single accent | The "alien" aesthetic is too abstract |
| **Minority Report** | Gesture-driven feel, floating panels, scrubbing through time | Literal gesture UI (we're using mouse/keyboard) |
| **War Games WOPR** | CRT scan lines, monospaced readouts, blinking cursors, tension through simplicity | The actual 1983 resolution |
| **Prometheus Bridge** | Translucent panels, depth layering, circular displays | Excessive 3D (save GPU for the globe) |
| **Westworld Control Room** | Clean minimalism, map + sidebar layout, status indicators | Too sterile, needs more tactical edge |
| **Zero Dark Thirty** | Dense operational dashboards, classified document aesthetic | Boring government UI (too realistic kills the vibe) |

---

# 2. COLOR PALETTE

## Primary Backgrounds

```
--bg-void:          #05080f    /* Deepest black, behind everything */
--bg-primary:       #0a0e17    /* Main panel backgrounds */
--bg-secondary:     #0d1321    /* Elevated panels, cards */
--bg-tertiary:      #111827    /* Hover states, active panels */
--bg-surface:       #1a2035    /* Input fields, embedded areas */
```

## Accent Colors - The Signal System

Every color has a semantic meaning. Do not use these decoratively.

```
/* CYAN/TEAL - Primary accent. Active data, selected items, primary actions */
--accent-cyan:        #00f0ff
--accent-cyan-dim:    #00a8b3
--accent-cyan-glow:   rgba(0, 240, 255, 0.15)
--accent-cyan-bright: #33f5ff

/* AMBER/GOLD - Caution, warnings, secondary data, timestamps */
--accent-amber:       #f5a623
--accent-amber-dim:   #b87d1a
--accent-amber-glow:  rgba(245, 166, 35, 0.15)

/* RED - Threat, critical alerts, anomalies, errors */
--accent-red:         #ff3333
--accent-red-dim:     #cc2929
--accent-red-glow:    rgba(255, 51, 51, 0.2)
--accent-red-bright:  #ff5555

/* GREEN - Nominal, confirmed, safe, online status */
--accent-green:       #00ff88
--accent-green-dim:   #00b35f
--accent-green-glow:  rgba(0, 255, 136, 0.15)

/* VIOLET/PURPLE - Classified, anomalous, unknown category */
--accent-violet:      #a855f7
--accent-violet-dim:  #7c3aed
--accent-violet-glow: rgba(168, 85, 247, 0.15)

/* WHITE/SILVER - Labels, secondary text, borders */
--text-primary:       #e2e8f0
--text-secondary:     #94a3b8
--text-muted:         #475569
--text-label:         #64748b
```

## Border and Separator System

```
--border-primary:     rgba(0, 240, 255, 0.08)    /* Subtle panel edges */
--border-active:      rgba(0, 240, 255, 0.25)    /* Active/selected panels */
--border-alert:       rgba(255, 51, 51, 0.30)    /* Alert state borders */
--divider:            rgba(255, 255, 255, 0.04)  /* Horizontal rules */
```

## Color Usage Rules

1. **Background-to-accent ratio must be at least 85:15.** The screen should be mostly dark. Accents are surgical.
2. **Never use two bright accents adjacent.** Cyan next to green creates visual noise. Separate with dark space or muted tones.
3. **Red is reserved for threats and errors only.** If red appears, something is wrong. Do not use it for decoration.
4. **Amber is for things that need attention but are not critical.** Timestamps, pending analyses, caution states.
5. **Cyan is the "active intelligence" color.** Selected items, primary data streams, interactive elements.
6. **Green means "confirmed/nominal."** Online status, verified data, successful operations.
7. **Violet marks the unknown.** Unidentified objects, anomalous readings, unclassified data.

---

# 3. TYPOGRAPHY STACK

## Font Hierarchy

```css
/* DISPLAY - Headers, titles, major labels */
/* Orbitron: Geometric, squared, futuristic. Use for section headers and major UI titles. */
@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@400;500;600;700;800;900&display=swap');

/* UI TEXT - Body text, descriptions, general interface text */
/* Rajdhani: Angular, condensed, technical feel without being monospace. */
@import url('https://fonts.googleapis.com/css2?family=Rajdhani:wght@300;400;500;600;700&display=swap');

/* DATA - Numbers, coordinates, timestamps, readouts, logs */
/* Share Tech Mono: Monospaced, clean, feels like a military terminal. */
@import url('https://fonts.googleapis.com/css2?family=Share+Tech+Mono&display=swap');

/* CODE/LOGS - Raw data, system logs, debug output */
/* JetBrains Mono: Best monospace for dense data tables. */
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@300;400;500;600;700&display=swap');
```

## Font Loading Strategy

For an Electron app, bundle fonts locally instead of loading from Google Fonts. Download the WOFF2 files and load them with @font-face:

```css
@font-face {
  font-family: 'Orbitron';
  src: url('../fonts/Orbitron-Variable.woff2') format('woff2');
  font-weight: 400 900;
  font-display: swap;
}

@font-face {
  font-family: 'Rajdhani';
  src: url('../fonts/Rajdhani-Variable.woff2') format('woff2');
  font-weight: 300 700;
  font-display: swap;
}

@font-face {
  font-family: 'Share Tech Mono';
  src: url('../fonts/ShareTechMono-Regular.woff2') format('woff2');
  font-weight: 400;
  font-display: swap;
}

@font-face {
  font-family: 'JetBrains Mono';
  src: url('../fonts/JetBrainsMono-Variable.woff2') format('woff2');
  font-weight: 300 700;
  font-display: swap;
}
```

## Type Scale

```css
--font-display:     'Orbitron', 'Rajdhani', sans-serif;
--font-ui:          'Rajdhani', 'Inter', sans-serif;
--font-data:        'Share Tech Mono', 'JetBrains Mono', monospace;
--font-mono:        'JetBrains Mono', 'Fira Code', monospace;

--text-xs:    0.625rem;   /* 10px - Tiny labels, status bar */
--text-sm:    0.75rem;    /* 12px - Secondary data, metadata */
--text-base:  0.8125rem;  /* 13px - Primary UI text (dense) */
--text-md:    0.875rem;   /* 14px - Standard body text */
--text-lg:    1rem;       /* 16px - Section headers */
--text-xl:    1.25rem;    /* 20px - Panel titles */
--text-2xl:   1.5rem;     /* 24px - Major section headers */
--text-3xl:   2rem;       /* 32px - Hero displays, counters */

/* ALL labels and section headers should be uppercase with letter-spacing */
--tracking-tight:   0.02em;
--tracking-normal:  0.05em;
--tracking-wide:    0.1em;
--tracking-display: 0.15em;
```

## Typography Rules

1. **Labels are always uppercase** with `letter-spacing: 0.1em`. This is non-negotiable for the tactical feel.
2. **Numbers always use Share Tech Mono** or JetBrains Mono. Variable-width numbers in a data dashboard look amateur.
3. **Font sizes trend small.** Intelligence platforms are information-dense. 13px is the standard body size, not 16px.
4. **Line height for data is tight.** `line-height: 1.2` for data displays, `1.4` for readable text blocks.
5. **Orbitron is for display only.** Do not use it for body text or it will feel like a sci-fi movie prop instead of a tool.

---

# 4. CSS DESIGN SYSTEM VARIABLES

```css
:root {
  /* ===== BACKGROUNDS ===== */
  --bg-void:          #05080f;
  --bg-primary:       #0a0e17;
  --bg-secondary:     #0d1321;
  --bg-tertiary:      #111827;
  --bg-surface:       #1a2035;
  --bg-overlay:       rgba(5, 8, 15, 0.85);

  /* ===== ACCENTS ===== */
  --cyan:             #00f0ff;
  --cyan-50:          rgba(0, 240, 255, 0.5);
  --cyan-30:          rgba(0, 240, 255, 0.3);
  --cyan-15:          rgba(0, 240, 255, 0.15);
  --cyan-08:          rgba(0, 240, 255, 0.08);
  --cyan-dim:         #00a8b3;

  --amber:            #f5a623;
  --amber-50:         rgba(245, 166, 35, 0.5);
  --amber-15:         rgba(245, 166, 35, 0.15);
  --amber-dim:        #b87d1a;

  --red:              #ff3333;
  --red-50:           rgba(255, 51, 51, 0.5);
  --red-15:           rgba(255, 51, 51, 0.15);
  --red-dim:          #cc2929;

  --green:            #00ff88;
  --green-50:         rgba(0, 255, 136, 0.5);
  --green-15:         rgba(0, 255, 136, 0.15);
  --green-dim:        #00b35f;

  --violet:           #a855f7;
  --violet-50:        rgba(168, 85, 247, 0.5);
  --violet-15:        rgba(168, 85, 247, 0.15);

  /* ===== TEXT ===== */
  --text-primary:     #e2e8f0;
  --text-secondary:   #94a3b8;
  --text-muted:       #475569;
  --text-label:       #64748b;

  /* ===== BORDERS ===== */
  --border-subtle:    rgba(0, 240, 255, 0.06);
  --border-default:   rgba(0, 240, 255, 0.10);
  --border-active:    rgba(0, 240, 255, 0.25);
  --border-alert:     rgba(255, 51, 51, 0.30);

  /* ===== TYPOGRAPHY ===== */
  --font-display:     'Orbitron', sans-serif;
  --font-ui:          'Rajdhani', sans-serif;
  --font-data:        'Share Tech Mono', monospace;
  --font-mono:        'JetBrains Mono', monospace;

  /* ===== SPACING ===== */
  --space-xs:    4px;
  --space-sm:    8px;
  --space-md:    12px;
  --space-lg:    16px;
  --space-xl:    24px;
  --space-2xl:   32px;
  --space-3xl:   48px;

  /* ===== RADII ===== */
  --radius-sm:   2px;
  --radius-md:   4px;
  --radius-lg:   6px;
  --radius-xl:   8px;

  /* ===== SHADOWS & GLOWS ===== */
  --glow-cyan:    0 0 10px rgba(0, 240, 255, 0.3), 0 0 30px rgba(0, 240, 255, 0.1);
  --glow-amber:   0 0 10px rgba(245, 166, 35, 0.3), 0 0 30px rgba(245, 166, 35, 0.1);
  --glow-red:     0 0 10px rgba(255, 51, 51, 0.3), 0 0 30px rgba(255, 51, 51, 0.1);
  --glow-green:   0 0 10px rgba(0, 255, 136, 0.3), 0 0 30px rgba(0, 255, 136, 0.1);
  --glow-violet:  0 0 10px rgba(168, 85, 247, 0.3), 0 0 30px rgba(168, 85, 247, 0.1);

  --shadow-panel: 0 4px 24px rgba(0, 0, 0, 0.5), 0 0 1px rgba(0, 240, 255, 0.1);
  --shadow-elevated: 0 8px 48px rgba(0, 0, 0, 0.7), 0 0 1px rgba(0, 240, 255, 0.15);
  --shadow-inset: inset 0 1px 3px rgba(0, 0, 0, 0.4);

  /* ===== TRANSITIONS ===== */
  --transition-fast:   150ms ease;
  --transition-base:   250ms ease;
  --transition-slow:   400ms ease;
  --transition-smooth: 600ms cubic-bezier(0.16, 1, 0.3, 1);

  /* ===== Z-INDEX SCALE ===== */
  --z-base:       1;
  --z-panel:      10;
  --z-overlay:    100;
  --z-modal:      200;
  --z-toast:      300;
  --z-hud:        400;
  --z-scanline:   500;
}
```

---

# 5. BASE STYLES

```css
/* ===== RESET & BASE ===== */
*, *::before, *::after {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}

html {
  font-size: 16px;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  text-rendering: optimizeLegibility;
}

body {
  font-family: var(--font-ui);
  font-size: var(--text-base);
  font-weight: 500;
  color: var(--text-primary);
  background: var(--bg-void);
  line-height: 1.4;
  overflow: hidden; /* Electron app fills viewport */
  user-select: none; /* Prevent accidental text selection */
}

/* ===== SCROLLBAR STYLING ===== */
::-webkit-scrollbar {
  width: 6px;
  height: 6px;
}

::-webkit-scrollbar-track {
  background: transparent;
}

::-webkit-scrollbar-thumb {
  background: var(--cyan-15);
  border-radius: 3px;
}

::-webkit-scrollbar-thumb:hover {
  background: var(--cyan-30);
}

/* ===== SELECTION ===== */
::selection {
  background: var(--cyan-30);
  color: var(--text-primary);
}

/* ===== TEXT UTILITIES ===== */
.label {
  font-family: var(--font-ui);
  font-size: var(--text-xs);
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: var(--tracking-wide);
  color: var(--text-label);
}

.data-value {
  font-family: var(--font-data);
  font-size: var(--text-sm);
  color: var(--cyan);
  letter-spacing: var(--tracking-normal);
}

.heading-display {
  font-family: var(--font-display);
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: var(--tracking-display);
}

/* ===== PANEL BASE ===== */
.panel {
  background: var(--bg-secondary);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-panel);
  overflow: hidden;
}

.panel-header {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  padding: var(--space-sm) var(--space-md);
  background: rgba(0, 240, 255, 0.02);
  border-bottom: 1px solid var(--border-subtle);
}

.panel-header__title {
  font-family: var(--font-display);
  font-size: var(--text-xs);
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: var(--tracking-display);
  color: var(--text-secondary);
}

.panel-header__indicator {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--green);
  box-shadow: 0 0 6px var(--green-50);
}

.panel-body {
  padding: var(--space-md);
  overflow-y: auto;
  max-height: 100%;
}

/* ===== GLASSMORPHISM OVERLAY ===== */
.glass-panel {
  background: rgba(13, 19, 33, 0.75);
  backdrop-filter: blur(12px) saturate(150%);
  -webkit-backdrop-filter: blur(12px) saturate(150%);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-lg);
}

/* ===== STATUS BADGE ===== */
.status-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 2px 8px;
  border-radius: var(--radius-sm);
  font-family: var(--font-data);
  font-size: var(--text-xs);
  text-transform: uppercase;
  letter-spacing: var(--tracking-wide);
}

.status-badge--nominal {
  color: var(--green);
  background: var(--green-15);
  border: 1px solid rgba(0, 255, 136, 0.2);
}

.status-badge--caution {
  color: var(--amber);
  background: var(--amber-15);
  border: 1px solid rgba(245, 166, 35, 0.2);
}

.status-badge--critical {
  color: var(--red);
  background: var(--red-15);
  border: 1px solid rgba(255, 51, 51, 0.2);
}

.status-badge--unknown {
  color: var(--violet);
  background: var(--violet-15);
  border: 1px solid rgba(168, 85, 247, 0.2);
}

.status-badge__dot {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: currentColor;
  box-shadow: 0 0 4px currentColor;
}
```

---

# 6. LAYOUT ARCHITECTURE

## Recommended Library: flexlayout-react

**Why flexlayout-react over alternatives:**

| Library | Weekly Downloads | Stars | Verdict |
|---|---|---|---|
| **flexlayout-react** | ~36k | 1,187 | Best React integration, portal-based popouts, active maintenance |
| golden-layout | ~13k | 6,546 | Legacy. Developers recommend flexlayout for React projects |
| react-mosaic | ~26k | 4,654 | Good but less flexible tab/dock model |
| react-resizable-panels | High | 4,400+ | Simple splits only, no tabs/docking |

**flexlayout-react** provides:
- Tabbed panels that can be dragged between groups
- Horizontal and vertical splits
- Maximizable panels (double-click header)
- Portal-based popout windows (critical for multi-monitor setups in Electron)
- JSON-serializable layout state (save/restore analyst workspaces)
- Full CSS theming control

**Install:** `npm install flexlayout-react`

## Alternative: Pure CSS Grid (No Library)

If the app does not need drag-and-drop docking, a pure CSS Grid layout is lighter and more performant:

```css
.aegis-shell {
  display: grid;
  grid-template-columns: 280px 1fr 320px;
  grid-template-rows: 40px 1fr 48px 32px;
  grid-template-areas:
    "titlebar   titlebar    titlebar"
    "sidebar    globe       detail"
    "sidebar    feed        detail"
    "statusbar  statusbar   statusbar";
  width: 100vw;
  height: 100vh;
  background: var(--bg-void);
  overflow: hidden;
}

.titlebar    { grid-area: titlebar; }
.sidebar     { grid-area: sidebar; }
.globe       { grid-area: globe; }
.detail      { grid-area: detail; }
.feed        { grid-area: feed; }
.statusbar   { grid-area: statusbar; }
```

## Hybrid Approach (Recommended)

Use CSS Grid for the outer shell (titlebar, statusbar, sidebar frame) and flexlayout-react for the center workspace area. This gives fixed chrome around the edges with a fully flexible interior:

```
+------------------------------------------------------+
|                    TITLE BAR                          |  40px fixed
+----------+-----------------------------------+-------+
|          |                                   |       |
| SIDEBAR  |    flexlayout-react workspace     | DETAIL|
| 280px    |    (tabs, splits, docking)        | 320px |
| fixed    |                                   | fixed |
|          |    +----------+-----------+       |       |
|  Nav     |    |  Globe   | Timeline  |       | Entity|
|  Filters |    |  (tab)   |  (tab)    |       | Card  |
|  Quick   |    +----------+-----------+       |       |
|  Stats   |    |  Video   | Analysis  |       | Links |
|          |    |  (tab)   |  (tab)    |       |       |
+----------+-----------------------------------+-------+
|                    DATA FEED TICKER                   |  48px fixed
+------------------------------------------------------+
|                    STATUS BAR                         |  32px fixed
+------------------------------------------------------+
```

## Panel Types and Their Positions

| Panel | Default Position | Size | Resizable | Content |
|---|---|---|---|---|
| **Title Bar** | Top, full width | 40px height | No | App name, classification level, global search, window controls |
| **Sidebar** | Left | 280px width | Yes (220-400px) | Navigation, filters, quick stats, mini radar |
| **Globe View** | Center workspace | Fills available | Yes (via flexlayout) | 3D WebGL globe with data overlays |
| **Timeline** | Center workspace tab | Fills available | Yes | Temporal event viewer, scrubber |
| **Event List** | Center workspace tab | Fills available | Yes | Scrolling event/sighting feed |
| **Detail Panel** | Right | 320px width | Yes (280-500px) | Context-sensitive entity details |
| **Video Analysis** | Center workspace tab | Fills available | Yes | Video player + forensics overlay |
| **Correlation View** | Center workspace tab | Fills available | Yes | Link analysis graph |
| **Data Feed** | Bottom, above status | 48px height | No | Horizontal scrolling news/alert ticker |
| **Status Bar** | Bottom, full width | 32px height | No | System status, classification, clock |

---

# 7. HUD ELEMENTS

## Targeting Reticle / Selection Indicator

When an entity is selected on the globe or in a list, animated corner brackets frame it:

```css
.target-reticle {
  position: absolute;
  width: 64px;
  height: 64px;
  pointer-events: none;
}

.target-reticle::before,
.target-reticle::after,
.target-reticle .corner-bl,
.target-reticle .corner-br {
  content: '';
  position: absolute;
  width: 12px;
  height: 12px;
  border-color: var(--cyan);
  border-style: solid;
  border-width: 0;
}

/* Top-left corner */
.target-reticle::before {
  top: 0; left: 0;
  border-top-width: 2px;
  border-left-width: 2px;
}

/* Top-right corner */
.target-reticle::after {
  top: 0; right: 0;
  border-top-width: 2px;
  border-right-width: 2px;
}

/* Bottom-left corner */
.target-reticle .corner-bl {
  bottom: 0; left: 0;
  border-bottom-width: 2px;
  border-left-width: 2px;
}

/* Bottom-right corner */
.target-reticle .corner-br {
  bottom: 0; right: 0;
  border-bottom-width: 2px;
  border-right-width: 2px;
}

/* Animate: brackets expand outward on select */
@keyframes reticle-acquire {
  0% {
    width: 32px;
    height: 32px;
    opacity: 0;
  }
  50% {
    width: 72px;
    height: 72px;
    opacity: 1;
  }
  100% {
    width: 64px;
    height: 64px;
    opacity: 1;
  }
}

.target-reticle--acquiring {
  animation: reticle-acquire 0.4s cubic-bezier(0.16, 1, 0.3, 1) forwards;
}

/* Subtle pulse after acquisition */
@keyframes reticle-pulse {
  0%, 100% { border-color: var(--cyan); }
  50% { border-color: var(--cyan-50); }
}

.target-reticle--locked .target-reticle::before,
.target-reticle--locked .target-reticle::after {
  animation: reticle-pulse 2s ease-in-out infinite;
}
```

## Data Readout Panel

Scrolling numeric values like a cockpit HUD:

```css
.data-readout {
  font-family: var(--font-data);
  font-size: var(--text-sm);
  color: var(--cyan);
  display: grid;
  grid-template-columns: auto 1fr;
  gap: 2px var(--space-md);
  padding: var(--space-sm);
}

.data-readout__label {
  font-family: var(--font-ui);
  font-size: var(--text-xs);
  text-transform: uppercase;
  letter-spacing: var(--tracking-wide);
  color: var(--text-label);
  align-self: center;
}

.data-readout__value {
  font-variant-numeric: tabular-nums;
  text-align: right;
  position: relative;
  overflow: hidden;
}

/* Typing reveal effect for incoming data */
@keyframes data-reveal {
  from {
    clip-path: inset(0 100% 0 0);
    opacity: 0.3;
  }
  to {
    clip-path: inset(0 0 0 0);
    opacity: 1;
  }
}

.data-readout__value--incoming {
  animation: data-reveal 0.3s ease-out forwards;
}
```

## Compass Rose / Bearing Indicator

```css
.compass-rose {
  width: 120px;
  height: 120px;
  border-radius: 50%;
  border: 1px solid var(--cyan-30);
  position: relative;
  background:
    radial-gradient(circle, transparent 55%, var(--cyan-08) 56%, transparent 57%),
    radial-gradient(circle, transparent 75%, var(--cyan-08) 76%, transparent 77%);
}

/* Cardinal direction ticks */
.compass-rose::before {
  content: '';
  position: absolute;
  inset: 4px;
  border-radius: 50%;
  background:
    /* N tick */
    linear-gradient(0deg, transparent 44%, var(--cyan) 44%, var(--cyan) 46%, transparent 46%),
    /* E tick */
    linear-gradient(90deg, transparent 44%, var(--cyan-dim) 44%, var(--cyan-dim) 46%, transparent 46%),
    /* S tick */
    linear-gradient(180deg, transparent 44%, var(--cyan-dim) 44%, var(--cyan-dim) 46%, transparent 46%),
    /* W tick */
    linear-gradient(270deg, transparent 44%, var(--cyan-dim) 44%, var(--cyan-dim) 46%, transparent 46%);
}

/* Bearing needle - rotate with JS by setting --bearing */
.compass-needle {
  position: absolute;
  top: 50%;
  left: 50%;
  width: 2px;
  height: 45%;
  background: linear-gradient(to top, transparent, var(--amber));
  transform-origin: bottom center;
  transform: translate(-50%, -100%) rotate(var(--bearing, 0deg));
  transition: transform 0.5s cubic-bezier(0.16, 1, 0.3, 1);
}
```

## Status Indicator with Glow

```css
.status-light {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  position: relative;
}

.status-light--online {
  background: var(--green);
  box-shadow: 0 0 4px var(--green), 0 0 8px var(--green-50);
  animation: status-pulse 2s ease-in-out infinite;
}

.status-light--degraded {
  background: var(--amber);
  box-shadow: 0 0 4px var(--amber), 0 0 8px var(--amber-50);
  animation: status-pulse 1.5s ease-in-out infinite;
}

.status-light--offline {
  background: var(--red);
  box-shadow: 0 0 4px var(--red);
  /* No animation - dead stop means dead */
}

.status-light--unknown {
  background: var(--text-muted);
  /* No glow, no animation - we don't know */
}

@keyframes status-pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.6; }
}
```

---

# 8. TACTICAL GRID AND OVERLAY EFFECTS

## CRT Scan Line Overlay

Applied as a fixed pseudo-element over the entire viewport. Subtle enough to add texture without harming readability:

```css
.scanline-overlay {
  position: fixed;
  inset: 0;
  z-index: var(--z-scanline);
  pointer-events: none;
  overflow: hidden;
}

/* Horizontal scan lines - repeating 1px translucent bars */
.scanline-overlay::before {
  content: '';
  position: absolute;
  inset: 0;
  background: repeating-linear-gradient(
    0deg,
    transparent,
    transparent 2px,
    rgba(0, 0, 0, 0.03) 2px,
    rgba(0, 0, 0, 0.03) 4px
  );
}

/* Moving scan line - single bright line that sweeps down */
.scanline-overlay::after {
  content: '';
  position: absolute;
  left: 0;
  right: 0;
  height: 4px;
  background: linear-gradient(
    180deg,
    transparent,
    rgba(0, 240, 255, 0.03),
    transparent
  );
  animation: scanline-sweep 8s linear infinite;
}

@keyframes scanline-sweep {
  0% { top: -4px; }
  100% { top: 100%; }
}
```

## Radar Sweep Display

Pure CSS radar using conic-gradient:

```css
.radar-display {
  width: 200px;
  height: 200px;
  border-radius: 50%;
  position: relative;
  background: var(--bg-primary);
  border: 1px solid var(--cyan-30);
  overflow: hidden;
}

/* Concentric range rings */
.radar-display::before {
  content: '';
  position: absolute;
  inset: 0;
  border-radius: 50%;
  background:
    radial-gradient(circle, transparent 24%, var(--cyan-08) 24.5%, transparent 25%),
    radial-gradient(circle, transparent 49%, var(--cyan-08) 49.5%, transparent 50%),
    radial-gradient(circle, transparent 74%, var(--cyan-08) 74.5%, transparent 75%);
}

/* Crosshair lines */
.radar-crosshair {
  position: absolute;
  inset: 0;
  background:
    linear-gradient(0deg, transparent 49.5%, var(--cyan-08) 49.5%, var(--cyan-08) 50.5%, transparent 50.5%),
    linear-gradient(90deg, transparent 49.5%, var(--cyan-08) 49.5%, var(--cyan-08) 50.5%, transparent 50.5%);
}

/* Sweep arm */
.radar-sweep {
  position: absolute;
  inset: 0;
  border-radius: 50%;
  background: conic-gradient(
    from 0deg,
    transparent 0deg,
    transparent 340deg,
    rgba(0, 240, 255, 0.00) 340deg,
    rgba(0, 240, 255, 0.12) 358deg,
    rgba(0, 240, 255, 0.25) 360deg
  );
  animation: radar-rotate 4s linear infinite;
}

@keyframes radar-rotate {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

/* Radar blip */
.radar-blip {
  position: absolute;
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background: var(--cyan);
  box-shadow: 0 0 4px var(--cyan), 0 0 8px var(--cyan-50);
  animation: blip-fade 4s linear infinite;
  /* Position with --blip-x and --blip-y custom properties */
  left: var(--blip-x, 50%);
  top: var(--blip-y, 50%);
  transform: translate(-50%, -50%);
}

@keyframes blip-fade {
  0% { opacity: 1; transform: translate(-50%, -50%) scale(1); }
  75% { opacity: 0.3; transform: translate(-50%, -50%) scale(0.7); }
  76% { opacity: 1; transform: translate(-50%, -50%) scale(1); }
  100% { opacity: 1; transform: translate(-50%, -50%) scale(1); }
}
```

## Waveform Display (EM Spectrum / Audio)

Best done with Canvas for real data, but here's a CSS approximation for static decoration:

```css
.waveform-container {
  height: 40px;
  position: relative;
  display: flex;
  align-items: center;
  gap: 1px;
  padding: 0 var(--space-sm);
  background: var(--bg-primary);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-sm);
  overflow: hidden;
}

.waveform-bar {
  flex: 1;
  min-width: 2px;
  background: var(--cyan);
  border-radius: 1px;
  /* Height set dynamically via --h custom property */
  height: var(--h, 20%);
  opacity: 0.7;
  transition: height 0.15s ease;
}

.waveform-bar:nth-child(odd) {
  opacity: 0.5;
}

/* For real waveform data, use Canvas. See Performance section. */
```

## Grid Overlay for Maps

```css
.map-grid-overlay {
  position: absolute;
  inset: 0;
  pointer-events: none;
  z-index: 2;

  /* Lat/long grid */
  background:
    repeating-linear-gradient(
      0deg,
      transparent,
      transparent calc(100% / 12 - 1px),
      rgba(0, 240, 255, 0.04) calc(100% / 12 - 1px),
      rgba(0, 240, 255, 0.04) calc(100% / 12),
      transparent calc(100% / 12)
    ),
    repeating-linear-gradient(
      90deg,
      transparent,
      transparent calc(100% / 12 - 1px),
      rgba(0, 240, 255, 0.04) calc(100% / 12 - 1px),
      rgba(0, 240, 255, 0.04) calc(100% / 12),
      transparent calc(100% / 12)
    );
}
```

## Animated Connection Lines Between Entities

Use SVG for connection lines between correlated events:

```css
.connection-line {
  stroke: var(--cyan);
  stroke-width: 1;
  fill: none;
  opacity: 0.4;
  stroke-dasharray: 6 4;
  animation: dash-flow 1s linear infinite;
}

.connection-line--strong {
  stroke-width: 2;
  opacity: 0.7;
  stroke-dasharray: none;
}

.connection-line--threat {
  stroke: var(--red);
  stroke-dasharray: 4 4;
  animation: dash-flow 0.5s linear infinite;
}

@keyframes dash-flow {
  to { stroke-dashoffset: -10; }
}
```

---

# 9. ANIMATION PATTERNS

## GPU-Accelerated Properties (Use These for Smooth Animation)

Only these CSS properties are composited on the GPU without triggering layout or paint:

- `transform` (translate, rotate, scale, skew)
- `opacity`
- `filter` (blur, brightness, etc.)
- `backdrop-filter`
- `clip-path` (in most browsers)

**Everything else triggers layout recalculation (expensive).** Never animate `width`, `height`, `top`, `left`, `margin`, `padding`, `border-width`, `font-size`, or `box-shadow` in continuous animations.

## Pulsing Glow on Data Points

```css
@keyframes pulse-glow {
  0%, 100% {
    box-shadow: 0 0 4px var(--cyan), 0 0 8px var(--cyan-50);
    transform: scale(1);
  }
  50% {
    box-shadow: 0 0 8px var(--cyan), 0 0 16px var(--cyan-50), 0 0 24px var(--cyan-15);
    transform: scale(1.1);
  }
}

.data-point--active {
  animation: pulse-glow 2s ease-in-out infinite;
  will-change: transform, box-shadow;
}

/* IMPORTANT: Limit pulsing elements to ~20 simultaneous.
   Use will-change sparingly. Remove it when not animating. */
```

## Typing / Reveal Effect for Data Readouts

```css
@keyframes type-reveal {
  from {
    clip-path: inset(0 100% 0 0);
  }
  to {
    clip-path: inset(0 0 0 0);
  }
}

.type-effect {
  animation: type-reveal 0.6s steps(20) forwards;
}

/* For a blinking cursor at the end */
.type-cursor::after {
  content: '|';
  color: var(--cyan);
  animation: cursor-blink 1s step-end infinite;
}

@keyframes cursor-blink {
  0%, 100% { opacity: 1; }
  50% { opacity: 0; }
}
```

## Smooth Number Counter

Best handled in JavaScript with `requestAnimationFrame`, but CSS can animate `counter` for simple cases:

```javascript
// JS approach - smooth number interpolation
function animateValue(element, start, end, duration) {
  const startTime = performance.now();
  const format = element.dataset.format || 'integer'; // 'integer', 'decimal', 'coordinate'

  function update(currentTime) {
    const elapsed = currentTime - startTime;
    const progress = Math.min(elapsed / duration, 1);
    const eased = 1 - Math.pow(1 - progress, 3); // easeOutCubic
    const current = start + (end - start) * eased;

    switch (format) {
      case 'decimal':
        element.textContent = current.toFixed(2);
        break;
      case 'coordinate':
        element.textContent = current.toFixed(6);
        break;
      default:
        element.textContent = Math.round(current).toLocaleString();
    }

    if (progress < 1) requestAnimationFrame(update);
  }

  requestAnimationFrame(update);
}
```

## Loading / Scanning Animation

```css
/* Horizontal scan bar */
@keyframes scan-horizontal {
  0% { transform: translateX(-100%); }
  100% { transform: translateX(100%); }
}

.scanning-bar {
  position: relative;
  height: 2px;
  background: var(--bg-surface);
  overflow: hidden;
  border-radius: 1px;
}

.scanning-bar::after {
  content: '';
  position: absolute;
  inset: 0;
  width: 40%;
  background: linear-gradient(
    90deg,
    transparent,
    var(--cyan),
    transparent
  );
  animation: scan-horizontal 1.5s ease-in-out infinite;
}

/* Circular scan (for analyzing states) */
@keyframes spin-scan {
  to { transform: rotate(360deg); }
}

.scan-ring {
  width: 48px;
  height: 48px;
  border-radius: 50%;
  border: 2px solid var(--cyan-15);
  border-top-color: var(--cyan);
  animation: spin-scan 1s linear infinite;
}
```

## Data Stream Waterfall Effect

```css
@keyframes waterfall-enter {
  from {
    opacity: 0;
    transform: translateY(-8px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.stream-item {
  animation: waterfall-enter 0.3s ease-out forwards;
}

/* Stagger children */
.stream-item:nth-child(1) { animation-delay: 0ms; }
.stream-item:nth-child(2) { animation-delay: 50ms; }
.stream-item:nth-child(3) { animation-delay: 100ms; }
.stream-item:nth-child(4) { animation-delay: 150ms; }
/* ... or use JS to set --delay custom property */
.stream-item {
  animation-delay: var(--delay, 0ms);
}
```

## Alert Particle Burst (CSS Only)

```css
.alert-burst {
  position: relative;
}

.alert-burst::before,
.alert-burst::after {
  content: '';
  position: absolute;
  inset: -4px;
  border-radius: 50%;
  border: 2px solid var(--red);
  opacity: 0;
}

.alert-burst--active::before {
  animation: burst-ring 1s ease-out forwards;
}

.alert-burst--active::after {
  animation: burst-ring 1s ease-out 0.2s forwards;
}

@keyframes burst-ring {
  0% {
    transform: scale(0.5);
    opacity: 1;
  }
  100% {
    transform: scale(2.5);
    opacity: 0;
  }
}
```

## Panel Slide-In

```css
@keyframes panel-slide-in {
  from {
    transform: translateX(100%);
    opacity: 0;
  }
  to {
    transform: translateX(0);
    opacity: 1;
  }
}

.detail-panel--entering {
  animation: panel-slide-in 0.4s cubic-bezier(0.16, 1, 0.3, 1) forwards;
}
```

---

# 10. COMPONENT SPECIFICATIONS

## 10.1 Globe Toolbar

**Position:** Top of globe panel, overlaid on the 3D view.
**Background:** Semi-transparent dark glass (`backdrop-filter: blur(8px)`).

```
+------------------------------------------------------------------+
| [Sightings] [Military] [Sensors] [Weather]  |  1990 ===O=== 2026 |
| [Commercial] [Satellite] [Naval]            |  [ Apply Filters ] |
+------------------------------------------------------------------+
```

**Elements:**
- **Layer Toggles:** Small pill buttons, 24px height, rounded, monospace labels. Active state has cyan border + glow. Inactive is muted text with subtle border.
- **Time Range Slider:** Custom range input with dual handles. Track is thin (2px) with cyan fill. Handles are 12px circles with glow.
- **Filter Button:** Outlined button with subtle cyan border, uppercase label.

```css
.layer-toggle {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 10px;
  height: 24px;
  border-radius: 12px;
  border: 1px solid var(--border-subtle);
  background: transparent;
  color: var(--text-muted);
  font-family: var(--font-data);
  font-size: var(--text-xs);
  text-transform: uppercase;
  letter-spacing: var(--tracking-normal);
  cursor: pointer;
  transition: all var(--transition-fast);
}

.layer-toggle--active {
  color: var(--cyan);
  border-color: var(--cyan-30);
  background: var(--cyan-08);
  box-shadow: 0 0 8px var(--cyan-15);
}

.layer-toggle:hover {
  border-color: var(--cyan-30);
  color: var(--text-secondary);
}
```

## 10.2 Sighting Card

**Purpose:** Compact display of a UAP sighting event.
**Size:** Full width of container, ~80px height.

```
+------------------------------------------------------------------+
| [CYAN DOT] PHOENIX LIGHTS INCIDENT            2024-03-15 21:47Z |
|            Phoenix, AZ | 33.4484N, 112.0740W        ANOMALOUS   |
| [=====     ] 67% CONFIDENCE    TYPE: Formation    SRC: MUFON DB  |
+------------------------------------------------------------------+
```

```css
.sighting-card {
  display: grid;
  grid-template-columns: 8px 1fr auto;
  gap: 0 var(--space-sm);
  padding: var(--space-sm) var(--space-md);
  background: var(--bg-secondary);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: all var(--transition-fast);
}

.sighting-card:hover {
  background: var(--bg-tertiary);
  border-color: var(--border-active);
  box-shadow: var(--shadow-panel);
}

.sighting-card--selected {
  border-color: var(--cyan-30);
  background: rgba(0, 240, 255, 0.03);
  box-shadow: inset 3px 0 0 var(--cyan), var(--shadow-panel);
}

.sighting-card__classification {
  font-family: var(--font-data);
  font-size: var(--text-xs);
  padding: 1px 6px;
  border-radius: var(--radius-sm);
}

.sighting-card__classification--anomalous {
  color: var(--violet);
  background: var(--violet-15);
}

.sighting-card__classification--identified {
  color: var(--green);
  background: var(--green-15);
}

.sighting-card__classification--unknown {
  color: var(--amber);
  background: var(--amber-15);
}

.sighting-card__confidence-bar {
  height: 3px;
  background: var(--bg-surface);
  border-radius: 2px;
  overflow: hidden;
  grid-column: 2 / -1;
  margin-top: 4px;
}

.sighting-card__confidence-fill {
  height: 100%;
  border-radius: 2px;
  background: linear-gradient(90deg, var(--cyan-dim), var(--cyan));
  width: var(--confidence, 0%);
  transition: width 0.6s ease;
}
```

## 10.3 Analysis Panel

**Purpose:** Shows running and completed analyses.

```
+----------------------------------+
| ANALYSIS ENGINE           [STOP] |
+----------------------------------+
| [SCANNING] Pattern Recognition   |
| ████████████░░░░░░░ 64%         |
| Processing 2,847 of 4,451 events |
|                                  |
| [COMPLETE] Cluster Analysis      |
| Found 23 clusters across 6 zones |
| Runtime: 00:02:34  Score: 0.89   |
|                                  |
| [QUEUED] Temporal Correlation    |
| Waiting... (est. 00:01:15)       |
+----------------------------------+
```

```css
.analysis-item {
  padding: var(--space-sm) var(--space-md);
  border-bottom: 1px solid var(--divider);
}

.analysis-item__status {
  font-family: var(--font-data);
  font-size: var(--text-xs);
  text-transform: uppercase;
  letter-spacing: var(--tracking-wide);
  padding: 1px 6px;
  border-radius: var(--radius-sm);
  display: inline-block;
  margin-bottom: 4px;
}

.analysis-item__status--running {
  color: var(--cyan);
  background: var(--cyan-15);
  animation: status-pulse 1.5s ease-in-out infinite;
}

.analysis-item__status--complete {
  color: var(--green);
  background: var(--green-15);
}

.analysis-item__status--queued {
  color: var(--text-muted);
  background: rgba(255, 255, 255, 0.05);
}

.analysis-item__status--failed {
  color: var(--red);
  background: var(--red-15);
}

.analysis-progress {
  height: 3px;
  background: var(--bg-surface);
  border-radius: 2px;
  margin: 6px 0;
  overflow: hidden;
}

.analysis-progress__fill {
  height: 100%;
  background: linear-gradient(90deg, var(--cyan-dim), var(--cyan));
  border-radius: 2px;
  transition: width 0.3s ease;
  position: relative;
}

/* Animated shimmer on active progress bar */
.analysis-progress__fill::after {
  content: '';
  position: absolute;
  inset: 0;
  background: linear-gradient(
    90deg,
    transparent 0%,
    rgba(255, 255, 255, 0.15) 50%,
    transparent 100%
  );
  animation: progress-shimmer 1.5s ease-in-out infinite;
}

@keyframes progress-shimmer {
  from { transform: translateX(-100%); }
  to { transform: translateX(100%); }
}
```

## 10.4 Video Forensics View

**Purpose:** Video player with analysis overlay, metadata sidebar, and scrub timeline.

```
+------------------------------------------------------------------+
|                        VIDEO FORENSICS                            |
+------------------------------------------------------------------+
|                                              | METADATA           |
|   [VIDEO PLAYER WITH OVERLAY]                | Source: Pilot Cam  |
|                                              | Date: 2024-03-15   |
|   +---HUD OVERLAY---+                        | Res: 1920x1080     |
|   | ALT: 35,000ft   |                        | FPS: 29.97         |
|   | SPD: 420kts     |                        | Duration: 00:01:34 |
|   | HDG: 247        |                        |                    |
|   | [RETICLE ON TARGET]                      | DETECTIONS         |
|   +------------------+                       | Frame 847: Object  |
|                                              | Frame 1203: Maneuv |
+------------------------------------------------------------------+
| [<<] [<] [PLAY] [>] [>>] [1x]  ====O======  00:00:34 / 00:01:34 |
+------------------------------------------------------------------+
| |  .  . .. .   .    ...  . .   ..   .  . |  <- Detection heatmap |
+------------------------------------------------------------------+
```

Key CSS patterns for the video overlay:

```css
.video-overlay {
  position: absolute;
  inset: 0;
  pointer-events: none;
  z-index: 2;
}

/* HUD data overlay in video corner */
.video-hud {
  position: absolute;
  top: var(--space-md);
  left: var(--space-md);
  padding: var(--space-sm);
  background: rgba(0, 0, 0, 0.6);
  backdrop-filter: blur(4px);
  border: 1px solid var(--cyan-15);
  border-radius: var(--radius-sm);
  font-family: var(--font-data);
  font-size: var(--text-xs);
  color: var(--cyan);
  line-height: 1.6;
}

/* Detection marker on timeline */
.detection-marker {
  position: absolute;
  width: 3px;
  height: 100%;
  background: var(--amber);
  opacity: 0.7;
  top: 0;
  left: var(--position, 0%);
}

.detection-marker--anomalous {
  background: var(--red);
  opacity: 1;
  box-shadow: 0 0 4px var(--red);
}
```

## 10.5 Correlation Matrix

**Purpose:** Shows links between sightings in a node-link graph.

This is best implemented with **Canvas or WebGL** for performance, but the surrounding UI (controls, selected node details, legend) is CSS:

```css
.correlation-view {
  display: grid;
  grid-template-rows: auto 1fr;
  height: 100%;
}

.correlation-controls {
  display: flex;
  gap: var(--space-sm);
  padding: var(--space-sm);
  border-bottom: 1px solid var(--border-subtle);
  background: var(--bg-secondary);
}

.correlation-canvas {
  width: 100%;
  height: 100%;
  background: var(--bg-primary);
}

/* Node styles (if using SVG instead of Canvas) */
.node-circle {
  fill: var(--bg-tertiary);
  stroke: var(--cyan);
  stroke-width: 1.5;
  cursor: pointer;
  transition: all var(--transition-fast);
}

.node-circle:hover {
  fill: var(--cyan-15);
  stroke-width: 2;
  filter: drop-shadow(0 0 4px var(--cyan-50));
}

.node-circle--selected {
  fill: var(--cyan-15);
  stroke: var(--cyan);
  stroke-width: 2.5;
  filter: drop-shadow(0 0 8px var(--cyan-50));
}

.node-label {
  font-family: var(--font-data);
  font-size: 9px;
  fill: var(--text-secondary);
  text-anchor: middle;
  dominant-baseline: central;
}

.edge-line {
  stroke: var(--cyan-30);
  stroke-width: 1;
  fill: none;
}

.edge-line--strong {
  stroke: var(--cyan);
  stroke-width: 2;
  opacity: 0.6;
}
```

## 10.6 Threat Assessment Display

```
+----------------------------------+
| THREAT CLASSIFICATION            |
+----------------------------------+
|                                  |
|  ┌──────────────────────────┐    |
|  │    [ANOMALOUS]           │    |
|  │    Confidence: 87%       │    |
|  │    ████████████████░░░   │    |
|  └──────────────────────────┘    |
|                                  |
|  Assessment Factors:             |
|  ● Flight Pattern    ANOMALOUS  |
|  ● Speed Profile     EXTREME    |
|  ● EM Signature      UNKNOWN    |
|  ● Visual Match      NO MATCH   |
|  ● Radar Correlation CONFIRMED  |
|                                  |
|  Recommended Action:             |
|  [ESCALATE] [MONITOR] [DISMISS] |
+----------------------------------+
```

```css
.threat-classification {
  text-align: center;
  padding: var(--space-xl);
}

.threat-level {
  font-family: var(--font-display);
  font-size: var(--text-2xl);
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: var(--tracking-display);
  padding: var(--space-md) var(--space-xl);
  border-radius: var(--radius-md);
  display: inline-block;
  margin-bottom: var(--space-lg);
}

.threat-level--anomalous {
  color: var(--violet);
  background: var(--violet-15);
  border: 1px solid rgba(168, 85, 247, 0.3);
  box-shadow: 0 0 20px var(--violet-15), inset 0 0 20px rgba(168, 85, 247, 0.05);
  animation: threat-pulse 3s ease-in-out infinite;
}

.threat-level--identified {
  color: var(--green);
  background: var(--green-15);
  border: 1px solid rgba(0, 255, 136, 0.3);
}

.threat-level--unknown {
  color: var(--amber);
  background: var(--amber-15);
  border: 1px solid rgba(245, 166, 35, 0.3);
  animation: threat-pulse 2s ease-in-out infinite;
}

@keyframes threat-pulse {
  0%, 100% { box-shadow: 0 0 20px var(--violet-15); }
  50% { box-shadow: 0 0 40px rgba(168, 85, 247, 0.25), 0 0 60px rgba(168, 85, 247, 0.1); }
}

/* Assessment factor row */
.assessment-factor {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 6px 0;
  border-bottom: 1px solid var(--divider);
  font-family: var(--font-ui);
  font-size: var(--text-sm);
}

.assessment-factor__label {
  color: var(--text-secondary);
  text-transform: uppercase;
  letter-spacing: var(--tracking-normal);
  font-size: var(--text-xs);
}

.assessment-factor__value {
  font-family: var(--font-data);
  font-size: var(--text-xs);
}

/* Action buttons */
.action-btn {
  padding: 6px 16px;
  border-radius: var(--radius-md);
  border: 1px solid var(--border-default);
  background: transparent;
  color: var(--text-secondary);
  font-family: var(--font-ui);
  font-size: var(--text-xs);
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: var(--tracking-wide);
  cursor: pointer;
  transition: all var(--transition-fast);
}

.action-btn--escalate {
  border-color: var(--red-50);
  color: var(--red);
}

.action-btn--escalate:hover {
  background: var(--red-15);
  box-shadow: 0 0 12px var(--red-15);
}

.action-btn--primary {
  border-color: var(--cyan-30);
  color: var(--cyan);
}

.action-btn--primary:hover {
  background: var(--cyan-08);
  box-shadow: 0 0 12px var(--cyan-15);
}
```

---

# 11. REAL-TIME DATA DISPLAY PATTERNS

## Scrolling Event Stream

```css
.event-stream {
  display: flex;
  flex-direction: column;
  overflow-y: auto;
  max-height: 100%;
  scroll-behavior: smooth;
}

.event-stream__item {
  display: grid;
  grid-template-columns: 60px 1fr auto;
  gap: var(--space-sm);
  padding: var(--space-sm) var(--space-md);
  border-bottom: 1px solid var(--divider);
  font-size: var(--text-sm);
  transition: background var(--transition-fast);
}

.event-stream__item:hover {
  background: var(--bg-tertiary);
}

.event-stream__item--new {
  animation: waterfall-enter 0.3s ease-out;
  background: rgba(0, 240, 255, 0.02);
}

.event-stream__time {
  font-family: var(--font-data);
  font-size: var(--text-xs);
  color: var(--text-muted);
  white-space: nowrap;
}

.event-stream__message {
  font-family: var(--font-ui);
  color: var(--text-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.event-stream__priority {
  font-family: var(--font-data);
  font-size: var(--text-xs);
  text-transform: uppercase;
}
```

## Live Number with Color-Coded Changes

```css
.live-value {
  font-family: var(--font-data);
  font-variant-numeric: tabular-nums;
  transition: color var(--transition-fast);
}

.live-value--up {
  color: var(--green);
}

.live-value--down {
  color: var(--red);
}

.live-value--stable {
  color: var(--cyan);
}

/* Flash effect on value change */
@keyframes value-flash {
  0% { background: var(--cyan-15); }
  100% { background: transparent; }
}

.live-value--changed {
  animation: value-flash 0.5s ease-out;
}
```

## Inline Sparkline

Best done with a tiny SVG or Canvas element inline:

```css
.sparkline {
  display: inline-block;
  width: 60px;
  height: 16px;
  vertical-align: middle;
}

.sparkline polyline {
  fill: none;
  stroke: var(--cyan);
  stroke-width: 1.5;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.sparkline .fill {
  fill: var(--cyan-08);
  stroke: none;
}
```

## Alert / Notification System

Priority levels:

```css
.alert-toast {
  display: flex;
  align-items: flex-start;
  gap: var(--space-md);
  padding: var(--space-md) var(--space-lg);
  border-radius: var(--radius-lg);
  background: var(--bg-secondary);
  border: 1px solid var(--border-default);
  box-shadow: var(--shadow-elevated);
  max-width: 400px;
  animation: toast-enter 0.4s cubic-bezier(0.16, 1, 0.3, 1) forwards;
}

@keyframes toast-enter {
  from {
    opacity: 0;
    transform: translateY(-16px) scale(0.95);
  }
  to {
    opacity: 1;
    transform: translateY(0) scale(1);
  }
}

/* Priority stripe on left edge */
.alert-toast--critical {
  border-left: 3px solid var(--red);
  background: linear-gradient(90deg, var(--red-15) 0%, var(--bg-secondary) 30%);
}

.alert-toast--warning {
  border-left: 3px solid var(--amber);
}

.alert-toast--info {
  border-left: 3px solid var(--cyan);
}

.alert-toast--success {
  border-left: 3px solid var(--green);
}

/* Critical alerts get a pulsing border */
.alert-toast--critical {
  animation:
    toast-enter 0.4s cubic-bezier(0.16, 1, 0.3, 1) forwards,
    alert-border-pulse 1s ease-in-out 0.4s infinite;
}

@keyframes alert-border-pulse {
  0%, 100% { border-left-color: var(--red); }
  50% { border-left-color: var(--red-dim); }
}
```

## Data Feed Ticker (Horizontal Scroll)

```css
.data-ticker {
  display: flex;
  align-items: center;
  height: 48px;
  background: var(--bg-secondary);
  border-top: 1px solid var(--border-subtle);
  border-bottom: 1px solid var(--border-subtle);
  overflow: hidden;
  position: relative;
}

/* Fade edges */
.data-ticker::before,
.data-ticker::after {
  content: '';
  position: absolute;
  top: 0;
  bottom: 0;
  width: 40px;
  z-index: 2;
  pointer-events: none;
}

.data-ticker::before {
  left: 0;
  background: linear-gradient(90deg, var(--bg-secondary), transparent);
}

.data-ticker::after {
  right: 0;
  background: linear-gradient(270deg, var(--bg-secondary), transparent);
}

.data-ticker__track {
  display: flex;
  gap: var(--space-xl);
  animation: ticker-scroll 30s linear infinite;
  white-space: nowrap;
  padding: 0 var(--space-xl);
}

@keyframes ticker-scroll {
  from { transform: translateX(0); }
  to { transform: translateX(-50%); }
  /* Duplicate content to create seamless loop */
}

.ticker-item {
  display: inline-flex;
  align-items: center;
  gap: var(--space-sm);
  font-family: var(--font-data);
  font-size: var(--text-xs);
  color: var(--text-secondary);
}

.ticker-item__label {
  color: var(--text-muted);
  text-transform: uppercase;
}

.ticker-item__value {
  color: var(--cyan);
}

.ticker-item__separator {
  color: var(--text-muted);
  opacity: 0.3;
  margin: 0 var(--space-sm);
}
```

## Status Bar

```css
.status-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 32px;
  padding: 0 var(--space-md);
  background: var(--bg-secondary);
  border-top: 1px solid var(--border-subtle);
  font-family: var(--font-data);
  font-size: var(--text-xs);
  color: var(--text-muted);
}

.status-bar__left,
.status-bar__center,
.status-bar__right {
  display: flex;
  align-items: center;
  gap: var(--space-md);
}

.status-bar__classification {
  padding: 1px 8px;
  background: var(--amber-15);
  color: var(--amber);
  border-radius: var(--radius-sm);
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: var(--tracking-wide);
}

.status-bar__clock {
  font-variant-numeric: tabular-nums;
  color: var(--text-secondary);
}

.status-bar__connection {
  display: flex;
  align-items: center;
  gap: 4px;
}
```

---

# 12. PERFORMANCE GUIDELINES

## CSS vs Canvas vs WebGL Decision Matrix

| Element | Technology | Why |
|---|---|---|
| Scan lines overlay | **CSS** | Simple repeating gradient, zero JS overhead, GPU composited |
| Radar sweep | **CSS** | conic-gradient + rotation is pure GPU, no canvas needed for decoration |
| Globe (3D earth) | **WebGL (Three.js / globe.gl)** | Only WebGL can render a textured sphere with data layers at 60fps |
| Waveform display (real data) | **Canvas 2D** | Frequent redraws of many bars, Canvas 2D is efficient for this |
| Waveform display (decorative) | **CSS** | Static bars with CSS custom properties, no redraw needed |
| Connection lines (graph) | **SVG** | Few elements (<500 nodes), SVG gives CSS styling and interaction |
| Connection lines (large graph) | **Canvas 2D** or **WebGL** | 500+ nodes, SVG DOM overhead becomes a problem |
| Number counters | **JS + DOM** | requestAnimationFrame with textContent updates, lightweight |
| Particle effects | **Canvas 2D** | DOM particles are too expensive; canvas is fine for <1000 particles |
| Pulsing glows | **CSS** | box-shadow animation is GPU-composited in Chromium |
| Panel transitions | **CSS** | transform + opacity only, pure GPU |
| Data point markers on globe | **WebGL (part of globe)** | Rendered as part of the Three.js scene |
| Data point markers on map (2D) | **CSS or SVG** | For <200 points, DOM is fine. Beyond that, Canvas. |

## GPU Acceleration Rules

1. **Only animate `transform` and `opacity` in CSS.** These are the only properties guaranteed to be composited on the GPU without triggering layout or paint.

2. **Use `will-change` surgically.** Apply it to elements that will animate, and remove it when animation stops. Every `will-change` element creates a new GPU layer, consuming VRAM.

```css
/* Good: applied only during animation */
.panel--animating {
  will-change: transform, opacity;
}

/* Bad: always applied */
.every-element {
  will-change: transform; /* DON'T DO THIS */
}
```

3. **Limit simultaneous CSS animations to ~30 elements.** Beyond that, even GPU-composited animations will stutter because of layer management overhead.

4. **Canvas 2D for frequent redraws.** If data changes every frame (waveforms, oscilloscopes), use a `<canvas>` element. Redrawing Canvas is cheaper than updating DOM.

5. **WebGL for 3D and heavy particle systems.** The globe, any 3D data viz, and particle effects with >100 particles should be WebGL.

6. **Batch DOM updates.** When updating the event stream or live values, batch reads and writes to avoid layout thrashing. Use `requestAnimationFrame` for visual updates.

7. **`backdrop-filter` is expensive.** It forces the browser to render everything behind the element to a texture. Limit to 2-3 glass panels visible at once.

8. **Use `content-visibility: auto`** on off-screen panels in the flexlayout system. This skips rendering for panels that aren't visible.

## Recommended Globe Library

**globe.gl** (built on three-globe, built on Three.js):

```
npm install globe.gl
```

- Renders a 3D globe with data points, arcs, polygons, and custom layers
- Built specifically for data visualization on a globe
- Handles camera controls, zoom, rotation out of the box
- Add custom Three.js objects for specialized overlays
- Performance is solid for thousands of data points
- Works in Electron without modification

Alternative: **three-globe** (lower level, more control) or raw **Three.js** (maximum control, most work).

## Font Performance

- Bundle all four fonts as WOFF2 files locally (no network requests in Electron)
- Total font payload: ~200KB for all weights
- Use `font-display: swap` to prevent FOIT (flash of invisible text)
- Preload the primary UI font in the HTML `<head>`:

```html
<link rel="preload" href="fonts/Rajdhani-Variable.woff2" as="font" type="font/woff2" crossorigin>
```

---

# 13. IMPLEMENTATION ROADMAP

## Phase 1: Foundation
1. Set up CSS custom properties (the full `:root` block from Section 4)
2. Bundle and load fonts
3. Implement base styles (Section 5)
4. Build the outer shell CSS Grid layout
5. Add scan line overlay
6. Build status bar component

## Phase 2: Core Panels
1. Install flexlayout-react, configure the center workspace
2. Build panel base component (header, body, indicator)
3. Implement sighting card component
4. Build event stream with live updates
5. Build data readout panels

## Phase 3: Globe Integration
1. Install globe.gl or three-globe
2. Create globe panel with WebGL canvas
3. Add data point rendering (sightings as markers)
4. Implement globe toolbar overlay
5. Add connection arcs between correlated events
6. Add grid overlay

## Phase 4: Advanced Components
1. Video forensics panel with overlay HUD
2. Analysis engine panel with progress tracking
3. Threat classification display
4. Correlation matrix (SVG or Canvas based on data volume)
5. Radar display widget
6. Compass rose widget

## Phase 5: Polish
1. All panel transition animations
2. Alert/notification system
3. Data feed ticker
4. Keyboard shortcuts and focus management
5. Multi-monitor popout support (flexlayout portals)
6. Performance audit (limit simultaneous animations, check VRAM usage)

---

# APPENDIX: NPM PACKAGES SUMMARY

| Package | Purpose | Install |
|---|---|---|
| **flexlayout-react** | Dockable tabbed panel system | `npm i flexlayout-react` |
| **globe.gl** | 3D WebGL globe visualization | `npm i globe.gl` |
| **three** | 3D rendering engine (dependency of globe.gl) | `npm i three` |
| **d3-scale** | Scale functions for data mapping | `npm i d3-scale` |
| **d3-interpolate** | Smooth color/value interpolation | `npm i d3-interpolate` |

Optional additions:
| **@observablehq/plot** | Quick sparklines and mini charts | `npm i @observablehq/plot` |
| **zustand** | Lightweight state management for panel state | `npm i zustand` |
| **date-fns** | Date formatting for timestamps | `npm i date-fns` |

---

# APPENDIX: COMPLETE COMPONENT CHECKLIST

- [ ] CSS Variables / Design Tokens (`:root` block)
- [ ] Font loading (@font-face declarations)
- [ ] Base reset and body styles
- [ ] Scrollbar styling
- [ ] Panel base component (header, body, indicator dot)
- [ ] Glass panel variant (backdrop-filter)
- [ ] Status badge (nominal, caution, critical, unknown)
- [ ] Label and data value text utilities
- [ ] Shell layout (CSS Grid outer frame)
- [ ] Flexlayout workspace (center area)
- [ ] Title bar
- [ ] Status bar
- [ ] Data feed ticker
- [ ] Sidebar navigation
- [ ] Globe panel + toolbar overlay
- [ ] Layer toggle buttons
- [ ] Time range slider
- [ ] Sighting card
- [ ] Event stream (scrolling list)
- [ ] Analysis panel + progress bars
- [ ] Video forensics view + HUD overlay
- [ ] Threat classification display
- [ ] Correlation matrix (SVG/Canvas)
- [ ] Radar display widget
- [ ] Compass rose widget
- [ ] Data readout panel
- [ ] Target reticle / selection indicator
- [ ] Connection lines (SVG)
- [ ] Waveform display
- [ ] Map grid overlay
- [ ] Scan line overlay (CRT effect)
- [ ] Alert toast notifications
- [ ] Action buttons (escalate, monitor, dismiss)
- [ ] Live value with change color coding
- [ ] Sparkline inline charts
- [ ] Smooth number counter (JS)
- [ ] Panel slide-in animation
- [ ] Data waterfall entry animation
- [ ] Alert burst animation

---

*Design system compiled for the AEGIS Intelligence Platform.*
*References: Palantir Gotham workspace patterns, Jayse Hansen FUI design methodology (Iron Man, Avengers), Bloomberg Terminal layout density, globe.gl WebGL visualization, flexlayout-react panel management.*


---


# AEGIS AI Integration Research
## On-Device Intelligence Architecture for UAP Analysis Platform

**Research Date**: 2026-03-05
**Researcher**: Master Control (SWARM Research Agent)
**Target Platform**: Electron (Linux/macOS/Windows)

---

# TABLE OF CONTENTS

1. [Ollama Integration Architecture](#1-ollama-integration-architecture)
2. [On-Device Image/Video Classification](#2-on-device-imagevideo-classification)
3. [Natural Language Query System](#3-natural-language-query-system)
4. [Pattern Analysis with Embeddings](#4-pattern-analysis-with-embeddings)
5. [Automated Report Generation](#5-automated-report-generation)
6. [Python Analyzer Pipeline Integration](#6-python-analyzer-pipeline-integration)
7. [Anomaly Detection System](#7-anomaly-detection-system)
8. [Recommended Models](#8-recommended-models-for-each-task)
9. [Performance Expectations](#9-performance-expectations)
10. [Complete AI Pipeline Design](#10-complete-ai-pipeline-design)

---

# 1. OLLAMA INTEGRATION ARCHITECTURE

## 1.1 NPM Package Setup

Install the official Ollama JavaScript library:

```bash
npm install ollama
```

The package (`ollama@0.6.3`) has a single dependency (`whatwg-fetch`) and provides full TypeScript types.

## 1.2 Connection Manager (Electron Main Process)

This service lives in the **main process** and manages the Ollama connection lifecycle. The renderer communicates with it via IPC.

```javascript
// src/services/ollama-service.js — Main Process

const { Ollama } = require('ollama');

class OllamaService {
  constructor() {
    this.client = new Ollama({ host: 'http://localhost:11434' });
    this.connected = false;
    this.availableModels = [];
  }

  // --- Health Check ---
  async checkConnection() {
    try {
      const response = await fetch('http://localhost:11434/api/version');
      if (response.ok) {
        this.connected = true;
        await this.refreshModels();
        return { connected: true, version: (await response.json()).version };
      }
    } catch (err) {
      this.connected = false;
      return { connected: false, error: err.message };
    }
  }

  // --- Model Inventory ---
  async refreshModels() {
    try {
      const list = await this.client.list();
      this.availableModels = list.models.map(m => ({
        name: m.name,
        size: m.size,
        family: m.details.family,
        parameterSize: m.details.parameter_size,
        quantization: m.details.quantization_level,
        isVision: m.details.families?.includes('clip') ||
                  m.details.families?.includes('qwen3vl'),
        isEmbedding: m.name.includes('embed') || m.name.includes('nomic'),
      }));
      return this.availableModels;
    } catch (err) {
      return [];
    }
  }

  // --- Capability Detection ---
  getVisionModels() {
    return this.availableModels.filter(m => m.isVision);
  }

  getTextModels() {
    return this.availableModels.filter(m => !m.isVision && !m.isEmbedding);
  }

  getEmbeddingModels() {
    return this.availableModels.filter(m => m.isEmbedding);
  }

  // --- Chat (non-streaming) ---
  async chat(model, messages, options = {}) {
    if (!this.connected) throw new Error('Ollama not connected');
    const response = await this.client.chat({
      model,
      messages,
      stream: false,
      options: {
        temperature: options.temperature ?? 0.3,
        num_ctx: options.contextLength ?? 4096,
        ...options,
      },
    });
    return response;
  }

  // --- Chat (streaming via async generator) ---
  async *chatStream(model, messages, options = {}) {
    if (!this.connected) throw new Error('Ollama not connected');
    const response = await this.client.chat({
      model,
      messages,
      stream: true,
      options: {
        temperature: options.temperature ?? 0.3,
        num_ctx: options.contextLength ?? 4096,
        ...options,
      },
    });
    for await (const part of response) {
      yield part.message.content;
    }
  }

  // --- Vision: Analyze Image ---
  async analyzeImage(model, imagePath, prompt, options = {}) {
    const fs = require('fs');
    const imageBuffer = fs.readFileSync(imagePath);
    const base64Image = imageBuffer.toString('base64');

    const response = await this.client.chat({
      model,
      messages: [{
        role: 'user',
        content: prompt || 'Describe what you see in this image in detail.',
        images: [base64Image],
      }],
      stream: false,
      options: {
        temperature: options.temperature ?? 0.2,
        num_ctx: options.contextLength ?? 8192,
      },
    });
    return response.message.content;
  }

  // --- Vision: Analyze Video Frame ---
  async analyzeFrame(model, frameBuffer, prompt) {
    const base64Frame = frameBuffer.toString('base64');
    const response = await this.client.chat({
      model,
      messages: [{
        role: 'user',
        content: prompt,
        images: [base64Frame],
      }],
      stream: false,
      options: { temperature: 0.1 },
    });
    return response.message.content;
  }

  // --- Embeddings ---
  async embed(text, model = 'nomic-embed-text') {
    const response = await this.client.embed({
      model,
      input: Array.isArray(text) ? text : [text],
    });
    return response.embeddings;
  }

  // --- Structured Output (JSON mode) ---
  async chatJSON(model, messages, schema = null) {
    const response = await this.client.chat({
      model,
      messages,
      format: schema || 'json',
      stream: false,
      options: { temperature: 0.1 },
    });
    try {
      return JSON.parse(response.message.content);
    } catch {
      return { raw: response.message.content, parseError: true };
    }
  }
}

module.exports = OllamaService;
```

## 1.3 IPC Bridge (Preload + Main)

Expose Ollama operations to the renderer via secure IPC:

```javascript
// preload.js — contextBridge exposure
const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('aegisAI', {
  // Connection
  checkOllama: () => ipcRenderer.invoke('ollama:check'),
  listModels: () => ipcRenderer.invoke('ollama:list-models'),

  // Chat
  chat: (model, messages, opts) => ipcRenderer.invoke('ollama:chat', model, messages, opts),
  chatStream: (model, messages, opts) => {
    ipcRenderer.send('ollama:chat-stream', model, messages, opts);
    return {
      onChunk: (cb) => ipcRenderer.on('ollama:stream-chunk', (_, chunk) => cb(chunk)),
      onDone: (cb) => ipcRenderer.on('ollama:stream-done', (_, result) => cb(result)),
      cancel: () => ipcRenderer.send('ollama:stream-cancel'),
    };
  },

  // Vision
  analyzeImage: (model, imagePath, prompt) =>
    ipcRenderer.invoke('ollama:analyze-image', model, imagePath, prompt),

  // Embeddings
  embed: (text, model) => ipcRenderer.invoke('ollama:embed', text, model),

  // Structured queries
  queryNatural: (question) => ipcRenderer.invoke('ollama:natural-query', question),

  // Python analyzers
  runAnalyzer: (analyzerName, inputPath, opts) =>
    ipcRenderer.invoke('analyzer:run', analyzerName, inputPath, opts),
  runAnalyzerPipeline: (inputPath, analyzers) =>
    ipcRenderer.invoke('analyzer:pipeline', inputPath, analyzers),

  // Reports
  generateReport: (sightingId) => ipcRenderer.invoke('ollama:generate-report', sightingId),
});
```

```javascript
// main.js — IPC handler registration
const { ipcMain } = require('electron');
const OllamaService = require('./services/ollama-service');

const ollama = new OllamaService();

ipcMain.handle('ollama:check', () => ollama.checkConnection());
ipcMain.handle('ollama:list-models', () => ollama.refreshModels());
ipcMain.handle('ollama:chat', (_, model, messages, opts) => ollama.chat(model, messages, opts));
ipcMain.handle('ollama:analyze-image', (_, model, path, prompt) =>
  ollama.analyzeImage(model, path, prompt));
ipcMain.handle('ollama:embed', (_, text, model) => ollama.embed(text, model));

// Streaming handler
ipcMain.on('ollama:chat-stream', async (event, model, messages, opts) => {
  try {
    for await (const chunk of ollama.chatStream(model, messages, opts)) {
      event.sender.send('ollama:stream-chunk', chunk);
    }
    event.sender.send('ollama:stream-done', { success: true });
  } catch (err) {
    event.sender.send('ollama:stream-done', { success: false, error: err.message });
  }
});
```

## 1.4 Graceful Fallback Strategy

When Ollama is unavailable, AEGIS should degrade gracefully:

```javascript
// Fallback priority chain
class AIFallbackManager {
  constructor(ollamaService) {
    this.ollama = ollamaService;
    this.mode = 'offline'; // 'ollama' | 'offline'
  }

  async initialize() {
    const status = await this.ollama.checkConnection();
    this.mode = status.connected ? 'ollama' : 'offline';
    return this.mode;
  }

  async analyze(sighting) {
    switch (this.mode) {
      case 'ollama':
        return this.ollamaAnalysis(sighting);
      case 'offline':
        return this.offlineAnalysis(sighting);
    }
  }

  // Full AI analysis when Ollama is available
  async ollamaAnalysis(sighting) {
    const [embedding, classification, description] = await Promise.all([
      this.ollama.embed(sighting.description),
      this.ollama.chatJSON('qwen3-nothink:8b', [{
        role: 'system',
        content: 'Classify this UAP sighting. Return JSON with: shape, behavior, environment, anomaly_score (0-100), confidence (0-1).'
      }, {
        role: 'user',
        content: JSON.stringify(sighting)
      }]),
      sighting.imagePath
        ? this.ollama.analyzeImage('qwen3-vl:8b', sighting.imagePath,
            'Describe the aerial phenomenon in this image. Note shape, luminosity, motion blur, and any physics-defying characteristics.')
        : Promise.resolve(null),
    ]);
    return { embedding, classification, description, mode: 'ollama' };
  }

  // Keyword/rule-based fallback when Ollama is down
  offlineAnalysis(sighting) {
    const shapes = ['sphere', 'disc', 'triangle', 'cigar', 'tic-tac', 'light', 'chevron', 'diamond'];
    const text = (sighting.description || '').toLowerCase();
    const detectedShape = shapes.find(s => text.includes(s)) || 'unknown';
    return {
      embedding: null,
      classification: { shape: detectedShape, anomaly_score: null, confidence: 0 },
      description: null,
      mode: 'offline',
    };
  }
}
```

---

# 2. ON-DEVICE IMAGE/VIDEO CLASSIFICATION

## 2.1 Vision Models Available on User's System

The User already has these vision-capable models installed:

| Model | Size | Family | Best For |
|-------|------|--------|----------|
| `qwen3-vl:32b` | 20.9 GB | qwen3vl | Highest quality image analysis, spatial reasoning |
| `qwen3-vl:8b` | 6.1 GB | qwen3vl | Fast image analysis, good quality/speed balance |
| `huihui_ai/qwen3-vl-abliterated:8b` | 6.1 GB | qwen3vl | Uncensored image analysis (no refusals) |
| `llava:7b` | 4.7 GB | llama+clip | Basic image description, legacy compatibility |

**Recommendation**: Use `qwen3-vl:8b` as the default. It provides strong spatial reasoning, can read text in images, and processes in 2-5 seconds per image. Use `qwen3-vl:32b` for high-stakes analysis where accuracy matters more than speed.

## 2.2 Image Classification Pipeline

```javascript
// src/services/vision-classifier.js

class VisionClassifier {
  constructor(ollamaService) {
    this.ollama = ollamaService;
    this.model = 'qwen3-vl:8b'; // default, configurable
  }

  // Classify a single UAP image
  async classifyImage(imagePath) {
    const systemPrompt = `You are a UAP/UFO image analyst. Analyze the image and return ONLY valid JSON:
{
  "object_detected": true/false,
  "classification": "aircraft|drone|satellite|meteor|celestial|weather|bird|UAP|unknown",
  "shape": "sphere|disc|triangle|cigar|tic-tac|light|chevron|diamond|amorphous|other",
  "luminosity": "none|dim|bright|pulsating|strobing",
  "color": "description of colors",
  "motion_indicators": "stationary|linear|erratic|hovering|accelerating",
  "estimated_altitude": "low|medium|high|orbital|unknown",
  "environment": "day|night|dusk|dawn|overcast",
  "anomaly_indicators": ["list", "of", "unusual", "features"],
  "confidence": 0.0-1.0,
  "description": "one paragraph natural language description"
}`;

    const response = await this.ollama.client.chat({
      model: this.model,
      messages: [
        { role: 'system', content: systemPrompt },
        {
          role: 'user',
          content: 'Analyze this image for UAP characteristics.',
          images: [require('fs').readFileSync(imagePath).toString('base64')],
        },
      ],
      format: 'json',
      stream: false,
      options: { temperature: 0.1 },
    });

    return JSON.parse(response.message.content);
  }

  // Batch classify multiple images
  async classifyBatch(imagePaths, concurrency = 2) {
    const results = [];
    for (let i = 0; i < imagePaths.length; i += concurrency) {
      const batch = imagePaths.slice(i, i + concurrency);
      const batchResults = await Promise.all(
        batch.map(path => this.classifyImage(path).catch(err => ({
          error: err.message, path
        })))
      );
      results.push(...batchResults);
    }
    return results;
  }
}
```

## 2.3 Video Frame Analysis

```javascript
// src/services/video-analyzer.js

const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');
const os = require('os');

class VideoFrameAnalyzer {
  constructor(ollamaService) {
    this.ollama = ollamaService;
    this.model = 'qwen3-vl:8b';
  }

  // Extract frames from video using ffmpeg
  async extractFrames(videoPath, fps = 1, maxFrames = 30) {
    const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'aegis-frames-'));
    const outputPattern = path.join(tmpDir, 'frame_%04d.jpg');

    return new Promise((resolve, reject) => {
      const ffmpeg = spawn('ffmpeg', [
        '-i', videoPath,
        '-vf', `fps=${fps}`,
        '-frames:v', String(maxFrames),
        '-q:v', '2',
        outputPattern,
      ]);

      ffmpeg.on('close', (code) => {
        if (code !== 0) return reject(new Error(`ffmpeg exited with code ${code}`));
        const frames = fs.readdirSync(tmpDir)
          .filter(f => f.endsWith('.jpg'))
          .sort()
          .map(f => path.join(tmpDir, f));
        resolve({ frames, tmpDir });
      });
    });
  }

  // Analyze key frames from a video
  async analyzeVideo(videoPath, options = {}) {
    const fps = options.fps || 1;
    const maxFrames = options.maxFrames || 20;

    const { frames, tmpDir } = await this.extractFrames(videoPath, fps, maxFrames);
    const analyses = [];

    for (let i = 0; i < frames.length; i++) {
      const framePath = frames[i];
      const frameBuffer = fs.readFileSync(framePath);
      const base64 = frameBuffer.toString('base64');

      const response = await this.ollama.client.chat({
        model: this.model,
        messages: [{
          role: 'user',
          content: `Frame ${i + 1}/${frames.length} of a UAP sighting video. Describe any aerial objects, their position, apparent motion, and anomalous characteristics. Return JSON with: {frame, objects_detected, description, anomaly_score}`,
          images: [base64],
        }],
        format: 'json',
        stream: false,
        options: { temperature: 0.1 },
      });

      analyses.push({
        frame: i + 1,
        timestamp: i / fps,
        ...JSON.parse(response.message.content),
      });
    }

    // Cleanup temp frames
    fs.rmSync(tmpDir, { recursive: true, force: true });

    return {
      videoPath,
      totalFrames: frames.length,
      fps,
      analyses,
      summary: await this.synthesizeVideoAnalysis(analyses),
    };
  }

  // Synthesize frame-by-frame analyses into a video summary
  async synthesizeVideoAnalysis(frameAnalyses) {
    const response = await this.ollama.chat('qwen3-nothink:8b', [{
      role: 'system',
      content: 'You are a UAP video analyst. Synthesize frame-by-frame analyses into a coherent video analysis report. Identify trajectory, behavior changes, and anomalous events.',
    }, {
      role: 'user',
      content: JSON.stringify(frameAnalyses),
    }]);
    return response.message.content;
  }
}
```

## 2.4 ONNX Runtime Alternative (For Custom Models)

For situations where you need faster inference or custom-trained classifiers (like a dedicated UAP detector trained on labeled data):

```javascript
// src/services/onnx-classifier.js
// Uses onnxruntime-node — runs in Electron's main process (Node.js backend)

// npm install onnxruntime-node
const ort = require('onnxruntime-node');
const sharp = require('sharp'); // for image preprocessing

class ONNXClassifier {
  constructor(modelPath) {
    this.modelPath = modelPath;
    this.session = null;
    this.labels = [
      'aircraft', 'drone', 'satellite', 'meteor',
      'celestial_body', 'weather_phenomenon', 'bird',
      'UAP_sphere', 'UAP_disc', 'UAP_triangle', 'UAP_tic_tac',
      'UAP_light', 'UAP_other', 'lens_flare', 'unknown'
    ];
  }

  async initialize() {
    this.session = await ort.InferenceSession.create(this.modelPath, {
      executionProviders: ['cpu'], // or 'cuda' if GPU available
    });
  }

  // Preprocess image to model input dimensions (e.g., 224x224 for MobileNet)
  async preprocessImage(imagePath) {
    const { data, info } = await sharp(imagePath)
      .resize(224, 224)
      .removeAlpha()
      .raw()
      .toBuffer({ resolveWithObject: true });

    // Normalize to [0, 1] and convert to Float32 CHW format
    const float32Data = new Float32Array(3 * 224 * 224);
    for (let c = 0; c < 3; c++) {
      for (let h = 0; h < 224; h++) {
        for (let w = 0; w < 224; w++) {
          float32Data[c * 224 * 224 + h * 224 + w] =
            data[(h * 224 + w) * 3 + c] / 255.0;
        }
      }
    }

    return new ort.Tensor('float32', float32Data, [1, 3, 224, 224]);
  }

  async classify(imagePath) {
    const inputTensor = await this.preprocessImage(imagePath);
    const results = await this.session.run({ input: inputTensor });
    const output = results.output.data;

    // Softmax + top-k
    const scores = Array.from(output).map((v, i) => ({
      label: this.labels[i] || `class_${i}`,
      score: v,
    }));
    scores.sort((a, b) => b.score - a.score);

    return {
      topPrediction: scores[0],
      topFive: scores.slice(0, 5),
      isUAP: scores[0].label.startsWith('UAP_'),
    };
  }
}
```

**When to use ONNX vs Ollama Vision:**

| Factor | Ollama Vision (qwen3-vl) | ONNX Runtime |
|--------|--------------------------|--------------|
| Latency per image | 2-8 seconds | 50-200ms |
| Accuracy for UAP | High (general reasoning) | Depends on training data |
| Natural language output | Yes | No (class labels only) |
| Custom training needed | No | Yes |
| GPU memory | 6-20 GB | 200-500 MB |
| Best for | Detailed analysis, reports | Real-time filtering, triage |

**Recommended approach**: Use ONNX for fast first-pass triage (is this interesting?), then send flagged images to qwen3-vl for detailed analysis.

---

# 3. NATURAL LANGUAGE QUERY SYSTEM

## 3.1 Architecture Overview

```
User types: "Show me all triangle sightings near military bases at night in the last 90 days"
                |
                v
    +------------------------+
    |  NL Query Interpreter  |  (Ollama: qwen3-nothink:8b)
    |  Converts to structured|
    |  filter JSON           |
    +------------------------+
                |
                v
    +------------------------+
    |  Query Builder         |  (Pure JS — no LLM)
    |  JSON -> SQL/filter    |
    +------------------------+
                |
                v
    +------------------------+
    |  Database Engine       |  (SQLite / better-sqlite3)
    |  Execute query         |
    +------------------------+
                |
                v
    +------------------------+
    |  Result Synthesizer    |  (Ollama: qwen3-nothink:8b)
    |  Narrate findings      |
    +------------------------+
                |
                v
    Results displayed in UI with map pins, table, and AI narrative
```

## 3.2 NL-to-Structured-Query Implementation

```javascript
// src/services/natural-language-query.js

class NaturalLanguageQueryEngine {
  constructor(ollamaService, db) {
    this.ollama = ollamaService;
    this.db = db; // better-sqlite3 instance
    this.model = 'qwen3-nothink:8b';
  }

  // Convert natural language to structured filter
  async parseQuery(userQuestion) {
    const schema = {
      type: 'object',
      properties: {
        shapes: { type: 'array', items: { type: 'string' },
          description: 'UAP shapes to filter by' },
        date_range: { type: 'object', properties: {
          start: { type: 'string', description: 'ISO date' },
          end: { type: 'string', description: 'ISO date' },
        }},
        time_of_day: { type: 'string', enum: ['day', 'night', 'dusk', 'dawn', 'any'] },
        location: { type: 'object', properties: {
          lat: { type: 'number' }, lon: { type: 'number' },
          radius_km: { type: 'number' },
          near_type: { type: 'string', enum: [
            'military_base', 'nuclear_site', 'water_body', 'airport', 'any'
          ]},
          region: { type: 'string' },
        }},
        behaviors: { type: 'array', items: { type: 'string' } },
        min_anomaly_score: { type: 'number' },
        min_witnesses: { type: 'number' },
        has_photo: { type: 'boolean' },
        has_video: { type: 'boolean' },
        has_radar: { type: 'boolean' },
        sort_by: { type: 'string', enum: [
          'date', 'anomaly_score', 'witnesses', 'relevance'
        ]},
        limit: { type: 'number' },
        keywords: { type: 'array', items: { type: 'string' } },
      },
    };

    const systemPrompt = `You are a UAP database query parser. Convert the user's natural language question into a structured JSON filter. Today's date is ${new Date().toISOString().split('T')[0]}.

Available shapes: sphere, disc, triangle, cigar, tic-tac, light, chevron, diamond, amorphous, other
Available behaviors: hovering, accelerating, decelerating, zigzag, right-angle-turn, splitting, merging, disappearing, silent, luminous, pulsating

Return ONLY the JSON filter. Omit fields that are not mentioned or implied.`;

    const response = await this.ollama.client.chat({
      model: this.model,
      messages: [
        { role: 'system', content: systemPrompt },
        { role: 'user', content: userQuestion },
      ],
      format: schema,
      stream: false,
      options: { temperature: 0.05 },
    });

    return JSON.parse(response.message.content);
  }

  // Build SQL from structured filter
  buildSQL(filter) {
    const conditions = [];
    const params = [];

    if (filter.shapes?.length) {
      const placeholders = filter.shapes.map(() => '?').join(',');
      conditions.push(`shape IN (${placeholders})`);
      params.push(...filter.shapes);
    }

    if (filter.date_range?.start) {
      conditions.push('date >= ?');
      params.push(filter.date_range.start);
    }
    if (filter.date_range?.end) {
      conditions.push('date <= ?');
      params.push(filter.date_range.end);
    }

    if (filter.time_of_day && filter.time_of_day !== 'any') {
      conditions.push('time_of_day = ?');
      params.push(filter.time_of_day);
    }

    if (filter.location?.lat && filter.location?.lon && filter.location?.radius_km) {
      // Haversine approximation for SQLite
      const lat = filter.location.lat;
      const lon = filter.location.lon;
      const km = filter.location.radius_km;
      conditions.push(`(
        6371 * acos(
          cos(radians(?)) * cos(radians(latitude)) *
          cos(radians(longitude) - radians(?)) +
          sin(radians(?)) * sin(radians(latitude))
        )
      ) <= ?`);
      params.push(lat, lon, lat, km);
    }

    if (filter.location?.near_type && filter.location.near_type !== 'any') {
      conditions.push('near_poi_type = ?');
      params.push(filter.location.near_type);
    }

    if (filter.min_anomaly_score) {
      conditions.push('anomaly_score >= ?');
      params.push(filter.min_anomaly_score);
    }

    if (filter.has_photo) conditions.push('photo_count > 0');
    if (filter.has_video) conditions.push('video_count > 0');
    if (filter.has_radar) conditions.push('radar_data IS NOT NULL');

    if (filter.behaviors?.length) {
      filter.behaviors.forEach(b => {
        conditions.push('behaviors LIKE ?');
        params.push(`%${b}%`);
      });
    }

    if (filter.keywords?.length) {
      filter.keywords.forEach(kw => {
        conditions.push('(description LIKE ? OR title LIKE ?)');
        params.push(`%${kw}%`, `%${kw}%`);
      });
    }

    const where = conditions.length ? `WHERE ${conditions.join(' AND ')}` : '';
    const orderBy = filter.sort_by === 'anomaly_score' ? 'ORDER BY anomaly_score DESC'
      : filter.sort_by === 'witnesses' ? 'ORDER BY witness_count DESC'
      : 'ORDER BY date DESC';
    const limit = `LIMIT ${filter.limit || 50}`;

    return {
      sql: `SELECT * FROM sightings ${where} ${orderBy} ${limit}`,
      params,
    };
  }

  // Full query pipeline: NL -> structured -> SQL -> results -> narrative
  async query(userQuestion) {
    // Step 1: Parse
    const filter = await this.parseQuery(userQuestion);

    // Step 2: Build SQL
    const { sql, params } = this.buildSQL(filter);

    // Step 3: Execute
    const results = this.db.prepare(sql).all(...params);

    // Step 4: Narrate (optional, for AI summary panel)
    let narrative = null;
    if (results.length > 0 && results.length <= 100) {
      const summaryData = results.map(r => ({
        date: r.date, location: r.location_name, shape: r.shape,
        anomaly_score: r.anomaly_score, description: r.description?.slice(0, 200),
      }));

      const narrativeResponse = await this.ollama.chat(this.model, [{
        role: 'system',
        content: 'You are an intelligence analyst. Summarize these UAP sighting results concisely. Highlight patterns, clusters, and notable outliers. Be factual and precise.',
      }, {
        role: 'user',
        content: `Query: "${userQuestion}"\n\nResults (${results.length} sightings):\n${JSON.stringify(summaryData, null, 2)}`,
      }]);
      narrative = narrativeResponse.message.content;
    }

    return {
      query: userQuestion,
      filter,
      sql,
      resultCount: results.length,
      results,
      narrative,
    };
  }
}
```

## 3.3 RAG over Sighting Database

For questions that need context beyond simple filtering ("What patterns exist in nighttime Pacific sightings?"):

```javascript
// src/services/rag-engine.js

class RAGEngine {
  constructor(ollamaService, db) {
    this.ollama = ollamaService;
    this.db = db;
    this.embeddingModel = 'nomic-embed-text';
    this.chatModel = 'qwen3-nothink:8b';
  }

  // Embed a sighting and store it
  async indexSighting(sighting) {
    const textToEmbed = [
      sighting.title,
      sighting.description,
      `Shape: ${sighting.shape}`,
      `Location: ${sighting.location_name}`,
      `Date: ${sighting.date}`,
      `Behaviors: ${sighting.behaviors}`,
    ].join('. ');

    const embeddings = await this.ollama.embed(textToEmbed, this.embeddingModel);
    const embeddingBuffer = Buffer.from(new Float32Array(embeddings[0]).buffer);

    this.db.prepare(`
      INSERT OR REPLACE INTO sighting_embeddings (sighting_id, embedding, text_content)
      VALUES (?, ?, ?)
    `).run(sighting.id, embeddingBuffer, textToEmbed);
  }

  // Find similar sightings using cosine similarity
  async findSimilar(queryText, topK = 10, threshold = 0.6) {
    const queryEmbedding = await this.ollama.embed(queryText, this.embeddingModel);
    const queryVec = new Float32Array(queryEmbedding[0]);

    const allEmbeddings = this.db.prepare(
      'SELECT sighting_id, embedding, text_content FROM sighting_embeddings'
    ).all();

    const scored = allEmbeddings.map(row => {
      const storedVec = new Float32Array(row.embedding.buffer);
      const similarity = this.cosineSimilarity(queryVec, storedVec);
      return { sightingId: row.sighting_id, similarity, text: row.text_content };
    });

    return scored
      .filter(s => s.similarity >= threshold)
      .sort((a, b) => b.similarity - a.similarity)
      .slice(0, topK);
  }

  cosineSimilarity(a, b) {
    let dot = 0, normA = 0, normB = 0;
    for (let i = 0; i < a.length; i++) {
      dot += a[i] * b[i];
      normA += a[i] * a[i];
      normB += b[i] * b[i];
    }
    return dot / (Math.sqrt(normA) * Math.sqrt(normB));
  }

  // RAG query: find relevant sightings, then answer with context
  async ragQuery(question) {
    const similar = await this.findSimilar(question, 15, 0.5);

    if (similar.length === 0) {
      return { answer: 'No relevant sightings found for this query.', sources: [] };
    }

    // Fetch full sighting records
    const sightingIds = similar.map(s => s.sightingId);
    const placeholders = sightingIds.map(() => '?').join(',');
    const sightings = this.db.prepare(
      `SELECT * FROM sightings WHERE id IN (${placeholders})`
    ).all(...sightingIds);

    const context = sightings.map(s =>
      `[ID: ${s.id}] ${s.date} - ${s.location_name}: ${s.shape} - ${s.description?.slice(0, 300)}`
    ).join('\n\n');

    const response = await this.ollama.chat(this.chatModel, [{
      role: 'system',
      content: `You are a UAP intelligence analyst with access to a sighting database. Answer the question using ONLY the provided sighting data. Cite sighting IDs when referencing specific events. If the data is insufficient to answer confidently, say so.`,
    }, {
      role: 'user',
      content: `CONTEXT (relevant sightings from database):\n${context}\n\nQUESTION: ${question}`,
    }]);

    return {
      answer: response.message.content,
      sources: similar.map(s => ({ id: s.sightingId, similarity: s.similarity })),
      sightingsUsed: sightings.length,
    };
  }
}
```

---

# 4. PATTERN ANALYSIS WITH EMBEDDINGS

## 4.1 Embedding Schema for SQLite

```sql
-- Database schema for embedding-powered pattern analysis

CREATE TABLE IF NOT EXISTS sightings (
  id TEXT PRIMARY KEY,
  title TEXT,
  description TEXT,
  date TEXT,
  time TEXT,
  time_of_day TEXT,       -- day/night/dusk/dawn
  latitude REAL,
  longitude REAL,
  location_name TEXT,
  near_poi_type TEXT,     -- military_base, nuclear_site, water_body, airport
  shape TEXT,
  behaviors TEXT,         -- comma-separated: hovering,silent,pulsating
  color TEXT,
  luminosity TEXT,
  duration_seconds INTEGER,
  witness_count INTEGER,
  anomaly_score REAL,     -- 0-100
  photo_count INTEGER DEFAULT 0,
  video_count INTEGER DEFAULT 0,
  radar_data TEXT,
  source TEXT,
  created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS sighting_embeddings (
  sighting_id TEXT PRIMARY KEY REFERENCES sightings(id),
  embedding BLOB NOT NULL,       -- Float32Array as binary
  text_content TEXT,
  model_used TEXT DEFAULT 'nomic-embed-text',
  created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS analysis_results (
  id TEXT PRIMARY KEY,
  sighting_id TEXT REFERENCES sightings(id),
  analyzer_name TEXT,
  result_json TEXT,              -- Full analyzer output
  report_markdown TEXT,
  charts_json TEXT,              -- Serialized chart data
  anomaly_score REAL,
  created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS clusters (
  id TEXT PRIMARY KEY,
  name TEXT,
  description TEXT,
  sighting_ids TEXT,             -- JSON array of sighting IDs
  centroid BLOB,                 -- Average embedding vector
  characteristics TEXT,          -- JSON: common shape, behavior, etc.
  created_at TEXT DEFAULT (datetime('now'))
);
```

## 4.2 Clustering Engine

```javascript
// src/services/pattern-analyzer.js

class PatternAnalyzer {
  constructor(ollamaService, db) {
    this.ollama = ollamaService;
    this.db = db;
    this.embeddingModel = 'nomic-embed-text';
  }

  // K-means clustering on embeddings
  clusterSightings(embeddings, k = 8, maxIterations = 50) {
    const dim = embeddings[0].vector.length;

    // Initialize centroids randomly
    let centroids = [];
    const shuffled = [...embeddings].sort(() => Math.random() - 0.5);
    for (let i = 0; i < k; i++) {
      centroids.push(new Float32Array(shuffled[i % shuffled.length].vector));
    }

    let assignments = new Array(embeddings.length).fill(0);

    for (let iter = 0; iter < maxIterations; iter++) {
      let changed = false;

      // Assign each point to nearest centroid
      for (let i = 0; i < embeddings.length; i++) {
        let minDist = Infinity;
        let bestCluster = 0;
        for (let c = 0; c < k; c++) {
          const dist = this.euclideanDistance(embeddings[i].vector, centroids[c]);
          if (dist < minDist) {
            minDist = dist;
            bestCluster = c;
          }
        }
        if (assignments[i] !== bestCluster) {
          assignments[i] = bestCluster;
          changed = true;
        }
      }

      if (!changed) break;

      // Recompute centroids
      centroids = centroids.map((_, c) => {
        const members = embeddings.filter((_, i) => assignments[i] === c);
        if (members.length === 0) return centroids[c];
        const newCentroid = new Float32Array(dim);
        members.forEach(m => {
          for (let d = 0; d < dim; d++) newCentroid[d] += m.vector[d];
        });
        for (let d = 0; d < dim; d++) newCentroid[d] /= members.length;
        return newCentroid;
      });
    }

    // Group results
    const clusters = {};
    assignments.forEach((cluster, i) => {
      if (!clusters[cluster]) clusters[cluster] = [];
      clusters[cluster].push(embeddings[i].sightingId);
    });

    return { clusters, centroids, assignments };
  }

  euclideanDistance(a, b) {
    let sum = 0;
    for (let i = 0; i < a.length; i++) {
      const diff = a[i] - b[i];
      sum += diff * diff;
    }
    return Math.sqrt(sum);
  }

  // Run full pattern analysis
  async analyzePatterns() {
    // Load all embeddings
    const rows = this.db.prepare(
      'SELECT se.sighting_id, se.embedding, s.* FROM sighting_embeddings se JOIN sightings s ON se.sighting_id = s.id'
    ).all();

    const embeddings = rows.map(r => ({
      sightingId: r.sighting_id,
      vector: new Float32Array(r.embedding.buffer),
      sighting: r,
    }));

    if (embeddings.length < 10) {
      return { error: 'Not enough sightings for pattern analysis (minimum 10)' };
    }

    // Cluster
    const k = Math.min(8, Math.floor(embeddings.length / 5));
    const { clusters, centroids } = this.clusterSightings(embeddings, k);

    // Analyze each cluster
    const clusterAnalyses = [];
    for (const [clusterId, sightingIds] of Object.entries(clusters)) {
      const clusterSightings = rows.filter(r => sightingIds.includes(r.sighting_id));

      // Extract common characteristics
      const shapes = this.histogram(clusterSightings.map(s => s.shape));
      const times = this.histogram(clusterSightings.map(s => s.time_of_day));
      const locations = this.histogram(clusterSightings.map(s => s.near_poi_type).filter(Boolean));

      // Ask LLM to characterize the cluster
      const description = await this.ollama.chat('qwen3-nothink:8b', [{
        role: 'system',
        content: 'You are a UAP pattern analyst. Describe the common pattern in this cluster of sightings in 2-3 sentences.',
      }, {
        role: 'user',
        content: JSON.stringify({
          count: sightingIds.length,
          shapes, times, locations,
          sample_descriptions: clusterSightings.slice(0, 5).map(s => s.description?.slice(0, 150)),
        }),
      }]);

      clusterAnalyses.push({
        clusterId: Number(clusterId),
        sightingCount: sightingIds.length,
        sightingIds,
        dominantShape: Object.entries(shapes).sort((a, b) => b[1] - a[1])[0]?.[0],
        dominantTime: Object.entries(times).sort((a, b) => b[1] - a[1])[0]?.[0],
        nearPOI: locations,
        description: description.message.content,
      });
    }

    return { totalSightings: embeddings.length, clusterCount: k, clusters: clusterAnalyses };
  }

  histogram(arr) {
    return arr.reduce((acc, val) => {
      acc[val] = (acc[val] || 0) + 1;
      return acc;
    }, {});
  }

  // Temporal pattern detection
  async detectTemporalPatterns() {
    const sightings = this.db.prepare(
      'SELECT date, time, latitude, longitude, location_name, shape FROM sightings ORDER BY date'
    ).all();

    // Group by location (rounded coords)
    const byLocation = {};
    sightings.forEach(s => {
      const key = `${Math.round(s.latitude * 10) / 10},${Math.round(s.longitude * 10) / 10}`;
      if (!byLocation[key]) byLocation[key] = [];
      byLocation[key].push(s);
    });

    // Find recurring locations (3+ sightings)
    const hotspots = Object.entries(byLocation)
      .filter(([_, sightings]) => sightings.length >= 3)
      .map(([coords, sightings]) => ({
        coordinates: coords.split(',').map(Number),
        locationName: sightings[0].location_name,
        count: sightings.length,
        dates: sightings.map(s => s.date),
        shapes: [...new Set(sightings.map(s => s.shape))],
        averageIntervalDays: this.averageInterval(sightings.map(s => new Date(s.date))),
      }))
      .sort((a, b) => b.count - a.count);

    return { hotspots, totalLocations: Object.keys(byLocation).length };
  }

  averageInterval(dates) {
    if (dates.length < 2) return null;
    const sorted = dates.sort((a, b) => a - b);
    let totalDays = 0;
    for (let i = 1; i < sorted.length; i++) {
      totalDays += (sorted[i] - sorted[i - 1]) / (1000 * 60 * 60 * 24);
    }
    return Math.round(totalDays / (sorted.length - 1));
  }

  // Geographic correlation with POIs
  async correlateWithPOIs(poiDatabase) {
    const sightings = this.db.prepare(
      'SELECT id, latitude, longitude, shape, anomaly_score FROM sightings'
    ).all();

    const correlations = [];
    for (const poi of poiDatabase) {
      const nearby = sightings.filter(s => {
        const dist = this.haversineKm(s.latitude, s.longitude, poi.lat, poi.lon);
        return dist <= poi.radiusKm;
      });

      if (nearby.length > 0) {
        correlations.push({
          poi: poi.name,
          type: poi.type,
          nearbySightings: nearby.length,
          avgAnomalyScore: nearby.reduce((s, n) => s + (n.anomaly_score || 0), 0) / nearby.length,
          shapes: this.histogram(nearby.map(n => n.shape)),
        });
      }
    }

    return correlations.sort((a, b) => b.nearbySightings - a.nearbySightings);
  }

  haversineKm(lat1, lon1, lat2, lon2) {
    const R = 6371;
    const dLat = (lat2 - lat1) * Math.PI / 180;
    const dLon = (lon2 - lon1) * Math.PI / 180;
    const a = Math.sin(dLat / 2) ** 2 +
      Math.cos(lat1 * Math.PI / 180) * Math.cos(lat2 * Math.PI / 180) *
      Math.sin(dLon / 2) ** 2;
    return R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
  }
}
```

## 4.3 Embedding Model Specifications

The User already has `nomic-embed-text:latest` installed:

| Property | Value |
|----------|-------|
| Model | nomic-embed-text |
| Size | 274 MB |
| Dimensions | 1,024 |
| Context Length | 8,192 tokens |
| Quantization | F16 (full precision) |
| Speed | ~12,000 tokens/sec on RTX GPU |
| Benchmark | Outperforms OpenAI text-embedding-ada-002 |

For batch embedding of the entire sighting database, `nomic-embed-text` can process roughly 200-500 sightings per minute depending on description length.

---

# 5. AUTOMATED REPORT GENERATION

## 5.1 Intelligence Report Generator

```javascript
// src/services/report-generator.js

class IntelligenceReportGenerator {
  constructor(ollamaService, db) {
    this.ollama = ollamaService;
    this.db = db;
    this.model = 'qwen3:30b-nothink'; // larger model for report quality
  }

  // Generate a full intelligence brief for a single sighting
  async generateSightingReport(sightingId) {
    const sighting = this.db.prepare('SELECT * FROM sightings WHERE id = ?').get(sightingId);
    const analyses = this.db.prepare(
      'SELECT * FROM analysis_results WHERE sighting_id = ?'
    ).all(sightingId);

    // Find similar historical sightings
    const ragEngine = new (require('./rag-engine'))(this.ollama, this.db);
    const similar = await ragEngine.findSimilar(sighting.description, 5, 0.5);

    const prompt = `Generate an intelligence brief for this UAP sighting. Use the following format:

## CLASSIFICATION
[classification assessment]

## EVENT SUMMARY
[who, what, when, where narrative]

## OBSERVABLES
[shape, behavior, luminosity, duration, environmental conditions]

## SENSOR DATA
[any instrument readings, radar, photo/video analysis results]

## PATTERN ANALYSIS
[comparison with similar historical events, recurring patterns]

## ANOMALY ASSESSMENT
[what makes this anomalous, physics-defying characteristics, confidence level]

## CONFIDENCE RATING
[LOW / MODERATE / HIGH / VERY HIGH with justification]

## RECOMMENDATIONS
[follow-up actions, additional data collection, monitoring suggestions]

SIGHTING DATA:
${JSON.stringify(sighting, null, 2)}

ANALYZER RESULTS:
${JSON.stringify(analyses.map(a => ({ analyzer: a.analyzer_name, results: JSON.parse(a.result_json || '{}') })), null, 2)}

SIMILAR HISTORICAL EVENTS:
${JSON.stringify(similar, null, 2)}`;

    const response = await this.ollama.chat(this.model, [
      { role: 'system', content: 'You are a senior UAP intelligence analyst producing formal intelligence briefs. Be precise, factual, and objective. Quantify uncertainty. Do not speculate beyond what the data supports.' },
      { role: 'user', content: prompt },
    ]);

    const report = {
      id: `RPT-${Date.now()}`,
      sightingId,
      generatedAt: new Date().toISOString(),
      model: this.model,
      content: response.message.content,
      metadata: {
        analyzersUsed: analyses.length,
        similarEventsFound: similar.length,
        tokenCount: response.eval_count,
        generationTime: response.eval_duration / 1e9, // nanoseconds to seconds
      },
    };

    // Store report
    this.db.prepare(`
      INSERT INTO reports (id, sighting_id, content, metadata, created_at)
      VALUES (?, ?, ?, ?, ?)
    `).run(report.id, sightingId, report.content, JSON.stringify(report.metadata), report.generatedAt);

    return report;
  }

  // Generate a periodic summary report (weekly/monthly)
  async generatePeriodicReport(startDate, endDate) {
    const sightings = this.db.prepare(
      'SELECT * FROM sightings WHERE date BETWEEN ? AND ? ORDER BY date'
    ).all(startDate, endDate);

    const highAnomaly = sightings.filter(s => s.anomaly_score >= 70);
    const shapes = {};
    const locations = {};
    sightings.forEach(s => {
      shapes[s.shape] = (shapes[s.shape] || 0) + 1;
      if (s.location_name) locations[s.location_name] = (locations[s.location_name] || 0) + 1;
    });

    const prompt = `Generate a periodic intelligence summary for UAP activity from ${startDate} to ${endDate}.

STATISTICS:
- Total sightings: ${sightings.length}
- High-anomaly events (score >= 70): ${highAnomaly.length}
- Shape distribution: ${JSON.stringify(shapes)}
- Top locations: ${JSON.stringify(Object.entries(locations).sort((a,b) => b[1] - a[1]).slice(0, 10))}

HIGH-PRIORITY EVENTS:
${JSON.stringify(highAnomaly.map(s => ({
  date: s.date, location: s.location_name, shape: s.shape,
  anomaly: s.anomaly_score, description: s.description?.slice(0, 200),
})), null, 2)}

Format as a formal intelligence summary with: Executive Summary, Activity Overview, Notable Events, Trend Analysis, and Assessment sections.`;

    const response = await this.ollama.chat(this.model, [
      { role: 'system', content: 'You are producing a periodic UAP activity intelligence summary. Be concise, data-driven, and highlight actionable patterns.' },
      { role: 'user', content: prompt },
    ]);

    return {
      period: { start: startDate, end: endDate },
      stats: { total: sightings.length, highAnomaly: highAnomaly.length, shapes, locations },
      report: response.message.content,
    };
  }
}
```

---

# 6. PYTHON ANALYZER PIPELINE INTEGRATION

## 6.1 Architecture: Electron <-> Python Bridge

```
Electron Main Process
        |
        |  child_process.spawn('python3', [analyzer.py, ...args])
        |
        v
  Python Analyzer Process
        |
        |  stdout -> JSON lines (progressive output)
        |  stderr -> log/progress messages
        |  exit code -> success/failure
        |
        v
  Electron parses JSON output -> stores in DB -> feeds to Ollama for synthesis
```

## 6.2 Python Executor Service

```javascript
// src/services/python-executor.js

const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');
const os = require('os');

class PythonExecutor {
  constructor(analyzersDir) {
    this.analyzersDir = analyzersDir; // path to the 19 analyzers
    this.pythonPath = null;
    this.runningProcesses = new Map();
  }

  // Detect Python binary (cross-platform)
  async detectPython() {
    const candidates = process.platform === 'win32'
      ? ['python', 'python3', 'py']
      : ['python3', 'python'];

    for (const cmd of candidates) {
      try {
        const result = await this.exec(cmd, ['--version']);
        if (result.includes('Python 3')) {
          this.pythonPath = cmd;
          return cmd;
        }
      } catch {}
    }
    throw new Error('Python 3 not found. Install Python 3.8+.');
  }

  exec(cmd, args) {
    return new Promise((resolve, reject) => {
      const proc = spawn(cmd, args);
      let out = '';
      proc.stdout.on('data', d => out += d);
      proc.stderr.on('data', d => out += d);
      proc.on('close', code => code === 0 ? resolve(out) : reject(out));
    });
  }

  // Run a single analyzer with progress callbacks
  async runAnalyzer(analyzerName, inputPath, options = {}) {
    if (!this.pythonPath) await this.detectPython();

    const analyzerPath = path.join(this.analyzersDir, `${analyzerName}.py`);
    if (!fs.existsSync(analyzerPath)) {
      throw new Error(`Analyzer not found: ${analyzerPath}`);
    }

    const outputDir = options.outputDir || fs.mkdtempSync(
      path.join(os.tmpdir(), `aegis-${analyzerName}-`)
    );

    return new Promise((resolve, reject) => {
      const args = [
        '-u',  // unbuffered output — critical for real-time progress
        analyzerPath,
        '--input', inputPath,
        '--output-dir', outputDir,
        '--format', 'json',
      ];

      if (options.extraArgs) args.push(...options.extraArgs);

      const proc = spawn(this.pythonPath, args, {
        env: { ...process.env, PYTHONUNBUFFERED: '1' },
      });

      const jobId = `${analyzerName}-${Date.now()}`;
      this.runningProcesses.set(jobId, proc);

      let stdout = '';
      let stderr = '';
      const jsonResults = [];

      proc.stdout.on('data', (data) => {
        const text = data.toString();
        stdout += text;

        // Parse JSON lines as they arrive
        text.split('\n').forEach(line => {
          line = line.trim();
          if (!line) return;
          try {
            const obj = JSON.parse(line);
            jsonResults.push(obj);
            if (options.onProgress) options.onProgress(obj);
          } catch {
            // Not JSON — treat as log message
            if (options.onLog) options.onLog(line);
          }
        });
      });

      proc.stderr.on('data', (data) => {
        stderr += data.toString();
        if (options.onLog) options.onLog(data.toString());
      });

      proc.on('close', (code) => {
        this.runningProcesses.delete(jobId);

        if (code !== 0) {
          return reject({
            analyzer: analyzerName,
            exitCode: code,
            stderr,
            error: `Analyzer ${analyzerName} failed with exit code ${code}`,
          });
        }

        // Collect output files
        const outputFiles = fs.existsSync(outputDir)
          ? fs.readdirSync(outputDir).map(f => ({
              name: f,
              path: path.join(outputDir, f),
              type: path.extname(f).slice(1),
              size: fs.statSync(path.join(outputDir, f)).size,
            }))
          : [];

        resolve({
          analyzer: analyzerName,
          exitCode: 0,
          jsonResults,
          outputDir,
          outputFiles,
          rawStdout: stdout,
        });
      });

      // Handle timeout
      if (options.timeout) {
        setTimeout(() => {
          proc.kill('SIGTERM');
          reject({ analyzer: analyzerName, error: 'Timeout exceeded' });
        }, options.timeout);
      }
    });
  }

  // Run multiple analyzers in sequence or parallel
  async runPipeline(inputPath, analyzerNames, options = {}) {
    const concurrency = options.concurrency || 2; // don't overload GPU
    const results = [];

    for (let i = 0; i < analyzerNames.length; i += concurrency) {
      const batch = analyzerNames.slice(i, i + concurrency);
      const batchResults = await Promise.allSettled(
        batch.map(name => this.runAnalyzer(name, inputPath, {
          ...options,
          onProgress: (data) => {
            if (options.onProgress) options.onProgress({ analyzer: name, ...data });
          },
        }))
      );

      batchResults.forEach((result, idx) => {
        results.push({
          analyzer: batch[idx],
          status: result.status,
          ...(result.status === 'fulfilled' ? result.value : { error: result.reason }),
        });
      });
    }

    return results;
  }

  // Kill a running analyzer
  killProcess(jobId) {
    const proc = this.runningProcesses.get(jobId);
    if (proc) {
      proc.kill('SIGTERM');
      this.runningProcesses.delete(jobId);
    }
  }

  killAll() {
    for (const [id, proc] of this.runningProcesses) {
      proc.kill('SIGTERM');
    }
    this.runningProcesses.clear();
  }
}
```

## 6.3 Analyzer Output Ingestion

```javascript
// src/services/analyzer-ingestor.js

class AnalyzerIngestor {
  constructor(db, ollamaService) {
    this.db = db;
    this.ollama = ollamaService;
  }

  // Ingest JSON results from an analyzer into the database
  async ingest(sightingId, analyzerResult) {
    const { analyzer, jsonResults, outputFiles } = analyzerResult;

    // Store raw results
    this.db.prepare(`
      INSERT INTO analysis_results (id, sighting_id, analyzer_name, result_json, created_at)
      VALUES (?, ?, ?, ?, datetime('now'))
    `).run(`${sightingId}-${analyzer}`, sightingId, analyzer, JSON.stringify(jsonResults));

    // Store chart data separately for UI rendering
    const charts = outputFiles.filter(f => f.name.endsWith('.png') || f.name.endsWith('.svg'));
    const reports = outputFiles.filter(f => f.name.endsWith('.md'));

    if (charts.length > 0) {
      this.db.prepare(`
        UPDATE analysis_results SET charts_json = ? WHERE id = ?
      `).run(JSON.stringify(charts.map(c => c.path)), `${sightingId}-${analyzer}`);
    }

    if (reports.length > 0) {
      const reportContent = reports.map(r =>
        require('fs').readFileSync(r.path, 'utf-8')
      ).join('\n\n---\n\n');
      this.db.prepare(`
        UPDATE analysis_results SET report_markdown = ? WHERE id = ?
      `).run(reportContent, `${sightingId}-${analyzer}`);
    }

    return { chartsStored: charts.length, reportsStored: reports.length };
  }

  // Synthesize all analyzer outputs for a sighting using Ollama
  async synthesize(sightingId) {
    const analyses = this.db.prepare(
      'SELECT * FROM analysis_results WHERE sighting_id = ?'
    ).all(sightingId);

    if (analyses.length === 0) return null;

    const synthesisInput = analyses.map(a => ({
      analyzer: a.analyzer_name,
      results: JSON.parse(a.result_json || '[]'),
      report: a.report_markdown?.slice(0, 1000),
    }));

    const response = await this.ollama.chat('qwen3-nothink:8b', [{
      role: 'system',
      content: `You are a UAP analysis synthesizer. You receive outputs from multiple specialized analyzers (motion tracking, spectral analysis, trajectory mapping, etc). Synthesize their findings into a unified assessment. Highlight agreements, contradictions, and overall anomaly indicators. Return JSON with: {summary, key_findings[], anomaly_score, confidence, contradictions[], recommendations[]}`,
    }, {
      role: 'user',
      content: JSON.stringify(synthesisInput),
    }], { temperature: 0.1 });

    try {
      return JSON.parse(response.message.content);
    } catch {
      return { summary: response.message.content, parseError: true };
    }
  }
}
```

## 6.4 Displaying Matplotlib Charts in Electron

The Python analyzers produce Matplotlib `.png` charts. Display them in the renderer:

```javascript
// Renderer-side: Display analyzer charts
async function displayAnalyzerCharts(sightingId) {
  const analyses = await window.aegisAI.getAnalysisResults(sightingId);

  const chartContainer = document.getElementById('chart-grid');
  chartContainer.innerHTML = '';

  for (const analysis of analyses) {
    if (!analysis.charts_json) continue;
    const chartPaths = JSON.parse(analysis.charts_json);

    for (const chartPath of chartPaths) {
      const img = document.createElement('img');
      // Electron can load local files with protocol
      img.src = `file://${chartPath}`;
      img.className = 'analyzer-chart';
      img.alt = `${analysis.analyzer_name} chart`;
      img.onclick = () => openChartFullscreen(chartPath);
      chartContainer.appendChild(img);
    }
  }
}
```

---

# 7. ANOMALY DETECTION SYSTEM

## 7.1 Multi-Factor Anomaly Scoring

```javascript
// src/services/anomaly-scorer.js

class AnomalyScorer {
  constructor(ollamaService) {
    this.ollama = ollamaService;
  }

  // Rule-based anomaly scoring (fast, no LLM needed)
  scoreRuleBased(sighting) {
    let score = 0;
    const factors = [];

    // Shape rarity (some shapes are more anomalous than others)
    const shapeScores = {
      'tic-tac': 25, 'triangle': 20, 'chevron': 18, 'diamond': 15,
      'disc': 12, 'cigar': 12, 'sphere': 8, 'amorphous': 10,
      'light': 5, 'other': 5,
    };
    score += shapeScores[sighting.shape] || 5;
    factors.push({ factor: 'shape', value: sighting.shape, contribution: shapeScores[sighting.shape] || 5 });

    // Behavior anomaly
    const behaviors = (sighting.behaviors || '').split(',').map(b => b.trim());
    const anomalousBehaviors = ['right-angle-turn', 'splitting', 'merging',
      'disappearing', 'accelerating', 'zigzag'];
    const matchedBehaviors = behaviors.filter(b => anomalousBehaviors.includes(b));
    const behaviorScore = matchedBehaviors.length * 10;
    score += behaviorScore;
    if (behaviorScore > 0) factors.push({ factor: 'behavior', value: matchedBehaviors, contribution: behaviorScore });

    // Silent + visible = anomalous
    if (behaviors.includes('silent') && sighting.luminosity !== 'none') {
      score += 10;
      factors.push({ factor: 'silent_visible', contribution: 10 });
    }

    // Duration extremes
    if (sighting.duration_seconds > 3600) {
      score += 10;
      factors.push({ factor: 'long_duration', value: sighting.duration_seconds, contribution: 10 });
    }

    // Multiple witnesses
    if (sighting.witness_count >= 5) {
      score += 10;
      factors.push({ factor: 'many_witnesses', value: sighting.witness_count, contribution: 10 });
    } else if (sighting.witness_count >= 2) {
      score += 5;
      factors.push({ factor: 'multiple_witnesses', value: sighting.witness_count, contribution: 5 });
    }

    // Sensor data available
    if (sighting.radar_data) {
      score += 15;
      factors.push({ factor: 'radar_confirmation', contribution: 15 });
    }

    // Near sensitive location
    const sensitiveTypes = ['military_base', 'nuclear_site'];
    if (sensitiveTypes.includes(sighting.near_poi_type)) {
      score += 10;
      factors.push({ factor: 'sensitive_location', value: sighting.near_poi_type, contribution: 10 });
    }

    return {
      score: Math.min(score, 100),
      factors,
      tier: score >= 80 ? 'CRITICAL' : score >= 60 ? 'HIGH' : score >= 40 ? 'MODERATE' : 'LOW',
    };
  }

  // LLM-enhanced anomaly assessment (slower, richer)
  async scoreLLM(sighting, analyzerResults = []) {
    const schema = {
      type: 'object',
      properties: {
        anomaly_score: { type: 'number', description: '0-100' },
        physics_violations: { type: 'array', items: { type: 'string' } },
        known_explanation_likelihood: { type: 'number', description: '0-1 probability this has a mundane explanation' },
        classification_confidence: { type: 'number', description: '0-1' },
        key_anomalies: { type: 'array', items: { type: 'string' } },
        suggested_classification: { type: 'string' },
        reasoning: { type: 'string' },
      },
    };

    const response = await this.ollama.client.chat({
      model: 'qwen3-nothink:8b',
      messages: [{
        role: 'system',
        content: `You are a scientific anomaly assessor. Evaluate UAP sightings for genuinely anomalous characteristics. Be skeptical — most sightings have mundane explanations. Score based on:
- Physics violations (impossible acceleration, right-angle turns at speed, etc.)
- Multiple independent sensor confirmations
- Multiple credible witnesses
- Behavior inconsistent with known aircraft/drones/natural phenomena
- Proximity to sensitive installations
A score of 80+ means genuinely unexplainable with current knowledge.
A score below 30 means likely conventional explanation.`,
      }, {
        role: 'user',
        content: JSON.stringify({ sighting, analyzerResults }),
      }],
      format: schema,
      stream: false,
      options: { temperature: 0.1 },
    });

    return JSON.parse(response.message.content);
  }

  // Combined scoring: fast rule-based + optional LLM refinement
  async score(sighting, analyzerResults = [], useLLM = true) {
    const ruleScore = this.scoreRuleBased(sighting);

    if (!useLLM) return ruleScore;

    // Only burn LLM tokens on interesting sightings
    if (ruleScore.score >= 30) {
      const llmScore = await this.scoreLLM(sighting, analyzerResults);
      return {
        ...ruleScore,
        llmScore: llmScore.anomaly_score,
        finalScore: Math.round((ruleScore.score * 0.4) + (llmScore.anomaly_score * 0.6)),
        physics_violations: llmScore.physics_violations,
        known_explanation_likelihood: llmScore.known_explanation_likelihood,
        reasoning: llmScore.reasoning,
      };
    }

    return { ...ruleScore, finalScore: ruleScore.score };
  }
}
```

## 7.2 Alert System

```javascript
// src/services/alert-system.js

class AlertSystem {
  constructor(db) {
    this.db = db;
    this.thresholds = {
      CRITICAL: 80,
      HIGH: 60,
      MODERATE: 40,
    };
    this.listeners = new Set();
  }

  // Register an alert listener (renderer subscribes via IPC)
  onAlert(callback) {
    this.listeners.add(callback);
    return () => this.listeners.delete(callback);
  }

  // Evaluate a sighting and emit alerts if warranted
  async evaluate(sighting, anomalyResult) {
    const score = anomalyResult.finalScore || anomalyResult.score;

    if (score >= this.thresholds.CRITICAL) {
      this.emit({
        level: 'CRITICAL',
        sightingId: sighting.id,
        score,
        title: `CRITICAL ANOMALY: ${sighting.shape} over ${sighting.location_name}`,
        description: anomalyResult.reasoning || `Anomaly score ${score}/100 with ${anomalyResult.factors?.length || 0} contributing factors.`,
        timestamp: new Date().toISOString(),
      });
    } else if (score >= this.thresholds.HIGH) {
      this.emit({
        level: 'HIGH',
        sightingId: sighting.id,
        score,
        title: `High-anomaly sighting: ${sighting.shape} - ${sighting.location_name}`,
        timestamp: new Date().toISOString(),
      });
    }
  }

  emit(alert) {
    // Store in DB
    this.db.prepare(`
      INSERT INTO alerts (id, level, sighting_id, score, title, description, timestamp)
      VALUES (?, ?, ?, ?, ?, ?, ?)
    `).run(`ALT-${Date.now()}`, alert.level, alert.sightingId, alert.score,
      alert.title, alert.description || '', alert.timestamp);

    // Notify all listeners
    for (const listener of this.listeners) {
      try { listener(alert); } catch {}
    }
  }
}
```

---

# 8. RECOMMENDED MODELS FOR EACH TASK

All of these are already installed on the User's system:

| Task | Primary Model | Fallback | Notes |
|------|--------------|----------|-------|
| **Image Analysis** | `qwen3-vl:8b` (6.1 GB) | `llava:7b` (4.7 GB) | qwen3-vl has spatial reasoning, GUI understanding |
| **High-Quality Image Analysis** | `qwen3-vl:32b` (20.9 GB) | `qwen3-vl:8b` | For critical sightings, much slower |
| **Uncensored Image Analysis** | `huihui_ai/qwen3-vl-abliterated:8b` | `qwen3-vl:8b` | Won't refuse unusual image requests |
| **Text Analysis / Classification** | `qwen3-nothink:8b` (5.2 GB) | `llama3.1:8b` | Fast, no thinking overhead |
| **Report Generation** | `qwen3:30b-nothink` (18.5 GB) | `gemma3:27b` | Better prose quality at scale |
| **Natural Language Queries** | `qwen3-nothink:8b` | `granite3.2:8b` | Good at structured JSON output |
| **Embeddings** | `nomic-embed-text` (274 MB) | N/A | 1024-dim, outperforms ada-002 |
| **Code/Query Generation** | `qwen3-coder:30b-nothink` | `qwen2.5-coder:14b` | For SQL generation tasks |
| **Deep Reasoning** | `qwen3:30b` (with thinking) | `deepseek-r1:32b` | Complex pattern analysis |

**Model Loading Strategy**: Keep `qwen3-nothink:8b` and `nomic-embed-text` loaded at all times (about 5.5 GB combined VRAM). Load vision and larger models on demand.

---

# 9. PERFORMANCE EXPECTATIONS

| Operation | Model | Expected Latency | Throughput |
|-----------|-------|-----------------|------------|
| Health check | N/A | 50-100ms | N/A |
| Single image classification | qwen3-vl:8b | 3-8 seconds | ~10/minute |
| Single image classification | qwen3-vl:32b | 10-25 seconds | ~3/minute |
| Text classification (sighting) | qwen3-nothink:8b | 1-3 seconds | ~30/minute |
| Embedding generation (single) | nomic-embed-text | 100-300ms | ~300/minute |
| Embedding generation (batch 10) | nomic-embed-text | 500ms-1s | ~600/minute |
| NL query parsing | qwen3-nothink:8b | 1-3 seconds | N/A |
| Full report generation | qwen3:30b-nothink | 15-45 seconds | ~2/minute |
| Anomaly scoring (rule-based) | N/A | <1ms | ~10,000/sec |
| Anomaly scoring (LLM) | qwen3-nothink:8b | 2-5 seconds | ~15/minute |
| Video analysis (20 frames) | qwen3-vl:8b | 60-160 seconds | N/A |
| Cosine similarity (1 vs 1000) | N/A (pure JS) | <10ms | ~100,000/sec |
| Python analyzer (single) | Varies | 5-120 seconds | Depends on analyzer |
| ONNX classification | Custom model | 50-200ms | ~300/minute |

**GPU Memory Budget** (assuming single GPU):

| Configuration | VRAM Required | Use Case |
|---------------|--------------|----------|
| Minimal (text only) | ~5.5 GB | qwen3-nothink:8b + nomic-embed-text |
| Standard (text + vision) | ~11 GB | Above + qwen3-vl:8b |
| Full (with large models) | ~24 GB | Above + qwen3:30b for reports |

---

# 10. COMPLETE AI PIPELINE DESIGN

## 10.1 End-to-End Pipeline: Import -> Analyze -> Classify -> Report

```
                          AEGIS AI PIPELINE
                          =================

 [1] IMPORT                [2] ANALYZE               [3] CLASSIFY
 +------------------+     +------------------+      +------------------+
 | User imports     |     | Python Analyzers |      | Ollama Vision    |
 | video/photo/     |---->| (19 scripts)     |----->| qwen3-vl:8b      |
 | report           |     | - Motion track   |      | - Image classify |
 +------------------+     | - Spectral       |      | - Object detect  |
                          | - Trajectory     |      +------------------+
                          | - Physics        |              |
                          +------------------+              |
                                  |                        |
                                  v                        v
                          +------------------+      +------------------+
                          | JSON Results     |      | Classification   |
                          | Enhanced Video   |      | JSON             |
                          | Charts (.png)    |      +------------------+
                          | Reports (.md)    |              |
                          +------------------+              |
                                  |                        |
                                  +--------+-------+-------+
                                           |
                                           v
 [4] EMBED & STORE           [5] SCORE               [6] REPORT
 +------------------+     +------------------+      +------------------+
 | nomic-embed-text |     | Rule-based score |      | qwen3:30b        |
 | Generate vectors |     | + LLM scoring    |      | Generate intel   |
 | Store in SQLite  |     | Multi-factor     |      | brief            |
 | Index for search |     | anomaly rating   |      | Store in DB      |
 +------------------+     +------------------+      +------------------+
         |                        |                        |
         v                        v                        v
 +------------------+     +------------------+      +------------------+
 | Similarity       |     | Alert System     |      | Rendered Report  |
 | search ready     |     | CRITICAL/HIGH/   |      | in AEGIS UI      |
 | Pattern clusters |     | MODERATE alerts  |      | with charts      |
 | RAG queries      |     | Real-time notify |      +------------------+
 +------------------+     +------------------+
```

## 10.2 Pipeline Orchestrator

```javascript
// src/services/pipeline-orchestrator.js

class PipelineOrchestrator {
  constructor({ ollamaService, db, pythonExecutor, analyzerIngestor,
                visionClassifier, anomalyScorer, ragEngine, reportGenerator, alertSystem }) {
    this.ollama = ollamaService;
    this.db = db;
    this.python = pythonExecutor;
    this.ingestor = analyzerIngestor;
    this.vision = visionClassifier;
    this.anomaly = anomalyScorer;
    this.rag = ragEngine;
    this.reports = reportGenerator;
    this.alerts = alertSystem;
  }

  // Full pipeline for a new sighting with media
  async processSighting(sighting, mediaFiles = [], options = {}) {
    const results = { stages: {}, sightingId: sighting.id };

    // Stage 1: Store sighting
    this.storeSighting(sighting);
    results.stages.stored = true;

    // Stage 2: Run Python analyzers on video/images (parallel where safe)
    if (mediaFiles.length > 0) {
      const videoFiles = mediaFiles.filter(f => f.type === 'video');
      const imageFiles = mediaFiles.filter(f => f.type === 'image');

      const analyzerNames = options.analyzers || [
        'motion_tracker', 'trajectory_analyzer', 'spectral_analyzer',
        'physics_validator', 'object_detector',
      ];

      for (const video of videoFiles) {
        const analyzerResults = await this.python.runPipeline(
          video.path, analyzerNames, { concurrency: 2, onProgress: options.onProgress }
        );
        for (const result of analyzerResults) {
          if (result.status === 'fulfilled') {
            await this.ingestor.ingest(sighting.id, result);
          }
        }
        results.stages.analyzers = analyzerResults;
      }

      // Stage 3: Vision classification on images
      for (const image of imageFiles) {
        const classification = await this.vision.classifyImage(image.path);
        results.stages.classification = classification;

        // Update sighting with classification data
        this.db.prepare(
          'UPDATE sightings SET shape = ?, behaviors = ? WHERE id = ?'
        ).run(
          classification.shape || sighting.shape,
          classification.motion_indicators || sighting.behaviors,
          sighting.id
        );
      }
    }

    // Stage 4: Generate embedding
    const embedding = await this.rag.indexSighting(sighting);
    results.stages.embedded = true;

    // Stage 5: Anomaly scoring
    const allAnalyses = this.db.prepare(
      'SELECT result_json FROM analysis_results WHERE sighting_id = ?'
    ).all(sighting.id).map(r => JSON.parse(r.result_json || '[]'));

    const anomalyResult = await this.anomaly.score(sighting, allAnalyses);
    this.db.prepare('UPDATE sightings SET anomaly_score = ? WHERE id = ?')
      .run(anomalyResult.finalScore, sighting.id);
    results.stages.anomalyScore = anomalyResult;

    // Stage 6: Alert check
    await this.alerts.evaluate(sighting, anomalyResult);

    // Stage 7: Synthesize analyzer outputs
    const synthesis = await this.ingestor.synthesize(sighting.id);
    results.stages.synthesis = synthesis;

    // Stage 8: Generate report (only for high-anomaly sightings, or on request)
    if (anomalyResult.finalScore >= 60 || options.forceReport) {
      const report = await this.reports.generateSightingReport(sighting.id);
      results.stages.report = { id: report.id, generated: true };
    }

    return results;
  }

  storeSighting(sighting) {
    this.db.prepare(`
      INSERT OR REPLACE INTO sightings
      (id, title, description, date, time, time_of_day, latitude, longitude,
       location_name, near_poi_type, shape, behaviors, color, luminosity,
       duration_seconds, witness_count, source)
      VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    `).run(
      sighting.id, sighting.title, sighting.description, sighting.date,
      sighting.time, sighting.time_of_day, sighting.latitude, sighting.longitude,
      sighting.location_name, sighting.near_poi_type, sighting.shape,
      sighting.behaviors, sighting.color, sighting.luminosity,
      sighting.duration_seconds, sighting.witness_count, sighting.source
    );
  }
}
```

## 10.3 Initialization Sequence (app startup)

```javascript
// src/init-ai.js — called from main.js on app ready

const Database = require('better-sqlite3');
const OllamaService = require('./services/ollama-service');
const PythonExecutor = require('./services/python-executor');
const VisionClassifier = require('./services/vision-classifier');
const AnomalyScorer = require('./services/anomaly-scorer');
const RAGEngine = require('./services/rag-engine');
const AnalyzerIngestor = require('./services/analyzer-ingestor');
const IntelligenceReportGenerator = require('./services/report-generator');
const AlertSystem = require('./services/alert-system');
const NaturalLanguageQueryEngine = require('./services/natural-language-query');
const PatternAnalyzer = require('./services/pattern-analyzer');
const PipelineOrchestrator = require('./services/pipeline-orchestrator');

async function initializeAI(app) {
  // 1. Database
  const dbPath = path.join(app.getPath('userData'), 'aegis.db');
  const db = new Database(dbPath);
  db.pragma('journal_mode = WAL');
  db.pragma('foreign_keys = ON');
  // Run schema creation (from Section 4.1)

  // 2. Ollama
  const ollama = new OllamaService();
  const status = await ollama.checkConnection();
  console.log(`Ollama: ${status.connected ? 'CONNECTED' : 'OFFLINE'} (v${status.version || 'N/A'})`);

  // 3. Python
  const python = new PythonExecutor('/path/to/analyzers');
  await python.detectPython();

  // 4. Services
  const vision = new VisionClassifier(ollama);
  const anomaly = new AnomalyScorer(ollama);
  const rag = new RAGEngine(ollama, db);
  const ingestor = new AnalyzerIngestor(db, ollama);
  const reports = new IntelligenceReportGenerator(ollama, db);
  const alerts = new AlertSystem(db);
  const nlQuery = new NaturalLanguageQueryEngine(ollama, db);
  const patterns = new PatternAnalyzer(ollama, db);

  // 5. Orchestrator
  const pipeline = new PipelineOrchestrator({
    ollamaService: ollama, db, pythonExecutor: python,
    analyzerIngestor: ingestor, visionClassifier: vision,
    anomalyScorer: anomaly, ragEngine: rag,
    reportGenerator: reports, alertSystem: alerts,
  });

  return {
    db, ollama, python, vision, anomaly, rag,
    ingestor, reports, alerts, nlQuery, patterns, pipeline,
  };
}

module.exports = { initializeAI };
```

---

# RESEARCH SOURCES

- [ollama/ollama-js (GitHub)](https://github.com/ollama/ollama-js) -- Official JavaScript client
- [Ollama API Documentation](https://github.com/ollama/ollama/blob/main/docs/api.md) -- REST API reference
- [ollama (npm)](https://www.npmjs.com/package/ollama) -- NPM package page
- [Qwen3-VL (Ollama Blog)](https://ollama.com/blog/qwen3-vl) -- Vision model capabilities
- [Qwen3-VL Model Page](https://ollama.com/library/qwen3-vl) -- Model details and API examples
- [nomic-embed-text (Ollama)](https://ollama.com/library/nomic-embed-text) -- Embedding model specs
- [Ollama Embedding Models Guide (2025)](https://collabnix.com/ollama-embedded-models-the-complete-technical-guide-to-local-ai-embeddings-in-2025/) -- Benchmarks
- [onnxruntime-node (npm)](https://www.npmjs.com/package/onnxruntime-node) -- On-device ONNX inference
- [ONNX Runtime Web Tutorials](https://onnxruntime.ai/docs/tutorials/web/) -- Image classification examples
- [NL-to-SQL with Local LLM and RAG](https://medium.com/@pramodima/natural-language-to-sql-with-the-help-of-local-llm-and-rag-69678f34f926) -- Query architecture
- [From English to SQL with Ollama](https://medium.com/@gantalaramu/from-english-to-sql-building-an-agentic-rag-using-ollama-llama-3-2-bigquery-59d2859a4721) -- Agent-based SQL
- [Build Vector Database with SQLite in Node.js](https://dev.to/sfundomhlungu/how-to-build-a-vector-database-with-sqlite-in-nodejs-1epd) -- Embedding storage
- [Semantic Search with Embeddings in JavaScript](https://dev.to/robertobutti/semantic-search-with-embeddings-in-javascript-a-hands-on-example-using-langchain-and-ollama-4b89) -- JS implementation
- [Ollama Embeddings Documentation](https://docs.ollama.com/capabilities/embeddings) -- Official embedding docs
- [Run Python from Node.js (GeeksforGeeks)](https://www.geeksforgeeks.org/run-python-script-node-js-using-child-process-spawn-method/) -- child_process patterns
- [Connecting Python 3 and Electron](https://www.ahmedbouchefra.com/connect-python-3-electron-nodejs-build-desktop-apps/) -- Electron+Python architecture
- [Testing qwen3-vl (DEV Community)](https://dev.to/aairom/testing-qwen3-vl-quite-impressive-3e3o) -- Vision model benchmarks
- [Best Embedding Models 2026](https://elephas.app/blog/best-embedding-models) -- Model comparison guide


---


# AEGIS Data Overlays & Visualization Research
## Tactical Command Center Component Analysis

---

## Table of Contents
1. [Layout System (Split-Panel)](#1-layout-system)
2. [Timeline / Event Scrubber](#2-timeline--event-scrubber)
3. [Charts and Graphs](#3-charts-and-graphs)
4. [Radar Display](#4-radar-display)
5. [Heat Maps](#5-heat-maps)
6. [Network Graph / Link Analysis](#6-network-graph--link-analysis)
7. [Data Ticker / Feed Display](#7-data-ticker--feed-display)
8. [Picture-in-Picture / Multi-View](#8-picture-in-picture--multi-view)
9. [Status Indicators and Gauges](#9-status-indicators-and-gauges)
10. [Alert System](#10-alert-system)
11. [Integration Architecture](#11-integration-architecture)
12. [Performance Considerations](#12-performance-considerations)
13. [Complete Package List](#13-complete-package-list)

---

## 1. Layout System

### RECOMMENDATION: **Dockview** (primary) + **Allotment** (simple splits)

| Library | Downloads/wk | Stars | Zero Deps | Framework | Save/Restore | Verdict |
|---------|-------------|-------|-----------|-----------|-------------|---------|
| golden-layout | 12,448 | 6,646 | No | Any | Yes (toConfig) | Legacy feel, v2 improved but still clunky |
| flexlayout-react | 54,694 | 1,256 | No | React only | Yes | Good but React-locked |
| allotment | ~30k | ~800 | No | React | No built-in | Great for simple splits, VS Code feel |
| **dockview** | ~15k | growing | **Yes** | React/Vue/Angular/Vanilla | **Yes** | Best overall for Electron |
| react-grid-layout | 100k+ | 20k+ | No | React | Yes | Grid-only, not dockable |

**Why Dockview wins for AEGIS:**
- Zero dependencies (critical for Electron bundle size)
- Full docking (tabs, groups, grids, splitviews) like Bloomberg Terminal
- Vanilla TypeScript support means no framework lock-in
- Built-in serialization for save/restore layouts
- Active development, modern codebase
- Supports floating panels (detachable windows)

**Use Allotment for:** Simple two-pane splits within a Dockview panel (e.g., splitting a detail view into map + metadata).

### Dark Tactical Theme Approach
```css
/* Dockview theme override */
.dockview-theme-dark {
  --dv-activegroup-visiblepanel-tab-background-color: #0a0e17;
  --dv-activegroup-hiddenpanel-tab-background-color: #060a12;
  --dv-inactivegroup-visiblepanel-tab-background-color: #0d1117;
  --dv-inactivegroup-hiddenpanel-tab-background-color: #060a12;
  --dv-tab-divider-color: #00f0ff15;
  --dv-activegroup-visiblepanel-tab-color: #00f0ff;
  --dv-separator-border: #00f0ff30;
  --dv-background-color: #030610;
}

/* Panel borders with tactical glow */
.dockview-groupview {
  border: 1px solid rgba(0, 240, 255, 0.15);
  box-shadow: inset 0 0 20px rgba(0, 240, 255, 0.03);
}
```

### Layout Configuration Save/Restore
```typescript
// Save layout to localStorage or electron-store
const saveLayout = () => {
  const layout = dockviewApi.toJSON();
  store.set('aegis-layout', JSON.stringify(layout));
};

// Restore layout
const restoreLayout = () => {
  const saved = store.get('aegis-layout');
  if (saved) {
    dockviewApi.fromJSON(JSON.parse(saved));
  }
};

// Auto-save on change
dockviewApi.onDidLayoutChange(() => saveLayout());
```

---

## 2. Timeline / Event Scrubber

### RECOMMENDATION: **Custom implementation with D3.js scales** (not vis-timeline)

**Why NOT vis-timeline:**
- Heavy dependency chain (vis-data, vis-util, moment.js)
- Difficult to theme for dark tactical look without fighting the CSS
- Zoom behavior is adequate but not smooth enough for video-level scrubbing
- Last meaningful update was 2023

**Why custom D3-based:**
- D3's `scaleTime` handles milliseconds-to-years zoom natively
- D3's `zoom` behavior provides smooth pan/zoom with inertia
- Complete control over rendering means full tactical theme support
- Canvas rendering for performance with thousands of event markers
- Can bind directly to CesiumJS clock for globe synchronization

### Core Implementation
```typescript
import * as d3 from 'd3';

interface TimelineEvent {
  id: string;
  timestamp: Date;
  type: 'sighting' | 'radar' | 'video' | 'report' | 'anomaly';
  lat: number;
  lon: number;
  severity: number;
}

const EVENT_COLORS: Record<string, string> = {
  sighting: '#00f0ff',   // cyan
  radar: '#ff6b35',      // orange
  video: '#a855f7',      // purple
  report: '#22c55e',     // green
  anomaly: '#ef4444',    // red
};

class TacticalTimeline {
  private svg: d3.Selection<SVGSVGElement, unknown, null, undefined>;
  private xScale: d3.ScaleTime<number, number>;
  private zoom: d3.ZoomBehavior<SVGSVGElement, unknown>;
  private width: number;
  private height: number;
  private onEventClick: (event: TimelineEvent) => void;

  constructor(container: HTMLElement, options: {
    onEventClick: (event: TimelineEvent) => void;
    onRangeChange: (start: Date, end: Date) => void;
  }) {
    this.width = container.clientWidth;
    this.height = 80;
    this.onEventClick = options.onEventClick;

    this.svg = d3.select(container)
      .append('svg')
      .attr('width', this.width)
      .attr('height', this.height)
      .style('background', '#060a12');

    // Time scale spanning full data range
    this.xScale = d3.scaleTime()
      .domain([new Date('1947-01-01'), new Date()])
      .range([0, this.width]);

    // Zoom: from decades down to seconds
    this.zoom = d3.zoom<SVGSVGElement, unknown>()
      .scaleExtent([1, 1e9]) // 1x = full range, 1e9 = sub-second
      .on('zoom', (event) => {
        const newScale = event.transform.rescaleX(this.xScale);
        this.renderAxis(newScale);
        this.renderEvents(newScale);
        options.onRangeChange(newScale.domain()[0], newScale.domain()[1]);
      });

    this.svg.call(this.zoom);

    // Axis group
    this.svg.append('g')
      .attr('class', 'timeline-axis')
      .attr('transform', `translate(0, ${this.height - 20})`);

    // Events group
    this.svg.append('g').attr('class', 'timeline-events');

    // Playhead
    this.svg.append('line')
      .attr('class', 'playhead')
      .attr('y1', 0)
      .attr('y2', this.height)
      .attr('stroke', '#ff0040')
      .attr('stroke-width', 2)
      .style('filter', 'drop-shadow(0 0 4px #ff0040)');
  }

  renderEvents(scale: d3.ScaleTime<number, number>) {
    // Canvas-based rendering for performance with 10k+ events
    // Each event is a small diamond or circle, color-coded by type
    // Cluster events when zoomed out, individual markers when zoomed in
  }

  setPlayhead(time: Date) {
    const x = this.xScale(time);
    this.svg.select('.playhead').attr('x1', x).attr('x2', x);
  }

  // Navigate globe to event location on click
  private handleEventClick(event: TimelineEvent) {
    this.setPlayhead(event.timestamp);
    this.onEventClick(event); // Triggers cesium.camera.flyTo()
  }
}
```

### Dark Tactical Theme
```css
.timeline-axis .tick text {
  fill: #4a6fa5;
  font-family: 'JetBrains Mono', monospace;
  font-size: 10px;
}
.timeline-axis .tick line,
.timeline-axis .domain {
  stroke: #1a2744;
}
/* Event markers get glow effect */
.event-marker {
  filter: drop-shadow(0 0 3px currentColor);
  cursor: pointer;
  transition: r 0.15s;
}
.event-marker:hover {
  r: 6;
  filter: drop-shadow(0 0 8px currentColor);
}
```

### npm packages needed
```
d3 (or just d3-scale, d3-zoom, d3-axis, d3-selection, d3-time-format)
```

---

## 3. Charts and Graphs

### RECOMMENDATION: **Apache ECharts**

| Library | Bundle Size | Dark Theme | Chart Types | GPU Accel | Glow Effects | Learning Curve |
|---------|------------|------------|-------------|-----------|-------------|----------------|
| Chart.js | 200KB | Manual CSS | ~8 basic | No | Plugin needed | Low |
| D3.js | 250KB | Manual | Unlimited | No | Manual SVG filters | High |
| **ECharts** | **1MB (tree-shakeable)** | **Built-in dark** | **30+** | **Canvas** | **Native shadowBlur** | **Medium** |
| Plotly.js | 3.5MB | Built-in | 40+ | WebGL option | Limited | Medium |

**Why ECharts wins for AEGIS:**
- Built-in `dark` theme plus full Theme Builder for customization
- Native `shadowBlur` and `shadowColor` on every element = instant glow/neon effect
- Canvas rendering handles real-time updates at 60fps
- Gauge charts, radar charts, scatter, heatmap, graph all built in
- Tree-shakeable: only import what you use
- 30+ chart types covers every AEGIS need in one library
- `echarts.registerTheme()` lets you define a global "AEGIS" theme once

### Tactical Theme Configuration
```typescript
import * as echarts from 'echarts/core';
import { LineChart, ScatterChart, RadarChart, GaugeChart } from 'echarts/charts';
import { CanvasRenderer } from 'echarts/renderers';

echarts.use([LineChart, ScatterChart, RadarChart, GaugeChart, CanvasRenderer]);

// Register AEGIS tactical theme
echarts.registerTheme('aegis', {
  backgroundColor: '#0a0e17',
  textStyle: {
    color: '#6b8ab8',
    fontFamily: "'JetBrains Mono', 'Fira Code', monospace",
  },
  color: [
    '#00f0ff', // primary cyan
    '#ff6b35', // alert orange
    '#a855f7', // anomaly purple
    '#22c55e', // safe green
    '#ef4444', // critical red
    '#fbbf24', // warning yellow
    '#3b82f6', // info blue
    '#ec4899', // accent pink
  ],
  title: {
    textStyle: { color: '#00f0ff', fontSize: 14 },
  },
  legend: {
    textStyle: { color: '#4a6fa5' },
  },
  categoryAxis: {
    axisLine: { lineStyle: { color: '#1a2744' } },
    axisTick: { lineStyle: { color: '#1a2744' } },
    axisLabel: { color: '#4a6fa5' },
    splitLine: { lineStyle: { color: '#0d1a30', type: 'dashed' } },
  },
  valueAxis: {
    axisLine: { lineStyle: { color: '#1a2744' } },
    axisTick: { lineStyle: { color: '#1a2744' } },
    axisLabel: { color: '#4a6fa5' },
    splitLine: { lineStyle: { color: '#0d1a30', type: 'dashed' } },
  },
});

// Example: Sighting frequency line chart with glow
const sightingChart = echarts.init(container, 'aegis');
sightingChart.setOption({
  grid: { top: 40, right: 20, bottom: 30, left: 50 },
  xAxis: { type: 'category', data: months },
  yAxis: { type: 'value', name: 'SIGHTINGS' },
  series: [{
    type: 'line',
    data: sightingCounts,
    smooth: true,
    lineStyle: {
      width: 2,
      shadowBlur: 10,
      shadowColor: '#00f0ff',
      shadowOffsetY: 0,
    },
    areaStyle: {
      color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
        { offset: 0, color: 'rgba(0, 240, 255, 0.25)' },
        { offset: 1, color: 'rgba(0, 240, 255, 0.0)' },
      ]),
    },
    itemStyle: {
      shadowBlur: 8,
      shadowColor: '#00f0ff',
    },
  }],
});
```

### Gauge Display (Threat Level / Anomaly Score)
```typescript
const gaugeOption = {
  series: [{
    type: 'gauge',
    startAngle: 210,
    endAngle: -30,
    min: 0,
    max: 100,
    pointer: {
      itemStyle: {
        color: '#ff0040',
        shadowBlur: 10,
        shadowColor: '#ff0040',
      },
    },
    axisLine: {
      lineStyle: {
        width: 15,
        color: [
          [0.3, '#22c55e'],  // SAFE
          [0.6, '#fbbf24'],  // CAUTION
          [0.8, '#ff6b35'],  // WARNING
          [1.0, '#ef4444'],  // CRITICAL
        ],
      },
    },
    axisTick: { lineStyle: { color: '#1a2744' } },
    splitLine: { lineStyle: { color: '#1a2744' } },
    axisLabel: { color: '#4a6fa5', fontSize: 10 },
    detail: {
      formatter: '{value}%',
      color: '#00f0ff',
      fontSize: 22,
      fontFamily: 'JetBrains Mono',
      offsetCenter: [0, '70%'],
    },
    data: [{ value: 72, name: 'ANOMALY SCORE' }],
  }],
};
```

### npm packages needed
```
echarts
```
That's it. One package. Scatter plots, line charts, radar/spider charts, gauges, heatmaps, and graph/network all built in.

---

## 4. Radar Display

### RECOMMENDATION: **Custom Canvas implementation**

No npm package exists that looks like an actual military radar sweep. This must be custom built. Canvas is the right choice over SVG (performance) and CSS (flexibility).

### Full Implementation
```typescript
class TacticalRadar {
  private canvas: HTMLCanvasElement;
  private ctx: CanvasRenderingContext2D;
  private angle: number = 0;
  private contacts: RadarContact[] = [];
  private center: { x: number; y: number };
  private radius: number;
  private animationId: number;

  interface RadarContact {
    id: string;
    bearing: number;   // degrees from north
    range: number;      // 0-1 normalized distance
    type: 'unknown' | 'aircraft' | 'anomaly';
    age: number;        // frames since last sweep hit
    intensity: number;  // 0-1 brightness
  }

  constructor(container: HTMLElement, size: number = 300) {
    this.canvas = document.createElement('canvas');
    this.canvas.width = size * window.devicePixelRatio;
    this.canvas.height = size * window.devicePixelRatio;
    this.canvas.style.width = `${size}px`;
    this.canvas.style.height = `${size}px`;
    container.appendChild(this.canvas);

    this.ctx = this.canvas.getContext('2d')!;
    this.ctx.scale(window.devicePixelRatio, window.devicePixelRatio);

    this.center = { x: size / 2, y: size / 2 };
    this.radius = (size / 2) - 10;

    this.animate();
  }

  private animate = () => {
    const ctx = this.ctx;
    const { center, radius } = this;
    const size = this.canvas.style.width.replace('px', '');

    // Fade previous frame (creates trail effect)
    ctx.fillStyle = 'rgba(0, 8, 4, 0.08)';
    ctx.fillRect(0, 0, +size, +size);

    // Range rings
    ctx.strokeStyle = 'rgba(0, 240, 255, 0.15)';
    ctx.lineWidth = 0.5;
    for (let i = 1; i <= 4; i++) {
      ctx.beginPath();
      ctx.arc(center.x, center.y, (radius / 4) * i, 0, Math.PI * 2);
      ctx.stroke();
    }

    // Cross hairs (N/S/E/W bearing lines)
    ctx.strokeStyle = 'rgba(0, 240, 255, 0.1)';
    ctx.beginPath();
    ctx.moveTo(center.x, center.y - radius);
    ctx.lineTo(center.x, center.y + radius);
    ctx.moveTo(center.x - radius, center.y);
    ctx.lineTo(center.x + radius, center.y);
    ctx.stroke();

    // Bearing labels
    ctx.fillStyle = 'rgba(0, 240, 255, 0.4)';
    ctx.font = '9px "JetBrains Mono"';
    ctx.textAlign = 'center';
    ctx.fillText('N', center.x, center.y - radius + 12);
    ctx.fillText('S', center.x, center.y + radius - 4);
    ctx.fillText('E', center.x + radius - 8, center.y + 3);
    ctx.fillText('W', center.x - radius + 8, center.y + 3);

    // Sweep line with gradient
    const sweepAngle = (this.angle * Math.PI) / 180 - Math.PI / 2;
    const gradient = ctx.createConicalGradient
      ? null // Not yet standard
      : (() => {
        // Sweep glow: draw arc trail
        const trailLength = 30; // degrees
        for (let i = trailLength; i > 0; i--) {
          const trailAngle = sweepAngle - (i * Math.PI) / 180;
          const alpha = (1 - i / trailLength) * 0.3;
          ctx.strokeStyle = `rgba(0, 255, 100, ${alpha})`;
          ctx.lineWidth = 1;
          ctx.beginPath();
          ctx.moveTo(center.x, center.y);
          ctx.lineTo(
            center.x + Math.cos(trailAngle) * radius,
            center.y + Math.sin(trailAngle) * radius
          );
          ctx.stroke();
        }
      })();

    // Main sweep line
    ctx.strokeStyle = 'rgba(0, 255, 100, 0.8)';
    ctx.shadowBlur = 15;
    ctx.shadowColor = '#00ff64';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(center.x, center.y);
    ctx.lineTo(
      center.x + Math.cos(sweepAngle) * radius,
      center.y + Math.sin(sweepAngle) * radius
    );
    ctx.stroke();
    ctx.shadowBlur = 0;

    // Draw contacts (blips)
    this.contacts.forEach(contact => {
      const contactAngle = (contact.bearing * Math.PI) / 180 - Math.PI / 2;
      const dist = contact.range * radius;
      const cx = center.x + Math.cos(contactAngle) * dist;
      const cy = center.y + Math.sin(contactAngle) * dist;

      // Fade contacts over time (brighter when sweep just passed)
      const angleDiff = ((this.angle - contact.bearing) % 360 + 360) % 360;
      const freshness = angleDiff < 30 ? 1 - (angleDiff / 30) : 0;
      const alpha = Math.max(0.2, freshness);

      const colors = {
        unknown: '#fbbf24',
        aircraft: '#22c55e',
        anomaly: '#ff0040',
      };

      ctx.fillStyle = colors[contact.type];
      ctx.globalAlpha = alpha;
      ctx.shadowBlur = 8;
      ctx.shadowColor = colors[contact.type];
      ctx.beginPath();
      ctx.arc(cx, cy, 3, 0, Math.PI * 2);
      ctx.fill();
      ctx.globalAlpha = 1;
      ctx.shadowBlur = 0;
    });

    // Center dot
    ctx.fillStyle = '#00f0ff';
    ctx.shadowBlur = 6;
    ctx.shadowColor = '#00f0ff';
    ctx.beginPath();
    ctx.arc(center.x, center.y, 2, 0, Math.PI * 2);
    ctx.fill();
    ctx.shadowBlur = 0;

    // Outer ring
    ctx.strokeStyle = 'rgba(0, 240, 255, 0.3)';
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.arc(center.x, center.y, radius, 0, Math.PI * 2);
    ctx.stroke();

    // Advance sweep angle
    this.angle = (this.angle + 1.2) % 360;
    this.animationId = requestAnimationFrame(this.animate);
  }

  updateContacts(contacts: RadarContact[]) {
    this.contacts = contacts;
  }

  destroy() {
    cancelAnimationFrame(this.animationId);
    this.canvas.remove();
  }
}
```

### npm packages needed
```
None - pure Canvas API
```

---

## 5. Heat Maps

### RECOMMENDATION: **Multi-layer approach**

| Heat Map Type | Technology | Justification |
|--------------|-----------|---------------|
| Globe sighting density | **CesiumJS + custom GLSL** | Native integration, GPU shader-based |
| 2D geographic overlay | **deck.gl HeatmapLayer** | GPU-accelerated Gaussian KDE, smooth animation |
| Temporal heat map | **ECharts heatmap** | Built into ECharts, matches chart theme |
| Correlation matrix | **ECharts heatmap** | Same library, consistent styling |

### CesiumJS Globe Heat Map
```typescript
// Using custom material with GLSL shader for globe heatmap
// This approach renders directly on the globe surface
const heatmapMaterial = new Cesium.Material({
  fabric: {
    type: 'HeatMap',
    uniforms: {
      image: heatmapCanvas, // Generated from heatmap.js or custom
      strength: 0.8,
    },
    source: `
      czm_material czm_getMaterial(czm_materialInput materialInput) {
        czm_material material = czm_getDefaultMaterial(materialInput);
        vec4 color = texture(image, materialInput.st);
        material.diffuse = color.rgb;
        material.alpha = color.a * strength;
        material.emission = color.rgb * 0.5; // Glow effect
        return material;
      }
    `,
  },
});

// Apply to rectangle primitive covering the globe region
const heatmapPrimitive = new Cesium.GroundPrimitive({
  geometryInstances: new Cesium.GeometryInstance({
    geometry: new Cesium.RectangleGeometry({
      rectangle: Cesium.Rectangle.fromDegrees(-180, -90, 180, 90),
    }),
  }),
  appearance: new Cesium.MaterialAppearance({ material: heatmapMaterial }),
});
```

### Animated Temporal Heat Map (ECharts)
```typescript
// Shows when sightings happen - hour of day vs day of week
const temporalHeatmap = {
  tooltip: { position: 'top' },
  grid: { top: 30, bottom: 30, left: 60, right: 30 },
  xAxis: {
    type: 'category',
    data: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
    axisLabel: { color: '#4a6fa5' },
  },
  yAxis: {
    type: 'category',
    data: Array.from({ length: 24 }, (_, i) => `${i}:00`),
    axisLabel: { color: '#4a6fa5' },
  },
  visualMap: {
    min: 0,
    max: 50,
    calculable: true,
    orient: 'horizontal',
    left: 'center',
    bottom: 0,
    inRange: {
      color: ['#0a0e17', '#0d2847', '#1a4a7a', '#00a0c0', '#00f0ff'],
    },
    textStyle: { color: '#4a6fa5' },
  },
  series: [{
    type: 'heatmap',
    data: sightingsByHourDay, // [[dayIdx, hourIdx, count], ...]
    itemStyle: {
      borderColor: '#0a0e17',
      borderWidth: 1,
    },
    emphasis: {
      itemStyle: {
        shadowBlur: 10,
        shadowColor: '#00f0ff',
      },
    },
  }],
};
```

### npm packages needed
```
heatmap.js    (for generating heat map textures to feed to CesiumJS)
echarts       (for 2D temporal and correlation heat maps)
```

Note: deck.gl is optional. If CesiumJS is already rendering the globe, use native CesiumJS primitives with GLSL shaders instead of adding another heavy dependency. Only bring in deck.gl if you need its specific GPU aggregation features and are willing to manage the CesiumJS overlay integration (which is not officially supported and requires manual Canvas synchronization).

---

## 6. Network Graph / Link Analysis

### RECOMMENDATION: **Cytoscape.js**

| Library | Rendering | Graph Analysis | Layouts | Large Graphs | Intelligence Use Case |
|---------|-----------|---------------|---------|-------------|----------------------|
| **cytoscape.js** | Canvas | **PageRank, betweenness, clustering** | 10+ built-in | ~5k nodes | **Best fit** |
| sigma.js | WebGL | None built-in | Force-atlas2 | 100k+ nodes | Overkill for AEGIS |
| d3-force | SVG | None | Force only | ~1k nodes | Too low-level |
| vis-network | Canvas | Some | Several | ~3k nodes | OK but heavier |

**Why Cytoscape.js wins for link analysis:**
- Built-in graph theory algorithms: PageRank, betweenness centrality, community detection
- These are exactly what intelligence analysts use to find key nodes in a network
- Rich styling API with state-based styles (hover, selected, flagged)
- Compound nodes (group related sightings into clusters)
- Extension ecosystem: `cytoscape-cola`, `cytoscape-dagre`, `cytoscape-fcose` for layout variety
- Event-rich API for interaction (click, hover, drag, box-select)

### Implementation
```typescript
import cytoscape from 'cytoscape';
import fcose from 'cytoscape-fcose';

cytoscape.use(fcose);

const cy = cytoscape({
  container: document.getElementById('link-analysis'),
  style: [
    // Node styles by type
    {
      selector: 'node[type="sighting"]',
      style: {
        'background-color': '#00f0ff',
        'border-color': '#00f0ff',
        'border-width': 1,
        'label': 'data(label)',
        'color': '#8ab4d8',
        'font-size': '10px',
        'font-family': 'JetBrains Mono',
        'text-outline-color': '#0a0e17',
        'text-outline-width': 2,
        'width': 20,
        'height': 20,
        'shadow-blur': 10,
        'shadow-color': '#00f0ff',
        'shadow-opacity': 0.5,
      },
    },
    {
      selector: 'node[type="witness"]',
      style: {
        'background-color': '#a855f7',
        'border-color': '#a855f7',
        'shape': 'diamond',
        'shadow-blur': 10,
        'shadow-color': '#a855f7',
        'shadow-opacity': 0.5,
      },
    },
    {
      selector: 'node[type="location"]',
      style: {
        'background-color': '#22c55e',
        'border-color': '#22c55e',
        'shape': 'hexagon',
        'shadow-blur': 10,
        'shadow-color': '#22c55e',
        'shadow-opacity': 0.5,
      },
    },
    // Edge styles
    {
      selector: 'edge',
      style: {
        'line-color': 'rgba(0, 240, 255, 0.3)',
        'width': 1,
        'curve-style': 'bezier',
        'target-arrow-shape': 'triangle',
        'target-arrow-color': 'rgba(0, 240, 255, 0.3)',
      },
    },
    {
      selector: 'edge[strength > 0.7]',
      style: {
        'line-color': '#ff6b35',
        'width': 2,
        'target-arrow-color': '#ff6b35',
      },
    },
    // Highlighted state
    {
      selector: ':selected',
      style: {
        'border-width': 3,
        'border-color': '#ff0040',
        'shadow-blur': 20,
        'shadow-color': '#ff0040',
      },
    },
  ],
  layout: {
    name: 'fcose',
    animate: true,
    animationDuration: 1000,
    randomize: false,
    nodeDimensionsIncludeLabels: true,
  },
  // Dark background handled by container CSS
});

// Graph analysis: find most connected sightings
const centralNodes = cy.nodes().betweennessCentrality();
const pageRank = cy.elements().pageRank();

// Highlight high-centrality nodes
cy.nodes().forEach(node => {
  const rank = pageRank.rank(node);
  if (rank > 0.05) {
    node.style('width', 30 + rank * 100);
    node.style('height', 30 + rank * 100);
  }
});
```

### npm packages needed
```
cytoscape
cytoscape-fcose     (fast compound spring embedder layout)
cytoscape-cola      (constraint-based layout)
cytoscape-popper    (tooltips with tippy.js)
```

---

## 7. Data Ticker / Feed Display

### RECOMMENDATION: **Custom CSS + JavaScript** (no package needed)

A Bloomberg-style ticker is simple enough that a package would add unnecessary weight. The key is smooth CSS animation with JavaScript controlling the data injection.

### Implementation
```typescript
class TacticalTicker {
  private container: HTMLElement;
  private track: HTMLElement;
  private feeds: Map<string, TickerFeed> = new Map();

  interface TickerItem {
    id: string;
    source: string;      // 'ADSB' | 'WEATHER' | 'NUFORC' | 'ALERT' | 'SYSTEM'
    priority: 'low' | 'medium' | 'high' | 'critical';
    text: string;
    timestamp: Date;
    onClick?: () => void;
  }

  constructor(container: HTMLElement) {
    this.container = container;
    this.container.innerHTML = `
      <div class="ticker-wrapper">
        <div class="ticker-label">LIVE FEED</div>
        <div class="ticker-track"></div>
      </div>
    `;
    this.track = this.container.querySelector('.ticker-track')!;
  }

  addItem(item: TickerItem) {
    const el = document.createElement('span');
    el.className = `ticker-item priority-${item.priority}`;
    el.innerHTML = `
      <span class="ticker-source">[${item.source}]</span>
      <span class="ticker-time">${this.formatTime(item.timestamp)}</span>
      <span class="ticker-text">${item.text}</span>
    `;
    if (item.onClick) {
      el.style.cursor = 'pointer';
      el.addEventListener('click', item.onClick);
    }
    this.track.appendChild(el);

    // Remove old items (keep last 50)
    while (this.track.children.length > 50) {
      this.track.removeChild(this.track.firstChild!);
    }

    // Scroll to new item
    this.track.scrollTo({
      left: this.track.scrollWidth,
      behavior: 'smooth',
    });
  }

  private formatTime(d: Date): string {
    return d.toISOString().slice(11, 19) + 'Z';
  }
}
```

### CSS
```css
.ticker-wrapper {
  display: flex;
  align-items: center;
  height: 28px;
  background: #060a12;
  border-top: 1px solid rgba(0, 240, 255, 0.15);
  border-bottom: 1px solid rgba(0, 240, 255, 0.15);
  overflow: hidden;
  font-family: 'JetBrains Mono', monospace;
  font-size: 11px;
}

.ticker-label {
  padding: 0 12px;
  color: #00f0ff;
  background: rgba(0, 240, 255, 0.08);
  height: 100%;
  display: flex;
  align-items: center;
  white-space: nowrap;
  border-right: 1px solid rgba(0, 240, 255, 0.15);
  text-shadow: 0 0 8px rgba(0, 240, 255, 0.5);
}

.ticker-track {
  display: flex;
  gap: 24px;
  overflow-x: auto;
  scrollbar-width: none;
  padding: 0 12px;
  white-space: nowrap;
  /* Auto-scroll animation for continuous mode */
  /* animation: ticker-scroll 30s linear infinite; */
}

.ticker-item {
  display: inline-flex;
  gap: 6px;
  align-items: center;
  padding: 2px 0;
}

.ticker-source {
  color: #4a6fa5;
}

.ticker-time {
  color: #2d4a6f;
}

.ticker-text {
  color: #8ab4d8;
}

/* Priority colors */
.priority-critical .ticker-source { color: #ef4444; text-shadow: 0 0 6px #ef4444; }
.priority-critical .ticker-text { color: #fca5a5; }
.priority-high .ticker-source { color: #ff6b35; text-shadow: 0 0 6px #ff6b35; }
.priority-medium .ticker-source { color: #fbbf24; }
.priority-low .ticker-source { color: #4a6fa5; }

/* Continuous scroll mode */
@keyframes ticker-scroll {
  0% { transform: translateX(0); }
  100% { transform: translateX(-50%); }
}
```

### npm packages needed
```
None - pure HTML/CSS/JS
```

---

## 8. Picture-in-Picture / Multi-View

### RECOMMENDATION: **Custom implementation using Dockview panels + HTML5 video**

This integrates naturally with the Dockview layout system. Each video feed becomes a Dockview panel that can be docked, floated, tabbed, or maximized.

### Implementation Approach
```typescript
// Each PiP window is a Dockview panel with a video element
interface VideoFeed {
  id: string;
  label: string;
  src: string;         // video URL or MediaStream
  type: 'file' | 'stream' | 'webcam';
}

class VideoPanel {
  private video: HTMLVideoElement;
  private overlay: HTMLElement;

  constructor(container: HTMLElement, feed: VideoFeed) {
    container.innerHTML = `
      <div class="video-panel">
        <video autoplay muted playsinline></video>
        <div class="video-overlay">
          <span class="video-label">${feed.label}</span>
          <span class="video-time"></span>
        </div>
        <div class="video-controls">
          <button class="btn-expand" title="Expand">&#x26F6;</button>
          <button class="btn-compare" title="Compare">&#x229E;</button>
        </div>
      </div>
    `;

    this.video = container.querySelector('video')!;
    this.video.src = feed.src;
  }

  // Side-by-side comparison mode
  enableComparison(otherVideo: HTMLVideoElement) {
    // Uses CSS clip-path with a draggable divider
    // Left side shows this video, right side shows otherVideo
  }

  // Overlay mode (transparency slider)
  enableOverlay(otherVideo: HTMLVideoElement, opacity: number = 0.5) {
    // Stacks videos with adjustable opacity
  }
}
```

### CSS
```css
.video-panel {
  position: relative;
  width: 100%;
  height: 100%;
  background: #000;
}

.video-panel video {
  width: 100%;
  height: 100%;
  object-fit: contain;
}

.video-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  display: flex;
  justify-content: space-between;
  padding: 4px 8px;
  background: linear-gradient(to bottom, rgba(0,0,0,0.7), transparent);
  font-family: 'JetBrains Mono', monospace;
  font-size: 10px;
}

.video-label {
  color: #00f0ff;
  text-shadow: 0 0 6px rgba(0, 240, 255, 0.5);
}

.video-time {
  color: #4a6fa5;
}

/* Floating PiP preview */
.pip-preview {
  position: absolute;
  width: 200px;
  height: 150px;
  border: 1px solid rgba(0, 240, 255, 0.3);
  box-shadow: 0 0 15px rgba(0, 0, 0, 0.8);
  cursor: pointer;
  z-index: 100;
  transition: transform 0.2s;
}
.pip-preview:hover {
  transform: scale(1.05);
  border-color: #00f0ff;
}
```

### npm packages needed
```
None - native HTML5 video + Dockview panels
```

---

## 9. Status Indicators and Gauges

### RECOMMENDATION: **Custom CSS + ECharts gauges**

Simple status lights and progress bars are CSS-only. Complex gauges use ECharts (already included for charts).

### Status Lights (CSS only)
```css
.status-indicator {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 11px;
  color: #6b8ab8;
}

.status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  position: relative;
}

/* Active - pulsing green */
.status-dot.active {
  background: #22c55e;
  box-shadow: 0 0 6px #22c55e;
  animation: pulse-green 2s ease-in-out infinite;
}

/* Warning - pulsing amber */
.status-dot.warning {
  background: #fbbf24;
  box-shadow: 0 0 6px #fbbf24;
  animation: pulse-amber 1.5s ease-in-out infinite;
}

/* Error - pulsing red */
.status-dot.error {
  background: #ef4444;
  box-shadow: 0 0 6px #ef4444;
  animation: pulse-red 1s ease-in-out infinite;
}

/* Offline - dim */
.status-dot.offline {
  background: #374151;
}

@keyframes pulse-green {
  0%, 100% { box-shadow: 0 0 4px #22c55e; }
  50% { box-shadow: 0 0 12px #22c55e, 0 0 20px rgba(34, 197, 94, 0.3); }
}

@keyframes pulse-amber {
  0%, 100% { box-shadow: 0 0 4px #fbbf24; }
  50% { box-shadow: 0 0 12px #fbbf24, 0 0 20px rgba(251, 191, 36, 0.3); }
}

@keyframes pulse-red {
  0%, 100% { box-shadow: 0 0 4px #ef4444; }
  50% { box-shadow: 0 0 14px #ef4444, 0 0 24px rgba(239, 68, 68, 0.3); }
}
```

### Analysis Progress Bar
```css
.progress-tactical {
  width: 100%;
  height: 4px;
  background: #0d1a30;
  border-radius: 2px;
  overflow: hidden;
  position: relative;
}

.progress-tactical-fill {
  height: 100%;
  background: linear-gradient(90deg, #00f0ff, #00a0ff);
  box-shadow: 0 0 8px rgba(0, 240, 255, 0.5);
  transition: width 0.3s ease;
  position: relative;
}

/* Animated scan line on the progress bar */
.progress-tactical-fill::after {
  content: '';
  position: absolute;
  top: 0;
  right: 0;
  width: 30px;
  height: 100%;
  background: linear-gradient(90deg, transparent, rgba(255,255,255,0.3));
  animation: scan 1.5s ease-in-out infinite;
}

.progress-stage-label {
  font-family: 'JetBrains Mono', monospace;
  font-size: 9px;
  color: #4a6fa5;
  text-transform: uppercase;
  letter-spacing: 1px;
  margin-top: 4px;
}
```

### Data Freshness Indicator
```typescript
class FreshnessIndicator {
  private element: HTMLElement;
  private lastUpdate: Date;

  constructor(container: HTMLElement, label: string) {
    this.element = document.createElement('div');
    this.element.className = 'freshness-indicator';
    this.element.innerHTML = `
      <span class="freshness-dot"></span>
      <span class="freshness-label">${label}</span>
      <span class="freshness-time">--:--:--</span>
    `;
    container.appendChild(this.element);

    // Update relative time every second
    setInterval(() => this.updateDisplay(), 1000);
  }

  markFresh() {
    this.lastUpdate = new Date();
    this.element.querySelector('.freshness-dot')!.className = 'freshness-dot active';
  }

  private updateDisplay() {
    if (!this.lastUpdate) return;
    const seconds = Math.floor((Date.now() - this.lastUpdate.getTime()) / 1000);
    const dot = this.element.querySelector('.freshness-dot')!;

    if (seconds < 30) {
      dot.className = 'status-dot active';
    } else if (seconds < 120) {
      dot.className = 'status-dot warning';
    } else {
      dot.className = 'status-dot error';
    }

    this.element.querySelector('.freshness-time')!.textContent =
      seconds < 60 ? `${seconds}s ago` :
      seconds < 3600 ? `${Math.floor(seconds/60)}m ago` :
      `${Math.floor(seconds/3600)}h ago`;
  }
}
```

### npm packages needed
```
echarts   (already included - for circular gauge displays)
```

---

## 10. Alert System

### RECOMMENDATION: **Custom implementation with Web Audio API for sound cues**

### Implementation
```typescript
type AlertLevel = 'info' | 'caution' | 'warning' | 'critical';

interface Alert {
  id: string;
  level: AlertLevel;
  title: string;
  message: string;
  timestamp: Date;
  location?: { lat: number; lon: number };
  autoClose?: number;  // ms, 0 = manual close
  sound?: boolean;
}

const ALERT_CONFIG: Record<AlertLevel, {
  color: string;
  glow: string;
  icon: string;
  sound: string;
  duration: number;
}> = {
  info:     { color: '#3b82f6', glow: 'rgba(59,130,246,0.3)',  icon: 'ℹ', sound: 'info.wav',     duration: 5000 },
  caution:  { color: '#fbbf24', glow: 'rgba(251,191,36,0.3)',  icon: '⚠', sound: 'caution.wav',  duration: 8000 },
  warning:  { color: '#ff6b35', glow: 'rgba(255,107,53,0.3)',  icon: '⚠', sound: 'warning.wav',  duration: 12000 },
  critical: { color: '#ef4444', glow: 'rgba(239,68,68,0.3)',   icon: '🔴', sound: 'critical.wav', duration: 0 }, // manual close
};

class AlertSystem {
  private container: HTMLElement;
  private history: Alert[] = [];
  private audioCtx: AudioContext;
  private onLocationPulse: (lat: number, lon: number, color: string) => void;

  constructor(options: {
    container: HTMLElement;
    onLocationPulse: (lat: number, lon: number, color: string) => void;
  }) {
    this.container = options.container;
    this.onLocationPulse = options.onLocationPulse;
    this.audioCtx = new AudioContext();
  }

  dispatch(alert: Alert) {
    this.history.unshift(alert);
    this.showToast(alert);

    if (alert.level === 'critical') {
      this.showBanner(alert);
    }

    if (alert.location) {
      this.onLocationPulse(
        alert.location.lat,
        alert.location.lon,
        ALERT_CONFIG[alert.level].color
      );
    }

    if (alert.sound !== false) {
      this.playSound(alert.level);
    }
  }

  private showToast(alert: Alert) {
    const config = ALERT_CONFIG[alert.level];
    const toast = document.createElement('div');
    toast.className = `alert-toast alert-${alert.level}`;
    toast.innerHTML = `
      <div class="alert-icon">${config.icon}</div>
      <div class="alert-content">
        <div class="alert-title">${alert.title}</div>
        <div class="alert-message">${alert.message}</div>
        <div class="alert-time">${alert.timestamp.toISOString().slice(11,19)}Z</div>
      </div>
      <button class="alert-close">&times;</button>
    `;

    toast.querySelector('.alert-close')!.addEventListener('click', () => {
      toast.classList.add('alert-exit');
      setTimeout(() => toast.remove(), 300);
    });

    this.container.appendChild(toast);

    // Animate in
    requestAnimationFrame(() => toast.classList.add('alert-visible'));

    // Auto-close
    if (config.duration > 0) {
      setTimeout(() => {
        toast.classList.add('alert-exit');
        setTimeout(() => toast.remove(), 300);
      }, config.duration);
    }
  }

  private showBanner(alert: Alert) {
    const banner = document.createElement('div');
    banner.className = 'alert-banner';
    banner.innerHTML = `
      <span class="alert-banner-icon">⚠ CRITICAL</span>
      <span class="alert-banner-text">${alert.title}: ${alert.message}</span>
      <button class="alert-banner-dismiss">DISMISS</button>
    `;
    document.body.prepend(banner);
    requestAnimationFrame(() => banner.classList.add('banner-visible'));

    banner.querySelector('.alert-banner-dismiss')!.addEventListener('click', () => {
      banner.classList.remove('banner-visible');
      setTimeout(() => banner.remove(), 300);
    });
  }

  private playSound(level: AlertLevel) {
    // Simple synthesized alert tones using Web Audio API
    const osc = this.audioCtx.createOscillator();
    const gain = this.audioCtx.createGain();
    osc.connect(gain);
    gain.connect(this.audioCtx.destination);

    const freqs: Record<AlertLevel, number> = {
      info: 440,
      caution: 660,
      warning: 880,
      critical: 1100,
    };

    osc.frequency.value = freqs[level];
    osc.type = 'sine';
    gain.gain.setValueAtTime(0.1, this.audioCtx.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.001, this.audioCtx.currentTime + 0.5);
    osc.start();
    osc.stop(this.audioCtx.currentTime + 0.5);
  }

  getHistory(): Alert[] {
    return this.history;
  }
}
```

### CSS
```css
/* Toast container - top right */
.alert-container {
  position: fixed;
  top: 40px;
  right: 16px;
  z-index: 9999;
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-width: 380px;
}

.alert-toast {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 10px 14px;
  background: #0a0e17;
  border-radius: 4px;
  border-left: 3px solid;
  font-family: 'JetBrains Mono', monospace;
  font-size: 11px;
  transform: translateX(110%);
  transition: transform 0.3s ease, opacity 0.3s ease;
  opacity: 0;
}

.alert-toast.alert-visible {
  transform: translateX(0);
  opacity: 1;
}

.alert-toast.alert-exit {
  transform: translateX(110%);
  opacity: 0;
}

.alert-info     { border-color: #3b82f6; box-shadow: 0 0 15px rgba(59,130,246,0.15); }
.alert-caution  { border-color: #fbbf24; box-shadow: 0 0 15px rgba(251,191,36,0.15); }
.alert-warning  { border-color: #ff6b35; box-shadow: 0 0 15px rgba(255,107,53,0.15); }
.alert-critical {
  border-color: #ef4444;
  box-shadow: 0 0 20px rgba(239,68,68,0.2);
  animation: alert-pulse 1s ease-in-out infinite;
}

@keyframes alert-pulse {
  0%, 100% { box-shadow: 0 0 15px rgba(239,68,68,0.15); }
  50% { box-shadow: 0 0 25px rgba(239,68,68,0.3); }
}

.alert-title { color: #e2e8f0; font-weight: bold; }
.alert-message { color: #8ab4d8; margin-top: 2px; }
.alert-time { color: #2d4a6f; margin-top: 4px; }
.alert-close {
  background: none;
  border: none;
  color: #4a6fa5;
  cursor: pointer;
  font-size: 16px;
  padding: 0 4px;
}

/* Critical banner */
.alert-banner {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  background: linear-gradient(90deg, #1a0000, #2d0000, #1a0000);
  border-bottom: 1px solid #ef4444;
  color: #fca5a5;
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px 16px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 12px;
  z-index: 10000;
  transform: translateY(-100%);
  transition: transform 0.3s ease;
}

.alert-banner.banner-visible {
  transform: translateY(0);
}

.alert-banner-icon {
  color: #ef4444;
  font-weight: bold;
  text-shadow: 0 0 8px rgba(239, 68, 68, 0.5);
  animation: blink 1s step-end infinite;
}

@keyframes blink {
  50% { opacity: 0.3; }
}

.alert-banner-dismiss {
  margin-left: auto;
  background: rgba(239, 68, 68, 0.15);
  border: 1px solid rgba(239, 68, 68, 0.3);
  color: #ef4444;
  padding: 4px 12px;
  cursor: pointer;
  font-family: 'JetBrains Mono', monospace;
  font-size: 10px;
}
```

### Globe Location Pulse (CesiumJS integration)
```typescript
// Flash/pulse effect on the globe at alert location
function pulseGlobeLocation(viewer: Cesium.Viewer, lat: number, lon: number, color: string) {
  const entity = viewer.entities.add({
    position: Cesium.Cartesian3.fromDegrees(lon, lat),
    ellipse: {
      semiMinorAxis: 50000, // 50km radius
      semiMajorAxis: 50000,
      material: new Cesium.ColorMaterialProperty(
        Cesium.Color.fromCssColorString(color).withAlpha(0.4)
      ),
      outline: true,
      outlineColor: Cesium.Color.fromCssColorString(color),
    },
  });

  // Animate expansion and fade
  let frame = 0;
  const maxFrames = 60;
  const animateId = setInterval(() => {
    frame++;
    const progress = frame / maxFrames;
    const radius = 50000 + progress * 200000;
    const alpha = 0.4 * (1 - progress);

    entity.ellipse!.semiMinorAxis = new Cesium.ConstantProperty(radius);
    entity.ellipse!.semiMajorAxis = new Cesium.ConstantProperty(radius);
    entity.ellipse!.material = new Cesium.ColorMaterialProperty(
      Cesium.Color.fromCssColorString(color).withAlpha(alpha)
    );

    if (frame >= maxFrames) {
      clearInterval(animateId);
      viewer.entities.remove(entity);
    }
  }, 16);
}
```

### npm packages needed
```
None - Web Audio API + CSS animations + CesiumJS entities
```

---

## 11. Integration Architecture

### Event Bus Pattern

All components communicate through a central event bus. This keeps components decoupled and allows any panel to react to events from any other panel.

```typescript
// Central event bus for cross-component communication
type AegisEvent =
  | { type: 'TIMELINE_NAVIGATE'; timestamp: Date }
  | { type: 'GLOBE_FLY_TO'; lat: number; lon: number; alt?: number }
  | { type: 'EVENT_SELECTED'; eventId: string }
  | { type: 'ALERT_DISPATCH'; alert: Alert }
  | { type: 'FEED_UPDATE'; source: string; data: any }
  | { type: 'FILTER_CHANGE'; filters: FilterState }
  | { type: 'VIDEO_SEEK'; videoId: string; time: number }
  | { type: 'ANALYSIS_PROGRESS'; phase: string; percent: number }
  | { type: 'RADAR_CONTACT'; contact: RadarContact }
  | { type: 'LAYOUT_SAVE' }
  | { type: 'LAYOUT_RESTORE'; config: string };

class AegisEventBus {
  private listeners: Map<string, Set<Function>> = new Map();

  on<T extends AegisEvent['type']>(
    type: T,
    handler: (event: Extract<AegisEvent, { type: T }>) => void
  ) {
    if (!this.listeners.has(type)) {
      this.listeners.set(type, new Set());
    }
    this.listeners.get(type)!.add(handler);
    return () => this.listeners.get(type)?.delete(handler);
  }

  emit(event: AegisEvent) {
    this.listeners.get(event.type)?.forEach(handler => handler(event));
  }
}

// Singleton instance
export const aegisBus = new AegisEventBus();
```

### Data Flow Diagram
```
                    +-------------------+
                    |   AegisEventBus   |
                    +--------+----------+
                             |
        +--------------------+--------------------+
        |          |         |         |          |
   +----+----+ +--+---+ +---+---+ +---+---+ +----+----+
   |Timeline | |Globe | |Charts | |Network| |Alerts   |
   |Scrubber | |Cesium| |ECharts| |Cyto.js| |System   |
   +---------+ +------+ +-------+ +-------+ +---------+
        |          |         |         |          |
        +--------------------+--------------------+
                             |
                    +--------+----------+
                    |  Data Layer       |
                    |  (IPC to Python)  |
                    +-------------------+
```

### Component Communication Examples
```typescript
// Timeline click -> Globe flies to location + Charts highlight
aegisBus.on('EVENT_SELECTED', (e) => {
  const event = dataStore.getEvent(e.eventId);
  aegisBus.emit({ type: 'GLOBE_FLY_TO', lat: event.lat, lon: event.lon });
  aegisBus.emit({ type: 'TIMELINE_NAVIGATE', timestamp: event.timestamp });
  chartManager.highlight(event.timestamp);
  networkGraph.highlight(event.id);
});

// Alert with location -> Globe pulse + Ticker update + Toast
aegisBus.on('ALERT_DISPATCH', (e) => {
  alertSystem.dispatch(e.alert);
  if (e.alert.location) {
    pulseGlobeLocation(viewer, e.alert.location.lat, e.alert.location.lon, ALERT_CONFIG[e.alert.level].color);
  }
  ticker.addItem({
    id: e.alert.id,
    source: 'ALERT',
    priority: e.alert.level === 'critical' ? 'critical' : e.alert.level === 'warning' ? 'high' : 'medium',
    text: e.alert.title,
    timestamp: e.alert.timestamp,
  });
});

// Filter change -> All components update
aegisBus.on('FILTER_CHANGE', (e) => {
  timeline.applyFilters(e.filters);
  globe.applyFilters(e.filters);
  charts.applyFilters(e.filters);
  network.applyFilters(e.filters);
});
```

### IPC Bridge (Electron main <-> renderer)
```typescript
// preload.js - expose Python backend bridge
contextBridge.exposeInMainWorld('aegis', {
  // Real-time data streams
  onDataFeed: (callback: (data: any) => void) =>
    ipcRenderer.on('aegis:data-feed', (_, data) => callback(data)),

  // Python analysis requests
  analyze: (params: any) =>
    ipcRenderer.invoke('aegis:analyze', params),

  // Database queries
  query: (sql: string, params: any[]) =>
    ipcRenderer.invoke('aegis:query', sql, params),

  // Ollama AI analysis
  aiAnalyze: (prompt: string, context: any) =>
    ipcRenderer.invoke('aegis:ai-analyze', prompt, context),
});
```

---

## 12. Performance Considerations

### Rendering Budget
At 60fps, each frame has ~16ms. With multiple visualization components running simultaneously:

| Component | Renderer | Budget | Strategy |
|-----------|----------|--------|----------|
| Globe (CesiumJS) | WebGL | 8ms | Reduce terrain detail when other panels active |
| Charts (ECharts) | Canvas | 2ms | Throttle updates to 10fps when not focused |
| Timeline | Canvas/SVG | 1ms | Only re-render on zoom/scroll |
| Radar | Canvas | 1ms | requestAnimationFrame, skip frames if behind |
| Network Graph | Canvas | 2ms | Freeze layout after stabilization |
| Heat Map | GPU Shader | 1ms | Pre-compute, only update on data change |
| Ticker | DOM | <1ms | CSS animation, minimal DOM updates |
| Alerts | DOM | <1ms | Only on dispatch |

### Key Performance Rules

1. **Throttle chart updates**: Don't re-render ECharts more than 10x/sec. Use `setOption` with `notMerge: false` and `lazyUpdate: true`.

2. **Virtualize the timeline**: When zoomed out showing 10k+ events, cluster them. Only render individual markers when <500 are visible.

3. **Offscreen Canvas for radar**: Run radar animation on an OffscreenCanvas in a Web Worker to avoid main thread jank.

4. **Cytoscape layout caching**: Run `fcose` layout once, cache positions. Only re-run on data change.

5. **CesiumJS performance**:
   - Use `requestRenderMode: true` to only render on change
   - Reduce `maximumScreenSpaceError` for terrain when CPU is hot
   - Use `Entity` clustering for dense marker areas
   - Pre-generate heatmap textures, don't compute per-frame

6. **Memory management**: Clean up ECharts instances and Cytoscape instances when panels are closed in Dockview. Use `dispose()` methods.

7. **Web Workers**: Offload data processing (filtering, aggregation, correlation calculations) to Web Workers. Only send processed results to the renderer.

```typescript
// Example: Throttled chart update
class ThrottledChart {
  private pending = false;
  private latestData: any;

  update(data: any) {
    this.latestData = data;
    if (!this.pending) {
      this.pending = true;
      requestAnimationFrame(() => {
        this.chart.setOption({ series: [{ data: this.latestData }] }, { lazyUpdate: true });
        this.pending = false;
      });
    }
  }
}
```

---

## 13. Complete Package List

### Required (core dependencies)
```json
{
  "dependencies": {
    "dockview": "^4.x",
    "echarts": "^5.5",
    "cytoscape": "^3.30",
    "cytoscape-fcose": "^2.2",
    "d3-scale": "^4.0",
    "d3-zoom": "^3.0",
    "d3-axis": "^3.0",
    "d3-selection": "^3.0",
    "d3-time-format": "^4.0",
    "heatmap.js": "^2.0"
  }
}
```

### Optional (nice to have)
```json
{
  "optionalDependencies": {
    "cytoscape-cola": "^2.5",
    "cytoscape-popper": "^2.0",
    "allotment": "^1.0",
    "tippy.js": "^6.3"
  }
}
```

### NOT recommended (evaluated and rejected)
| Package | Reason |
|---------|--------|
| vis-timeline | Heavy deps, hard to theme, stale development |
| golden-layout | Dockview is newer and better for this use case |
| react-grid-layout | Grid-only, no docking/tabbing |
| Chart.js | No built-in glow effects, fewer chart types |
| Plotly.js | 3.5MB bundle, overkill |
| sigma.js | Overkill for AEGIS scale, no built-in graph analysis |
| d3-force (standalone) | Too low-level for link analysis |
| vis-network | Heavier than cytoscape for same features |
| deck.gl | No official CesiumJS integration, adds complexity |

### Font Recommendation
```css
/* Tactical monospace font stack */
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@300;400;500;700&display=swap');

/* Or bundle locally for Electron offline support */
@font-face {
  font-family: 'JetBrains Mono';
  src: url('../fonts/JetBrainsMono-Regular.woff2') format('woff2');
  font-weight: 400;
}
```

### Global Tactical Color Palette
```css
:root {
  /* Backgrounds */
  --aegis-bg-deep:     #030610;
  --aegis-bg-primary:  #0a0e17;
  --aegis-bg-panel:    #0d1117;
  --aegis-bg-surface:  #111827;

  /* Borders & lines */
  --aegis-border:      rgba(0, 240, 255, 0.15);
  --aegis-grid:        #0d1a30;

  /* Text */
  --aegis-text-bright: #e2e8f0;
  --aegis-text:        #8ab4d8;
  --aegis-text-muted:  #4a6fa5;
  --aegis-text-dim:    #2d4a6f;

  /* Accent colors */
  --aegis-cyan:        #00f0ff;
  --aegis-green:       #22c55e;
  --aegis-orange:      #ff6b35;
  --aegis-red:         #ef4444;
  --aegis-purple:      #a855f7;
  --aegis-yellow:      #fbbf24;
  --aegis-blue:        #3b82f6;
  --aegis-pink:        #ec4899;
  --aegis-critical:    #ff0040;

  /* Glows */
  --aegis-glow-cyan:   0 0 10px rgba(0, 240, 255, 0.3);
  --aegis-glow-green:  0 0 10px rgba(34, 197, 94, 0.3);
  --aegis-glow-red:    0 0 10px rgba(239, 68, 68, 0.3);
}
```

---

## Summary Decision Matrix

| Component | Solution | Package? | Complexity |
|-----------|----------|----------|------------|
| Layout System | Dockview | `dockview` | Medium |
| Timeline | Custom D3 scales + Canvas | `d3-*` (5 modules) | High |
| Charts & Gauges | Apache ECharts | `echarts` | Low-Medium |
| Radar Display | Custom Canvas | None | Medium |
| Globe Heat Maps | CesiumJS GLSL + heatmap.js | `heatmap.js` | Medium |
| 2D Heat Maps | ECharts heatmap | `echarts` (included) | Low |
| Network/Link Graph | Cytoscape.js | `cytoscape` + extensions | Medium |
| Data Ticker | Custom CSS/JS | None | Low |
| PiP / Multi-View | Dockview panels + HTML5 video | None (uses `dockview`) | Low |
| Status Indicators | Custom CSS | None | Low |
| Alert System | Custom + Web Audio | None | Medium |
| Event Communication | Custom Event Bus | None | Low |

**Total new npm packages: 9 required + 4 optional**
**Total custom implementations: 5 (radar, timeline, ticker, alerts, status indicators)**
