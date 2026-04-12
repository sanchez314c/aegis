# AEGIS Development Guide

## Development Setup

```bash
git clone https://github.com/sanchez314c/aegis.git
cd aegis
npm install --build-from-source
pip install -r python/requirements.txt
```

## Running in Dev Mode

```bash
# Full app with DevTools
npm run dev

# Or use the launch script
./run-source-linux.sh

# Python backend standalone
npm run python:dev
```

Dev mode opens Chrome DevTools detached so you can inspect the renderer process.

## Project Structure

```
aegis/
  src/
    main/
      main.js              # Electron entry point, IPC handlers, service init
      database.js           # SQLite manager (better-sqlite3, WAL, FTS5)
      python-bridge.js      # FastAPI sidecar lifecycle management
      ollama-service.js     # Ollama AI client wrapper
      data-feeds.js         # 11 data feed sources with interval polling
    renderer/
      index.html            # Single HTML file, all markup
      css/
        design-system.css   # Custom properties, colors, typography, resets
        layout.css          # CSS Grid shell, titlebar, sidebar, workspace
        components.css      # Panels, badges, toggles, modals, buttons
        animations.css      # Scanline, pulses, slides, radar sweep
        video-forensics.css # Video lab layout and controls
      js/
        event-bus.js        # Singleton pub/sub event system
        globe.js            # CesiumJS 3D globe, entity rendering
        ui-controller.js    # View switching, modals, settings, status
        renderer.js         # Boot sequence, feed wiring, ticker
        video-forensics.js  # Frame-by-frame playback, filters, edge detection
        ai-assistant.js     # Ollama streaming chat, vision, analysis
        charts.js           # ECharts with custom dark theme
        panel-manager.js    # Resizable panel borders
        cesium-config.js    # CESIUM_BASE_URL configuration
    preload.js              # contextBridge API (window.aegis.*)
  python/
    aegis_server/
      __init__.py
      __main__.py           # CLI entry point
      app.py                # FastAPI routes and WebSocket
      analysis_manager.py   # Sequential analyzer pipeline
      analyzer_registry.py  # 16 analyzer catalog and lazy loading
    analyzers/
      _loader.py            # Dynamic module loader
      motion_analyzer.py    # Optical flow, motion vectors
      luminosity_analyzer.py # Light intensity, pulse patterns
      atmospheric_analyzer.py # Heat distortion, lensing
      physics_analyzer.py   # Trajectory, acceleration, energy
      signature_analyzer.py # EM/thermal signatures
      ml_classifier.py      # ML pattern classification
      depth_analyzer.py     # MiDaS depth estimation
      acoustic_analyzer.py  # Audio frequency analysis
      environmental_analyzer.py # Weather correlation
      trajectory_predictor.py # Path extrapolation
      multispectral_analyzer.py # Multi-band spectral
      light_reconstruction_analyzer.py # 3D light source
      reconstruction_analyzer.py # 3D shape reconstruction
      stereo_vision_analyzer.py # Stereo depth, parallax
      database_matcher.py   # Pattern matching
      dimensional_analyzer.py # Size estimation
    requirements.txt
  build_resources/          # electron-builder assets (icons)
  resources/                # App resources
  package.json              # Dependencies, scripts, build config
  run-source-linux.sh       # Linux launch script
```

## Build Commands

| Command | Description |
|---------|-------------|
| `npm start` | Run in production mode |
| `npm run dev` | Run with DevTools |
| `npm run dist` | Build all platforms |
| `npm run dist:linux` | Build Linux (AppImage + DEB) |
| `npm run dist:mac` | Build macOS DMG |
| `npm run dist:win` | Build Windows NSIS |
| `npm run pack` | Build unpacked (for testing) |
| `npm run clean` | Remove dist/, build/, cache |
| `npm run python:dev` | Run Python backend standalone |

## Adding Features

### New IPC Handler

1. Add the handler in `src/main/main.js`:
   ```js
   ipcMain.handle('my:channel', async (_, arg) => { ... });
   ```
2. Expose in `src/preload.js`:
   ```js
   myFeature: {
     doThing: (arg) => ipcRenderer.invoke('my:channel', arg),
   }
   ```
3. Call from renderer: `window.aegis.myFeature.doThing(arg)`

### New Data Feed

1. Add fetch method in `src/main/data-feeds.js`
2. Add interval in `startFeeds()`
3. Add getter method
4. Register IPC handler in `main.js`
5. Expose in `preload.js` under `feeds` namespace
6. Wire listener in `renderer.js`

### New Python Analyzer

1. Create `python/analyzers/my_analyzer.py`:
   ```python
   class MyAnalyzer:
       def __init__(self, config=None):
           self.config = config or {}

       def analyze(self, media_path, options=None):
           # Process media, return results dict
           return {"findings": [...], "confidence": 0.85}
   ```
2. Add entry to `ANALYZER_CATALOG` in `python/aegis_server/analyzer_registry.py`
3. Add any new dependencies to `python/requirements.txt`

### New UI View

1. Add nav button in `index.html` sidebar with `data-panel="myview"`
2. Add view content rendering in `ui-controller.js` `_switchView()` method
3. Add sidebar content for the view
4. Wire any data loading in `renderer.js`

## CSS Architecture

All styling uses BEM naming (`block__element--modifier`) with CSS custom properties:

- Colors: `--cyan`, `--amber`, `--red`, `--green`, `--violet`
- Backgrounds: `--bg-void`, `--bg-primary`, `--bg-elevated`, `--bg-surface`
- Text: `--text-primary`, `--text-secondary`, `--text-muted`
- Fonts: `--font-display` (Orbitron), `--font-body` (Rajdhani), `--font-mono` (Share Tech Mono), `--font-code` (JetBrains Mono)

## Tech Stack Details

- **No bundler** - Script tags in index.html, no webpack/vite/rollup
- **No framework** - Vanilla JS classes, direct DOM manipulation
- **CesiumJS** loaded from `node_modules/cesium/Build/Cesium/Cesium.js`
- **ECharts** loaded from `node_modules/echarts/dist/echarts.min.js`
- **All other deps** used via `require()` in main process only
