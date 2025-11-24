// AEGIS — Aerial Event Global Intelligence System
// Electron Main Process

const { app, BrowserWindow, ipcMain, session, nativeTheme } = require('electron');
const path = require('path');
const crypto = require('crypto');
const { PythonBridge } = require('./python-bridge');
const { DatabaseManager } = require('./database');
const { OllamaService } = require('./ollama-service');
const { DataFeedManager } = require('./data-feeds');

// Globals
let mainWindow = null;
let pythonBridge = null;
let db = null;
let ollamaService = null;
let feedManager = null;
const authToken = crypto.randomBytes(32).toString('hex');

// ── APP PATHS ──
function getAppPaths() {
  const userData = app.getPath('userData');
  return {
    userData,
    data: path.join(userData, 'data'),
    database: path.join(userData, 'data', 'db'),
    media: path.join(userData, 'data', 'media'),
    imports: path.join(userData, 'data', 'media', 'imports'),
    thumbnails: path.join(userData, 'data', 'media', 'thumbnails'),
    analysisOutput: path.join(userData, 'data', 'analysis_output'),
    feeds: path.join(userData, 'data', 'feeds'),
    logs: path.join(userData, 'logs'),
  };
}

// ── WINDOW CREATION ──
function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1920,
    height: 1080,
    minWidth: 1280,
    minHeight: 720,
    frame: false,
    backgroundColor: '#05080f',
    titleBarStyle: 'hidden',
    webPreferences: {
      preload: path.join(__dirname, '..', 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: false, // Required for better-sqlite3 native module
      webgl: true,
      backgroundThrottling: false,
    },
    icon: path.join(__dirname, '..', 'assets', 'icon.png'),
    show: false,
  });

  mainWindow.loadFile(path.join(__dirname, '..', 'renderer', 'index.html'));

  // Log renderer console messages to main process stdout
  mainWindow.webContents.on('console-message', (event, level, message, line, sourceId) => {
    const prefix = ['[RENDERER]', '[RENDERER WARN]', '[RENDERER ERROR]'][level] || '[RENDERER]';
    console.log(`${prefix} ${message}`);
  });

  mainWindow.once('ready-to-show', () => {
    mainWindow.show();
    mainWindow.maximize();
    // Open DevTools in development
    if (process.argv.includes('--dev')) {
      mainWindow.webContents.openDevTools({ mode: 'detach' });
    }
  });

  mainWindow.on('closed', () => {
    mainWindow = null;
  });

  // ── CONTENT SECURITY POLICY ──
  session.defaultSession.webRequest.onHeadersReceived((details, callback) => {
    callback({
      responseHeaders: {
        ...details.responseHeaders,
        'Content-Security-Policy': [
          "default-src 'self'; " +
          "script-src 'self' 'unsafe-eval' blob:; " +
          "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; " +
          "img-src 'self' data: blob: https://basemaps.cartocdn.com https://tiles.stadiamaps.com https://*.arcgisonline.com https://gibs.earthdata.nasa.gov; " +
          "media-src 'self' blob: file:; " +
          "connect-src 'self' ws://127.0.0.1:* http://127.0.0.1:* https://opensky-network.org https://api.open-meteo.com https://celestrak.org https://api.nasa.gov https://services.swpc.noaa.gov https://earthquake.usgs.gov https://basemaps.cartocdn.com https://gibs.earthdata.nasa.gov https://services.arcgisonline.com http://localhost:11434; " +
          "font-src 'self' https://fonts.gstatic.com; " +
          "worker-src 'self' blob:;"
        ]
      }
    });
  });
}

// ── INITIALIZE SERVICES ──
async function initializeServices() {
  const paths = getAppPaths();
  const fs = require('fs');

  // Create all directories
  Object.values(paths).forEach(p => {
    fs.mkdirSync(p, { recursive: true });
  });

  // Initialize database
  db = new DatabaseManager(path.join(paths.database, 'aegis.db'));
  db.initialize();

  // Initialize Ollama service
  ollamaService = new OllamaService();

  // Initialize Python bridge
  pythonBridge = new PythonBridge(paths.data, authToken);

  // Start Python backend
  try {
    const port = await pythonBridge.start();
    console.log(`[AEGIS] Python backend started on port ${port}`);
  } catch (err) {
    console.error(`[AEGIS] Python backend failed to start: ${err.message}`);
    // App continues without Python backend — analysis features disabled
  }

  // Check Ollama
  const ollamaStatus = await ollamaService.checkConnection();
  console.log(`[AEGIS] Ollama: ${ollamaStatus.connected ? 'connected' : 'offline'}`);

  // Initialize data feeds
  feedManager = new DataFeedManager(db, mainWindow);
}

