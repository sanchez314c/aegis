# Security Policy

## Supported Versions

| Version | Supported |
|---------|-----------|
| 1.0.x   | Yes       |

## Security Model

AEGIS implements several security measures:

- **Context Isolation**: Electron runs with `contextIsolation: true` and `nodeIntegration: false`. The renderer process cannot access Node.js APIs directly.
- **Preload Bridge**: All IPC communication goes through a controlled `contextBridge` API (`window.aegis.*`). No arbitrary IPC channels are exposed.
- **Content Security Policy**: CSP headers restrict script sources, image sources, connect sources, and font sources to known-safe origins.
- **Python Sidecar Auth**: The FastAPI backend requires a bearer token generated at startup. The token is passed via command-line argument and never exposed to the renderer.
- **XSS Prevention**: User-supplied data rendered in `innerHTML` is escaped via `_escapeHtml()` in the UI controller.
- **Path Sanitization**: File import operations validate paths and use controlled directory structures.
- **Sandbox Mode**: While `sandbox: false` is required for better-sqlite3 native module access, the preload script limits what the renderer can do.

## Known Considerations

- The app connects to external APIs (OpenSky, USGS, NOAA, CelesTrak, NASA, Open-Meteo) over HTTPS. These connections are listed in the CSP.
- Ollama runs on localhost:11434. If Ollama is exposed to the network, that's outside the scope of AEGIS security.
- Media files imported by the user are stored in the app's userData directory. File paths are not validated against symlink attacks.

## Reporting a Vulnerability

If you find a security vulnerability, please report it responsibly:

1. **Do not** open a public issue
2. Email the maintainer at software@jasonpaulmichaels.co with:
   - Description of the vulnerability
   - Steps to reproduce
   - Potential impact
3. You'll receive a response within 72 hours

## Author

J. Michaels - [sanchez314c](https://github.com/sanchez314c)
