// AEGIS — Preload Script
// Secure contextBridge API exposure

const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('aegis', {
  // ── WINDOW CONTROLS ──
  minimize: () => ipcRenderer.send('window-minimize'),
  maximize: () => ipcRenderer.send('window-maximize'),
  close: () => ipcRenderer.send('window-close'),
  isMaximized: () => ipcRenderer.invoke('window-is-maximized'),

  // ── DATABASE: SIGHTINGS ──
  sightings: {
    list: (filters) => ipcRenderer.invoke('db:sightings:list', filters),
    get: (id) => ipcRenderer.invoke('db:sightings:get', id),
    create: (data) => ipcRenderer.invoke('db:sightings:create', data),
    update: (id, data) => ipcRenderer.invoke('db:sightings:update', id, data),
    delete: (id) => ipcRenderer.invoke('db:sightings:delete', id),
    search: (query) => ipcRenderer.invoke('db:sightings:search', query),
  },

  // ── DATABASE: MEDIA ──
  media: {
    list: (sightingId) => ipcRenderer.invoke('db:media:list', sightingId),
    get: (id) => ipcRenderer.invoke('db:media:get', id),
    import: (filePath, sightingId, copyFile) => ipcRenderer.invoke('media:import', filePath, sightingId, copyFile),
    delete: (id) => ipcRenderer.invoke('db:media:delete', id),
  },

  // ── DATABASE: ANALYSES ──
  analyses: {
    list: (mediaId) => ipcRenderer.invoke('db:analyses:list', mediaId),
    get: (id) => ipcRenderer.invoke('db:analyses:get', id),
    update: (id, data) => ipcRenderer.invoke('db:analyses:update', id, data),
  },

  // ── DATABASE: SETTINGS ──
  settings: {
    get: (key) => ipcRenderer.invoke('db:settings:get', key),
    set: (key, value) => ipcRenderer.invoke('db:settings:set', key, value),
    all: () => ipcRenderer.invoke('db:settings:all'),
  },

  // ── DATABASE: PROJECTS ──
  projects: {
    list: () => ipcRenderer.invoke('db:projects:list'),
    create: (data) => ipcRenderer.invoke('db:projects:create', data),
    addSighting: (projId, sightId) => ipcRenderer.invoke('db:projects:addSighting', projId, sightId),
  },

  // ── DATABASE: STATS ──
  stats: () => ipcRenderer.invoke('db:stats'),

  // ── PYTHON ANALYSIS ENGINE ──
  analysis: {
    start: (mediaId, analyzers, options) => ipcRenderer.invoke('analysis:start', mediaId, analyzers, options),
    status: (analysisId) => ipcRenderer.invoke('analysis:status', analysisId),
    result: (analysisId) => ipcRenderer.invoke('analysis:result', analysisId),
    cancel: (analysisId) => ipcRenderer.invoke('analysis:cancel', analysisId),
    types: () => ipcRenderer.invoke('analysis:types'),
    wsPort: () => ipcRenderer.invoke('analysis:ws-port'),
  },

  // ── OLLAMA AI ──
  ai: {
    check: () => ipcRenderer.invoke('ollama:check'),
    listModels: () => ipcRenderer.invoke('ollama:list-models'),
    chat: (model, messages, opts) => ipcRenderer.invoke('ollama:chat', model, messages, opts),
    chatJSON: (model, messages, schema) => ipcRenderer.invoke('ollama:chat-json', model, messages, schema),
    analyzeImage: (model, imagePath, prompt) => ipcRenderer.invoke('ollama:analyze-image', model, imagePath, prompt),
    embed: (text, model) => ipcRenderer.invoke('ollama:embed', text, model),
    chatStream: (model, messages, opts) => {
      ipcRenderer.send('ollama:chat-stream', model, messages, opts);
      return {
        onChunk: (cb) => ipcRenderer.on('ollama:stream-chunk', (_, chunk) => cb(chunk)),
        onDone: (cb) => ipcRenderer.on('ollama:stream-done', (_, result) => cb(result)),
        cancel: () => ipcRenderer.send('ollama:stream-cancel'),
        cleanup: () => {
          ipcRenderer.removeAllListeners('ollama:stream-chunk');
          ipcRenderer.removeAllListeners('ollama:stream-done');
        },
      };
    },
  },

  // ── DATA FEEDS ──
  feeds: {
    status: () => ipcRenderer.invoke('feeds:status'),
    refresh: (source) => ipcRenderer.invoke('feeds:refresh', source),
    aircraft: () => ipcRenderer.invoke('feeds:aircraft'),
    satellites: () => ipcRenderer.invoke('feeds:satellites'),
    weather: (lat, lon) => ipcRenderer.invoke('feeds:weather', lat, lon),
    earthquakes: () => ipcRenderer.invoke('feeds:earthquakes'),
    spaceWeather: () => ipcRenderer.invoke('feeds:space-weather'),
    onAircraft: (cb) => ipcRenderer.on('feed:aircraft', (_, data) => cb(data)),
    onEarthquakes: (cb) => ipcRenderer.on('feed:earthquakes', (_, data) => cb(data)),
    onSpaceWeather: (cb) => ipcRenderer.on('feed:space-weather', (_, data) => cb(data)),
    onSatellites: (cb) => ipcRenderer.on('feed:satellites', (_, data) => cb(data)),
  },

  // ── SYSTEM ──
  system: {
    paths: () => ipcRenderer.invoke('system:paths'),
    pythonStatus: () => ipcRenderer.invoke('system:python-status'),
    version: () => ipcRenderer.invoke('system:version'),
    onReady: (cb) => ipcRenderer.on('system:ready', (_, data) => cb(data)),
  },
});
