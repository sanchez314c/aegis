# AEGIS - AI Agent Guide

## Repository Purpose

AEGIS is a UAP intelligence desktop application built on Electron 27 with a Python FastAPI backend. This document helps AI agents understand and work with the codebase.

## Entry Points

| Task | Start Here |
|------|------------|
| Electron main process | `src/main/main.js` |
| IPC API surface | `src/preload.js` |
| Frontend UI | `src/renderer/index.html` + `src/renderer/js/ui-controller.js` |
| 3D Globe | `src/renderer/js/globe.js` |
| Python backend | `python/aegis_server/app.py` |
| Database schema | `src/main/database.js` (createTables method) |
| Data feeds | `src/main/data-feeds.js` |
| AI integration | `src/main/ollama-service.js` |
| Styling | `src/renderer/css/design-system.css` (custom properties) |

## Architecture Pattern

```
Renderer (vanilla JS) --IPC via preload--> Main Process (Node.js)
                                              |
                                              +--> SQLite (better-sqlite3)
                                              +--> Ollama (localhost:11434)
                                              +--> Python FastAPI (random port, bearer auth)
                                              +--> External APIs (OpenSky, USGS, NOAA, etc.)
```

## Key Constraints

1. **No React/Vue/Angular** - The renderer is vanilla JS with direct DOM manipulation. Modules are loaded via `<script>` tags in index.html.
2. **Security boundary** - The preload script (`src/preload.js`) is the only bridge between renderer and main process. Never expose raw ipcRenderer.
3. **Python sidecar** - The FastAPI server is spawned as a child process. In dev mode it runs from source (`python3 -m aegis_server`). In production it's a PyInstaller binary.
4. **No external API keys required** - 7 of 11 data feeds work without API keys. The app should function with zero configuration.

## Database Tables

sightings, media, analyses, annotations, data_feeds, projects, project_sightings, sighting_embeddings, settings. Schema is defined in `database.js` createTables(). FTS5 virtual tables exist for sightings and feeds.

## Testing

No test framework is currently configured. Validation is done by launching the app and checking:
- Zero console errors on boot
- CesiumJS globe renders
- Python backend starts (check status bar)
- Ollama connects (if running)
- Data feeds populate (aircraft count in HUD)

## Dependencies to Know

- `cesium` - 3D globe engine, loaded from node_modules via script tag
- `better-sqlite3` - Native SQLite binding, requires `--build-from-source`
- `satellite.js` - TLE-to-position computation for satellite tracking
- `ollama` - Node.js client for Ollama API
- `sharp` - Image processing (thumbnails, resizing)
- `exiftool-vendored` - EXIF metadata extraction
- `echarts` - Charting library loaded from node_modules via script tag

## Build Commands

```bash
npm start              # Production mode
npm run dev            # Dev mode with DevTools
npm run dist:linux     # Build Linux packages (AppImage + DEB)
npm run dist:mac       # Build macOS DMG
npm run dist:win       # Build Windows NSIS installer
npm run python:dev     # Run Python backend standalone
```