// ── IPC HANDLERS: WINDOW CONTROLS ──
ipcMain.on('window-minimize', () => mainWindow?.minimize());
ipcMain.on('window-maximize', () => {
  if (mainWindow?.isMaximized()) mainWindow.unmaximize();
  else mainWindow?.maximize();
});
ipcMain.on('window-close', () => mainWindow?.close());
ipcMain.handle('window-is-maximized', () => mainWindow?.isMaximized() ?? false);

// ── IPC HANDLERS: DATABASE — SIGHTINGS ──
ipcMain.handle('db:sightings:list', (_, filters) => db.listSightings(filters));
ipcMain.handle('db:sightings:get', (_, id) => db.getSighting(id));
ipcMain.handle('db:sightings:create', (_, data) => db.createSighting(data));
ipcMain.handle('db:sightings:update', (_, id, data) => db.updateSighting(id, data));
ipcMain.handle('db:sightings:delete', (_, id) => db.deleteSighting(id));
ipcMain.handle('db:sightings:search', (_, query) => db.searchSightings(query));

// ── IPC HANDLERS: DATABASE — MEDIA ──
ipcMain.handle('db:media:list', (_, sightingId) => db.listMedia(sightingId));
ipcMain.handle('db:media:get', (_, id) => db.getMedia(id));
ipcMain.handle('db:media:create', (_, data) => db.createMedia(data));
ipcMain.handle('db:media:delete', (_, id) => db.deleteMedia(id));

// ── IPC HANDLERS: DATABASE — ANALYSES ──
ipcMain.handle('db:analyses:list', (_, mediaId) => db.listAnalyses(mediaId));
ipcMain.handle('db:analyses:get', (_, id) => db.getAnalysis(id));
ipcMain.handle('db:analyses:update', (_, id, data) => db.updateAnalysis(id, data));

// ── IPC HANDLERS: DATABASE — SETTINGS ──
ipcMain.handle('db:settings:get', (_, key) => db.getSetting(key));
ipcMain.handle('db:settings:set', (_, key, value) => db.setSetting(key, value));
ipcMain.handle('db:settings:all', () => db.getAllSettings());

// ── IPC HANDLERS: DATABASE — PROJECTS ──
ipcMain.handle('db:projects:list', () => db.listProjects());
ipcMain.handle('db:projects:create', (_, data) => db.createProject(data));
ipcMain.handle('db:projects:addSighting', (_, projId, sightId) => db.addSightingToProject(projId, sightId));

// ── IPC HANDLERS: DATABASE — STATS ──
ipcMain.handle('db:stats', () => db.getStats());

// ── IPC HANDLERS: PYTHON ANALYSIS ──
ipcMain.handle('analysis:start', async (_, mediaId, analyzers, options) => {
  if (!pythonBridge?.port) throw new Error('Python backend not running');
  const res = await fetch(`http://127.0.0.1:${pythonBridge.port}/api/analysis/start`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${authToken}` },
    body: JSON.stringify({ media_id: mediaId, analyzers, options }),
  });
  return res.json();
});

ipcMain.handle('analysis:status', async (_, analysisId) => {
  if (!pythonBridge?.port) throw new Error('Python backend not running');
  const res = await fetch(`http://127.0.0.1:${pythonBridge.port}/api/analysis/${analysisId}/status`, {
    headers: { 'Authorization': `Bearer ${authToken}` },
  });
  return res.json();
});

ipcMain.handle('analysis:result', async (_, analysisId) => {
  if (!pythonBridge?.port) throw new Error('Python backend not running');
  const res = await fetch(`http://127.0.0.1:${pythonBridge.port}/api/analysis/${analysisId}/result`, {
    headers: { 'Authorization': `Bearer ${authToken}` },
  });
  return res.json();
});

ipcMain.handle('analysis:cancel', async (_, analysisId) => {
  if (!pythonBridge?.port) throw new Error('Python backend not running');
  const res = await fetch(`http://127.0.0.1:${pythonBridge.port}/api/analysis/${analysisId}/cancel`, {
    method: 'POST',
    headers: { 'Authorization': `Bearer ${authToken}` },
  });
  return res.json();
});

ipcMain.handle('analysis:types', async () => {
  if (!pythonBridge?.port) throw new Error('Python backend not running');
  const res = await fetch(`http://127.0.0.1:${pythonBridge.port}/api/analysis/types`, {
    headers: { 'Authorization': `Bearer ${authToken}` },
  });
  return res.json();
});

ipcMain.handle('analysis:ws-port', () => pythonBridge?.port ?? null);

// ── IPC HANDLERS: OLLAMA AI ──
ipcMain.handle('ollama:check', () => ollamaService.checkConnection());
ipcMain.handle('ollama:list-models', () => ollamaService.refreshModels());
ipcMain.handle('ollama:chat', (_, model, messages, opts) => ollamaService.chat(model, messages, opts));
ipcMain.handle('ollama:analyze-image', (_, model, imagePath, prompt) =>
  ollamaService.analyzeImage(model, imagePath, prompt));
