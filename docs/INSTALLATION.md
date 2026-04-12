# AEGIS Installation Guide

## Prerequisites

- **Node.js** 18+ (LTS recommended)
- **Python** 3.10+
- **npm** 9+
- **pip** 22+
- **Ollama** (optional, for AI features) - [ollama.ai](https://ollama.ai)

### Linux-Specific

- `build-essential` for compiling native modules (better-sqlite3, sharp)
- Electron on Linux requires either `--no-sandbox` flag or `kernel.unprivileged_userns_clone=1`

### macOS-Specific

- Xcode Command Line Tools for native module compilation

## Install from Source

```bash
# Clone the repository
git clone https://github.com/sanchez314c/aegis.git
cd aegis

# Install Node.js dependencies (builds native modules)
npm install --build-from-source

# Install Python dependencies
pip install -r python/requirements.txt
```

### Python Dependencies

The Python backend needs these packages (installed via requirements.txt):

- fastapi, uvicorn - Web server
- opencv-python - Video/image processing
- numpy, scipy - Scientific computing
- matplotlib - Plotting
- torch (CPU-only) - Neural network inference
- scikit-learn - ML classification
- Pillow - Image manipulation
- PyYAML - Config parsing
- python-multipart - File uploads
- websockets - Real-time progress streaming

## Running

### Quick Start (Linux)

```bash
./run-source-linux.sh
```

This script handles everything: checks for `node_modules`, installs deps if missing, sets the kernel namespace flag, and launches Electron.

### Manual Start

```bash
# Production mode
npx electron . --no-sandbox

# Development mode (opens DevTools)
npx electron . --dev --no-sandbox

# Or via npm scripts
npm start        # production
npm run dev      # development
```

### Python Backend Only

To run the Python analysis server standalone (for testing):

```bash
cd python
python -m aegis_server --port 9734 --data-dir /tmp/aegis-dev
```

## Ollama Setup (Optional)

AEGIS works without Ollama, but AI features (vision classification, text queries, embeddings, report generation) require it.

```bash
# Install Ollama
curl -fsSL https://ollama.ai/install.sh | sh

# Pull required models
ollama pull qwen3-vl:8b         # Vision classification
ollama pull qwen3-nothink:8b    # Text queries
ollama pull nomic-embed-text    # Embeddings for RAG
ollama pull qwen3:30b-nothink   # Report generation (optional, large)
```

Ollama runs on `localhost:11434` by default. AEGIS auto-detects it on startup.

## Building Distributable Packages

```bash
# Build for current platform
npm run dist:current

# Platform-specific builds
npm run dist:linux              # AppImage + DEB
npm run dist:linux:appimage     # AppImage only
npm run dist:linux:deb          # DEB only
npm run dist:mac                # macOS DMG (x64 + arm64)
npm run dist:win                # Windows NSIS installer

# All platforms
npm run dist
```

Output goes to the `dist/` directory.

## Data Storage

AEGIS stores all data in the Electron userData directory:

| Platform | Location |
|----------|----------|
| Linux | `~/.config/aegis/` |
| macOS | `~/Library/Application Support/aegis/` |
| Windows | `%APPDATA%/aegis/` |

Subdirectories: `data/db/` (SQLite), `data/media/imports/` (imported files), `data/media/thumbnails/`, `data/analysis_output/`, `data/feeds/`, `logs/`

## Troubleshooting

### "Error: Module did not self-register" (better-sqlite3)

Rebuild native modules for your Electron version:

```bash
npm run postinstall
# or
npx electron-rebuild
```

### Electron crashes with "credentials.cc: Permission denied"

```bash
sudo sysctl -w kernel.unprivileged_userns_clone=1
# or launch with --no-sandbox (run-source-linux.sh does this)
```

### Python backend won't start

Check that Python 3.10+ is installed and all deps are available:

```bash
python3 -c "import fastapi; import cv2; import torch; print('OK')"
```

### CesiumJS globe is blank

Check that `node_modules/cesium/Build/Cesium/` exists. If not, reinstall:

```bash
rm -rf node_modules
npm install --build-from-source
```
