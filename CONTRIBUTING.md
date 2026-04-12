# Contributing to AEGIS

Thanks for your interest in contributing to AEGIS. This document covers the basics of how to get involved.

## Getting Started

1. Fork the repo and clone your fork
2. Install dependencies: `npm install --build-from-source && pip install -r python/requirements.txt`
3. Run from source: `./run-source-linux.sh` or `npx electron . --no-sandbox`
4. Create a feature branch from `main`

## Project Conventions

### Code Style

- **JavaScript**: Vanilla JS, no framework. ES6+ features, `const`/`let` only, no `var`. Classes for major components (AegisGlobe, UIController, VideoForensicsLab, etc.)
- **Python**: Standard Python 3.10+ with type hints. FastAPI for the backend server. Each analyzer is a class with an `analyze(media_path, options)` method.
- **CSS**: BEM-style naming (`block__element--modifier`), CSS custom properties defined in `design-system.css`
- **HTML**: Single `index.html` with all markup. No templating engine.

### Architecture Rules

- `contextIsolation: true`, `nodeIntegration: false` - all renderer-to-main communication goes through the preload bridge (`src/preload.js`)
- The preload bridge exposes `window.aegis.*` API namespace. Never access Node.js APIs directly from renderer code.
- Python analyzers run in a FastAPI sidecar process. Communication happens over HTTP/WebSocket on a random localhost port with bearer token auth.
- All database operations go through `DatabaseManager` in the main process, accessed via IPC from the renderer.

### Commit Messages

Use clear, descriptive commit messages. Prefix with the area of change:

- `[main]` - Electron main process changes
- `[renderer]` - Frontend UI changes
- `[python]` - Python backend/analyzer changes
- `[build]` - Build config, packaging, dependencies
- `[docs]` - Documentation only

### Adding a New Analyzer

1. Create `python/analyzers/your_analyzer.py` with a class that has an `analyze(media_path, options)` method
2. Add an entry to `ANALYZER_CATALOG` in `python/aegis_server/analyzer_registry.py`
3. Add any new Python dependencies to `python/requirements.txt`
4. Test it: `python -m aegis_server --port 9734 --data-dir /tmp/aegis-dev`

## Pull Requests

- Keep PRs focused on a single change
- Update `CHANGELOG.md` with your changes
- Make sure the app boots without errors before submitting
- Include screenshots for UI changes

## Reporting Bugs

Use the [bug report template](.github/ISSUE_TEMPLATE/bug_report.md). Include:
- Steps to reproduce
- Expected vs actual behavior
- Platform info (OS, Electron version)
- Console errors if applicable

## License

By contributing, you agree that your contributions will be licensed under the MIT License.
