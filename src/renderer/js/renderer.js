// ═══════════════════════════════════════════════════════════
//  AEGIS RENDERER — Main Entry Point
//  Initializes all subsystems and wires data flows
// ═══════════════════════════════════════════════════════════

(async function AEGIS_BOOT() {
  console.log('%c[AEGIS] SYSTEM BOOT', 'color: #00f0ff; font-weight: bold; font-size: 14px');

  // ── Initialize Core Modules ──
  const ui = new UIController();
  await ui.init();
  window.aegisUI = ui;

  const globe = new AegisGlobe('#cesiumContainer');
  window.aegisGlobe = globe;

  const panels = new PanelManager();
  window.aegisPanels = panels;

  const charts = new AegisCharts();
  window.aegisCharts = charts;

  const ai = new AIAssistant();
  window.aegisAI = ai;
  ai.init();

  // ════════════════════════════════════════════════════════
  //  TICKER SYSTEM (must be declared before any addTickerMessage calls)
  // ════════════════════════════════════════════════════════

  const tickerTrack = document.getElementById('tickerTrack');
  const tickerMessages = [];
  let tickerUpdateTimer = null;

  function addTickerMessage(source, text) {
    const time = new Date().toISOString().slice(11, 19) + 'Z';
    tickerMessages.push({ source, text, time });
    if (tickerMessages.length > 20) tickerMessages.shift();
    scheduleTickerRender();
  }

  function scheduleTickerRender() {
    if (tickerUpdateTimer) return;
    tickerUpdateTimer = requestAnimationFrame(() => {
      tickerUpdateTimer = null;
      renderTicker();
    });
  }

  function renderTicker() {
    if (!tickerTrack) return;
    const items = tickerMessages.map(m => {
      return '<span class="ticker-item">' +
        '<span class="ticker-item__label">' + escapeHtml(m.source) + '</span>' +
        '<span class="ticker-item__value">' + escapeHtml(m.text) + '</span>' +
        '<span class="ticker-item__separator">|</span>' +
        '</span>';
    });
    tickerTrack.innerHTML = items.join('') + items.join('');
  }

  addTickerMessage('SYSTEM', 'AEGIS INTELLIGENCE PLATFORM INITIALIZED');

  // ── Load Initial Data ──
  try {
    const stats = await window.aegis.stats();
    console.log(`[AEGIS] Database: ${stats.sightings} sightings, ${stats.media} media, ${stats.analyses} analyses`);
  } catch (e) {
    console.warn('[AEGIS] Stats unavailable:', e);
  }

  // ── Load Sightings onto Globe ──
  try {
    const sightings = await window.aegis.sightings.list({});
    if (sightings && sightings.length > 0) {
      await globe.loadSightings(sightings);
      console.log(`[AEGIS] Loaded ${sightings.length} sightings on globe`);
    } else {
      console.log('[AEGIS] No sightings in database');
    }
  } catch (e) {
    console.warn('[AEGIS] Sighting load error:', e);
  }

  // ── Wire Data Feed Listeners ──
  // Data from main process arrives as already-parsed arrays/objects

  window.aegis.feeds.onAircraft((data) => {
    bus.emit(EVENTS.FEED_AIRCRAFT_UPDATE, data);
    addTickerMessage('AIRCRAFT', `${Array.isArray(data) ? data.length : 0} aircraft tracked`);
  });

  window.aegis.feeds.onEarthquakes((data) => {
    bus.emit(EVENTS.FEED_EARTHQUAKE_UPDATE, data);
    const count = Array.isArray(data) ? data.length : 0;
    addTickerMessage('SEISMIC', `${count} earthquake events (24h)`);

    // Alert on significant earthquakes
    if (Array.isArray(data)) {
      for (const eq of data) {
        if (eq.magnitude >= 5.0) {
          bus.emit(EVENTS.ALERT_SHOW, {
            type: 'warning',
            title: 'SEISMIC ALERT',
            message: `M${eq.magnitude.toFixed(1)} — ${eq.place}`,
          });
        }
      }
    }
  });

  window.aegis.feeds.onSpaceWeather((data) => {
    bus.emit(EVENTS.FEED_SPACE_WEATHER_UPDATE, data);
    if (data && data.kp_index != null) {
      const kp = data.kp_index;
      addTickerMessage('SPACE WX', `Kp Index: ${kp}`);
      if (kp >= 5) {
        bus.emit(EVENTS.ALERT_SHOW, {
          type: 'warning',
          title: 'GEOMAGNETIC ALERT',
          message: `Kp Index ${kp} — ${kp >= 7 ? 'SEVERE' : 'ACTIVE'} geomagnetic storm`,
        });
      }
    }
  });

  window.aegis.feeds.onSatellites((data) => {
    bus.emit(EVENTS.FEED_SATELLITE_UPDATE, data);
    addTickerMessage('SATELLITES', `${Array.isArray(data) ? data.length : 0} satellites tracked`);
  });

  // ── Search Handler ──
  bus.on(EVENTS.SEARCH_QUERY, async ({ query }) => {
    if (!query || query.length < 2) return;
    try {
      const results = await window.aegis.sightings.search(query);
      if (results && results.length > 0) {
        // Load search results on the globe
        globe.loadSightings(results);
        console.log(`[AEGIS] Search: ${results.length} results for "${query}"`);
      }
    } catch (e) {
      console.error('[AEGIS] Search error:', e);
    }
  });

  // ── Sighting Selected — Load Full Detail ──
  bus.on(EVENTS.SIGHTING_SELECTED, async (sighting) => {
    try {
      const full = await window.aegis.sightings.get(sighting.id);
      if (full) {
        bus.emit(EVENTS.DETAIL_PANEL_UPDATE, { type: 'sighting', data: full });
      }
    } catch (e) {
      console.error('[AEGIS] Sighting detail error:', e);
    }
  });

  // ── Sighting Created — Show Form in Detail Panel ──
  bus.on(EVENTS.SIGHTING_CREATED, () => {
    showCreateSightingForm();
  });

  // ── Navigation View Switching ──
  bus.on(EVENTS.VIEW_CHANGE, ({ view }) => {
    console.log(`[AEGIS] View: ${view}`);
    // Globe visibility is handled by UIController._renderWorkspaceView
    // Show/hide globe toolbar and HUD based on view
    const toolbar = document.getElementById('globeToolbar');
    const hud = document.getElementById('globeHud');
    if (toolbar) toolbar.style.display = view === 'globe' ? '' : 'none';
    if (hud) hud.style.display = view === 'globe' ? '' : 'none';
  });

  // ── System Ready Signal ──
  window.aegis.system.onReady((data) => {
    console.log('[AEGIS] System ready signal received:', data);
    bus.emit(EVENTS.SYSTEM_READY, data);
  });

  // Manual trigger in case system was already ready
  bus.emit(EVENTS.SYSTEM_READY);

  // ── Feed Status Check ──
  try {
    const feedStatus = await window.aegis.feeds.status();
    console.log('[AEGIS] Feed status:', feedStatus);
    let activeCount = 0;
    for (const key of Object.keys(feedStatus)) {
      if (feedStatus[key] && feedStatus[key].ok) activeCount++;
    }
    addTickerMessage('SYSTEM', `${activeCount}/4 data feeds active`);
  } catch (e) {
    console.warn('[AEGIS] Feed status check failed:', e);
  }

  // ── AI Status ──
  try {
    const aiCheck = await window.aegis.ai.check();
    bus.emit(EVENTS.AI_STATUS_CHANGE, aiCheck);
    if (aiCheck && aiCheck.connected) {
      console.log(`[AEGIS] Ollama connected`);
      addTickerMessage('AI', 'Ollama AI engine online');
    } else {
      console.warn('[AEGIS] Ollama not connected');
      addTickerMessage('AI', 'Ollama AI engine offline');
    }
  } catch (e) {
    console.warn('[AEGIS] Ollama unavailable');
  }

  console.log('%c[AEGIS] ALL SYSTEMS NOMINAL', 'color: #00ff88; font-weight: bold');

  // ════════════════════════════════════════════════════════
  //  SIGHTING CREATION FORM
  // ════════════════════════════════════════════════════════

  function showCreateSightingForm() {
    const detailBody = document.getElementById('detailBody');
    if (!detailBody) return;

    detailBody.innerHTML =
      '<div style="padding:1rem;">' +
      '<div style="font-size:0.7rem;color:#00e5ff;text-transform:uppercase;letter-spacing:1px;margin-bottom:0.75rem;">New Sighting Report</div>' +
      '<div style="display:flex;flex-direction:column;gap:0.6rem;">' +
      formField('Title', 'newTitle', 'text', 'Brief description of the sighting') +
      formField('Location Name', 'newLocation', 'text', 'City, State, Country') +
      '<div style="display:grid;grid-template-columns:1fr 1fr;gap:0.5rem;">' +
      formField('Latitude', 'newLat', 'number', '39.8283') +
      formField('Longitude', 'newLon', 'number', '-98.5795') +
      '</div>' +
      formField('Date Observed', 'newDate', 'date', '') +
      formField('Shape', 'newShape', 'text', 'Disk, Triangle, Sphere, Light, etc.') +
      formField('Duration (seconds)', 'newDuration', 'number', '60') +
      '<div>' +
      '<label style="font-size:0.7rem;color:#5a6a7a;text-transform:uppercase;letter-spacing:1px;margin-bottom:0.25rem;display:block;">Description</label>' +
      '<textarea id="newDescription" rows="4" style="width:100%;box-sizing:border-box;background:rgba(255,255,255,0.04);border:1px solid rgba(0,229,255,0.15);color:#c8d6e5;padding:0.4rem 0.6rem;border-radius:4px;font-size:0.8rem;font-family:inherit;resize:vertical;outline:none;" placeholder="Detailed description of what was observed"></textarea>' +
      '</div>' +
      formSelect('Classification', 'newClassification', [
        { value: 'unknown', label: 'Unknown' },
        { value: 'uap', label: 'UAP' },
        { value: 'identified', label: 'Identified' },
        { value: 'natural_phenomenon', label: 'Natural Phenomenon' },
        { value: 'drone', label: 'Drone' },
        { value: 'aircraft', label: 'Known Aircraft' },
        { value: 'satellite', label: 'Satellite' },
      ]) +
      '<div style="display:flex;gap:0.5rem;margin-top:0.5rem;">' +
      '<button id="btnSubmitSighting" style="background:#00e5ff;color:#0a0e17;border:none;padding:0.5rem 1.2rem;border-radius:4px;cursor:pointer;font-weight:600;font-size:0.85rem;">SAVE REPORT</button>' +
      '<button id="btnCancelSighting" style="background:transparent;border:1px solid rgba(255,255,255,0.1);color:#8fa3b8;padding:0.5rem 1.2rem;border-radius:4px;cursor:pointer;font-size:0.85rem;">CANCEL</button>' +
      '</div>' +
      '</div>' +
      '</div>';

    // Bind submit
    document.getElementById('btnSubmitSighting')?.addEventListener('click', submitSighting);
    document.getElementById('btnCancelSighting')?.addEventListener('click', () => {
      detailBody.innerHTML =
        '<div class="detail-panel__empty">' +
        '<div class="scan-ring"></div>' +
        '<p class="label">SELECT AN ENTITY<br>ON THE GLOBE</p>' +
        '</div>';
    });
  }

  function formField(label, id, type, placeholder) {
    return '<div>' +
      '<label style="font-size:0.7rem;color:#5a6a7a;text-transform:uppercase;letter-spacing:1px;margin-bottom:0.25rem;display:block;">' + escapeHtml(label) + '</label>' +
      '<input id="' + id + '" type="' + type + '" placeholder="' + escapeHtml(placeholder) + '" ' +
      'style="width:100%;box-sizing:border-box;background:rgba(255,255,255,0.04);border:1px solid rgba(0,229,255,0.15);color:#c8d6e5;padding:0.4rem 0.6rem;border-radius:4px;font-size:0.8rem;outline:none;" />' +
      '</div>';
  }

  function formSelect(label, id, options) {
    const opts = options.map(o =>
      '<option value="' + escapeHtml(o.value) + '">' + escapeHtml(o.label) + '</option>'
    ).join('');
    return '<div>' +
      '<label style="font-size:0.7rem;color:#5a6a7a;text-transform:uppercase;letter-spacing:1px;margin-bottom:0.25rem;display:block;">' + escapeHtml(label) + '</label>' +
      '<select id="' + id + '" style="width:100%;box-sizing:border-box;background:rgba(255,255,255,0.04);border:1px solid rgba(0,229,255,0.15);color:#c8d6e5;padding:0.4rem 0.6rem;border-radius:4px;font-size:0.8rem;outline:none;">' +
      opts + '</select>' +
      '</div>';
  }

  async function submitSighting() {
    const title = document.getElementById('newTitle')?.value?.trim();
    if (!title) {
      ui.showAlert({ type: 'error', title: 'Validation', message: 'Title is required' });
      return;
    }

    const data = {
      title,
      location_name: document.getElementById('newLocation')?.value?.trim() || null,
      latitude: parseFloat(document.getElementById('newLat')?.value) || null,
      longitude: parseFloat(document.getElementById('newLon')?.value) || null,
      date_observed: document.getElementById('newDate')?.value || null,
      shape: document.getElementById('newShape')?.value?.trim() || null,
      duration_seconds: parseFloat(document.getElementById('newDuration')?.value) || null,
      description: document.getElementById('newDescription')?.value?.trim() || null,
      classification: document.getElementById('newClassification')?.value || 'unknown',
    };

    const btn = document.getElementById('btnSubmitSighting');
    if (btn) {
      btn.disabled = true;
      btn.textContent = 'SAVING...';
    }

    try {
      const created = await window.aegis.sightings.create(data);
      ui.showAlert({ type: 'info', title: 'Sighting Created', message: `"${title}" saved to database` });

      // Reload globe sightings
      const allSightings = await window.aegis.sightings.list({});
      globe.loadSightings(allSightings || []);

      // Show the created sighting in detail panel
      if (created) {
        bus.emit(EVENTS.DETAIL_PANEL_UPDATE, { type: 'sighting', data: created });
      }

      addTickerMessage('DATABASE', `New sighting: ${title}`);
    } catch (e) {
      ui.showAlert({ type: 'error', title: 'Save Error', message: e.message });
      if (btn) {
        btn.disabled = false;
        btn.textContent = 'SAVE REPORT';
      }
    }
  }

  // ════════════════════════════════════════════════════════
  //  UTILITY FUNCTIONS
  // ════════════════════════════════════════════════════════

  function escapeHtml(str) {
    if (!str) return '';
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

})();
