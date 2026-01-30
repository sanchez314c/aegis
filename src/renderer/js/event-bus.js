// ═══════════════════════════════════════════════════════════
//  AEGIS EVENT BUS — Central Cross-Component Communication
// ═══════════════════════════════════════════════════════════

class EventBus {
  constructor() {
    this._listeners = new Map();
    this._onceListeners = new Map();
  }

  on(event, callback) {
    if (!this._listeners.has(event)) {
      this._listeners.set(event, new Set());
    }
    this._listeners.get(event).add(callback);
    return () => this.off(event, callback);
  }

  once(event, callback) {
    if (!this._onceListeners.has(event)) {
      this._onceListeners.set(event, new Set());
    }
    this._onceListeners.get(event).add(callback);
    return () => this._onceListeners.get(event)?.delete(callback);
  }

  off(event, callback) {
    this._listeners.get(event)?.delete(callback);
    this._onceListeners.get(event)?.delete(callback);
  }

  emit(event, data) {
    const listeners = this._listeners.get(event);
    if (listeners) {
      for (const cb of listeners) {
        try { cb(data); } catch (e) { console.error(`[EventBus] Error in ${event} handler:`, e); }
      }
    }

    const onceListeners = this._onceListeners.get(event);
    if (onceListeners) {
      for (const cb of onceListeners) {
        try { cb(data); } catch (e) { console.error(`[EventBus] Error in once ${event} handler:`, e); }
      }
      this._onceListeners.delete(event);
    }
  }

  clear(event) {
    if (event) {
      this._listeners.delete(event);
      this._onceListeners.delete(event);
    } else {
      this._listeners.clear();
      this._onceListeners.clear();
    }
  }
}

// Singleton
window.bus = new EventBus();

// ── Event Constants ──
window.EVENTS = {
  // Navigation
  NAV_CHANGE: 'nav:change',
  VIEW_CHANGE: 'view:change',

  // Sightings
  SIGHTING_SELECTED: 'sighting:selected',
  SIGHTING_CREATED: 'sighting:created',
  SIGHTING_UPDATED: 'sighting:updated',
  SIGHTING_DELETED: 'sighting:deleted',
  SIGHTING_LIST_REFRESH: 'sighting:list:refresh',

  // Media
  MEDIA_SELECTED: 'media:selected',
  MEDIA_IMPORTED: 'media:imported',

  // Analysis
  ANALYSIS_STARTED: 'analysis:started',
  ANALYSIS_PROGRESS: 'analysis:progress',
  ANALYSIS_COMPLETE: 'analysis:complete',
  ANALYSIS_ERROR: 'analysis:error',

  // Globe
  GLOBE_READY: 'globe:ready',
  GLOBE_FLY_TO: 'globe:flyTo',
  GLOBE_ADD_MARKER: 'globe:addMarker',
  GLOBE_REMOVE_MARKER: 'globe:removeMarker',
  GLOBE_CLEAR_MARKERS: 'globe:clearMarkers',
  GLOBE_LAYER_TOGGLE: 'globe:layer:toggle',

  // Feeds
  FEED_AIRCRAFT_UPDATE: 'feed:aircraft:update',
  FEED_EARTHQUAKE_UPDATE: 'feed:earthquake:update',
  FEED_WEATHER_UPDATE: 'feed:weather:update',
  FEED_SATELLITE_UPDATE: 'feed:satellite:update',
  FEED_SPACE_WEATHER_UPDATE: 'feed:spaceWeather:update',

  // AI
  AI_STATUS_CHANGE: 'ai:status:change',
  AI_CHAT_MESSAGE: 'ai:chat:message',
  AI_CHAT_STREAM: 'ai:chat:stream',

  // UI
  MODAL_OPEN: 'modal:open',
  MODAL_CLOSE: 'modal:close',
  ALERT_SHOW: 'alert:show',
  THEME_CHANGE: 'theme:change',
  DETAIL_PANEL_UPDATE: 'detail:update',
  TIMELINE_UPDATE: 'timeline:update',
  SEARCH_QUERY: 'search:query',

  // System
  SYSTEM_READY: 'system:ready',
  SYSTEM_ERROR: 'system:error',
  DB_STATS_UPDATE: 'db:stats:update',
};