ipcMain.handle('ollama:embed', (_, text, model) => ollamaService.embed(text, model));
ipcMain.handle('ollama:chat-json', (_, model, messages, schema) =>
  ollamaService.chatJSON(model, messages, schema));

// Streaming chat handler
ipcMain.on('ollama:chat-stream', async (event, model, messages, opts) => {
  try {
    for await (const chunk of ollamaService.chatStream(model, messages, opts)) {
      if (event.sender.isDestroyed()) break;
      event.sender.send('ollama:stream-chunk', chunk);
    }
    if (!event.sender.isDestroyed()) {
      event.sender.send('ollama:stream-done', { success: true });
    }
  } catch (err) {
    if (!event.sender.isDestroyed()) {
      event.sender.send('ollama:stream-done', { success: false, error: err.message });
    }
  }
});

// ── IPC HANDLERS: DATA FEEDS ──
ipcMain.handle('feeds:status', () => feedManager?.getStatus() ?? {});
ipcMain.handle('feeds:refresh', (_, source) => feedManager?.refresh(source));
ipcMain.handle('feeds:aircraft', () => feedManager?.getAircraft() ?? []);
ipcMain.handle('feeds:satellites', () => feedManager?.getSatellites() ?? []);
ipcMain.handle('feeds:weather', (_, lat, lon) => feedManager?.getWeather(lat, lon));
ipcMain.handle('feeds:earthquakes', () => feedManager?.getEarthquakes() ?? []);
ipcMain.handle('feeds:space-weather', () => feedManager?.getSpaceWeather() ?? {});

// ── IPC HANDLERS: SYSTEM INFO ──
ipcMain.handle('system:paths', () => getAppPaths());
ipcMain.handle('system:python-status', () => ({
  running: pythonBridge?.isRunning() ?? false,
  port: pythonBridge?.port ?? null,
}));
ipcMain.handle('system:version', () => ({
  app: app.getVersion(),
  electron: process.versions.electron,
  chrome: process.versions.chrome,
  node: process.versions.node,
  platform: `${process.platform} ${process.arch}`,
}));

// ── IPC HANDLERS: FILE IMPORT ──
ipcMain.handle('media:import', async (_, filePath, sightingId, copyFile) => {
  const fs = require('fs');
  const { v4: uuidv4 } = require('crypto');
  const id = crypto.randomUUID();
  const paths = getAppPaths();
  const ext = path.extname(filePath);
  const originalName = path.basename(filePath);

  let storedPath;
  if (copyFile !== false) {
    const now = new Date();
    const destDir = path.join(paths.imports, String(now.getFullYear()), String(now.getMonth() + 1).padStart(2, '0'));
    fs.mkdirSync(destDir, { recursive: true });
    storedPath = path.join(destDir, `${id}_${originalName}`);
    fs.copyFileSync(filePath, storedPath);
  } else {
    storedPath = filePath;
  }

  // Get file info
  const stat = fs.statSync(storedPath);
  const isVideo = ['.mp4', '.mov', '.avi', '.mkv', '.webm'].includes(ext.toLowerCase());
  const isImage = ['.jpg', '.jpeg', '.png', '.gif', '.tiff', '.bmp', '.webp'].includes(ext.toLowerCase());
  const mimeType = isVideo ? `video/${ext.slice(1)}` : isImage ? `image/${ext.slice(1)}` : 'application/octet-stream';
  const mediaType = isVideo ? 'video' : 'image';

  // Generate SHA256 hash
  const hashStream = require('crypto').createHash('sha256');
  hashStream.update(fs.readFileSync(storedPath));
  const hash = hashStream.digest('hex');

  const relativePath = copyFile !== false
    ? path.relative(paths.data, storedPath).split(path.sep).join('/')
    : storedPath;

  const mediaData = {
    id,
    sighting_id: sightingId || null,
    file_name: originalName,
    file_path: relativePath,
    file_size_bytes: stat.size,
    mime_type: mimeType,
    media_type: mediaType,
    hash_sha256: hash,
    is_reference: copyFile === false ? 1 : 0,
    imported_at: new Date().toISOString(),
  };

  db.createMedia(mediaData);
  return mediaData;
});

// ── APP LIFECYCLE ──
app.whenReady().then(async () => {
  createWindow();
  await initializeServices();

  // Send initial status to renderer
  mainWindow?.webContents.on('did-finish-load', () => {
    mainWindow.webContents.send('system:ready', {
      pythonRunning: pythonBridge?.isRunning() ?? false,
      pythonPort: pythonBridge?.port ?? null,
      ollamaConnected: ollamaService?.connected ?? false,
    });
  });
});

app.on('window-all-closed', () => {
  if (pythonBridge) pythonBridge.kill();
  if (db) db.close();
  app.quit();
});

app.on('before-quit', () => {
  if (pythonBridge) pythonBridge.kill();
  if (db) db.close();
});
