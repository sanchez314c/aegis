> **IN PROGRESS. USE AT YOUR OWN RISK.**
> This project is unfinished and changes without notice.

# AEGIS - Aerial Event Global Intelligence System

A Palantir-style desktop intelligence platform for tracking, analyzing, and investigating Unidentified Aerial Phenomena (UAPs). Built with Electron and Python, AEGIS combines real-time aerospace data feeds, forensic media analysis, AI-powered classification, and link analysis into a single tactical command center interface.

## What It Does

AEGIS pulls live data from 11 sources (aircraft ADS-B, USGS earthquakes, NOAA space weather, CelesTrak satellites, and more), renders it on a 3D CesiumJS globe with a dark tactical theme, and lets you import photos/videos for forensic analysis through 16 specialized Python analyzers. An integrated Ollama AI layer handles vision classification, natural language queries, embeddings for RAG search, and intelligence report generation.

## Key Features

- **3D Globe Visualization** - CesiumJS with CartoDB Dark Matter tiles, real-time aircraft tracking, satellite orbits computed via satellite.js, earthquake markers, and UAP sighting overlays
- **16 Python Analyzers** - Motion tracking, atmospheric analysis, physics simulation, ML classification, depth estimation, luminosity analysis, trajectory prediction, stereo vision, multispectral analysis, acoustic analysis, and more
- **Video Forensics Lab** - Frame-by-frame playback, Sobel edge detection, brightness/contrast/saturation filters, metadata extraction, frame export
- **Ollama AI Integration** - Vision classification (qwen3-vl), text queries (qwen3-nothink), embeddings (nomic-embed-text), structured report generation
- **SQLite Database** - WAL mode, FTS5 full-text search, 9 tables for sightings, media, analyses, annotations, projects, and embeddings
- **11 Live Data Feeds** - OpenSky aircraft, USGS earthquakes, NOAA space weather, CelesTrak satellites, Open-Meteo weather, NASA NEO, and more (7 need no API key)
- **Tactical UI** - Frameless window, custom title bar, sidebar navigation, resizable panels, radar sweep display, scrolling data ticker, alert system

## Tech Stack

**Frontend**: Electron 27, CesiumJS, ECharts, Cytoscape.js, D3.js, satellite.js, vanilla JS (no React/Vue)
**Backend**: Python FastAPI + uvicorn sidecar, 16 analyzer modules
**AI**: Ollama (localhost:11434) with vision, text, embedding, and JSON modes
**Database**: SQLite via better-sqlite3, WAL mode, FTS5
**Media**: sharp, exiftool-vendored, exifr, fluent-ffmpeg, ffmpeg-static
**Build**: electron-builder (macOS DMG, Windows NSIS, Linux AppImage/DEB)

## Quick Start

```bash
# Clone and install
git clone https://github.com/sanchez314c/aegis.git
cd aegis
npm install --build-from-source
pip install -r python/requirements.txt

# Run from source
./run-source-linux.sh

# Or manually
npx electron . --no-sandbox
```

See [docs/INSTALLATION.md](docs/INSTALLATION.md) for full setup instructions.

## Screenshots

The UI features a dark tactical theme with cyan accent colors, CRT scanline overlay, radar sweep animation, and glowing data readouts. The main workspace shows a 3D globe with real-time entity tracking, surrounded by a sidebar, detail panel, timeline bar, data ticker, and status bar.

## Project Structure

```
aegis/
  src/
    main/           # Electron main process (main.js, database.js, python-bridge.js, ollama-service.js, data-feeds.js)
    renderer/       # Frontend (index.html, CSS design system, JS modules)
    preload.js      # Secure IPC bridge (contextBridge API)
  python/
    aegis_server/   # FastAPI backend (app.py, analysis_manager.py, analyzer_registry.py)
    analyzers/      # 16 analysis modules (motion, luminosity, atmospheric, physics, etc.)
  build_resources/  # electron-builder assets
```

## License

MIT License - see [LICENSE](LICENSE)

## Author

J. Michaels
GitHub: [sanchez314c](https://github.com/sanchez314c)
