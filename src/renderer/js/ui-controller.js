// ═══════════════════════════════════════════════════════════
//  AEGIS UI CONTROLLER — State, Navigation, Modals, Alerts
//  Detail Panel, Status Lights, Search, Layer Toggles
// ═══════════════════════════════════════════════════════════

class UIController {
  constructor() {
    this._activeView = 'globe';
    this._selectedSighting = null;
    this._alertCounter = 0;
    this._clockInterval = null;
    this._searchTimeout = null;
    this._sidebarSearchTimeout = null;
    this._els = {};
    this._views = ['globe', 'sightings', 'analysis', 'video', 'correlation', 'feeds'];
  }

  /* ================================================================ */
  /*  Public init — call after DOM ready                               */
  /* ================================================================ */

  async init() {
    this._cacheElements();
    this._bindWindowControls();
    this._bindNavigation();
    this._bindModals();
    this._bindSearch();
    this._bindLayerToggles();
    this._bindKeyboard();
    this._bindBusEvents();
    this._startClock();
    this._switchView('globe');

    if (window.bus) {
      window.bus.on(window.EVENTS.SYSTEM_READY, () => this._onSystemReady());
    }
    // Fire immediately in case SYSTEM_READY already happened
    this._onSystemReady();
    console.log('[UI] Controller initialized');
  }

  /* ================================================================ */
  /*  DOM cache                                                        */
  /* ================================================================ */

  _cacheElements() {
    const ids = [
      'btnMinimize', 'btnMaximize', 'btnClose',
      'globalSearch',
      'aboutModal', 'aboutClose', 'settingsModal', 'settingsClose',
      'btnAbout', 'btnSettings',
      'aboutPlatform', 'aboutElectron', 'aboutChrome', 'aboutNode',
      'settingVisionModel', 'settingTextModel', 'settingEmbeddingModel',
      'settingReportModel', 'settingGpu', 'settingMaxConcurrent',
      'settingRefreshMin', 'btnSaveSettings',
      'statusEngine', 'statusOllama', 'statusPython',
      'statusFeedsCount', 'statusClock',
      'hudClock', 'hudCoords', 'hudAircraftCount',
      'sidebar', 'sidebarContent', 'sidebarSection', 'feedList',
      'workspace', 'globeContainer', 'cesiumContainer',
      'detailPanel', 'detailBody',
      'timelineBar', 'timelineCanvas', 'timelineRender',
      'dataTicker', 'tickerTrack',
      'alertContainer'
    ];
    for (const id of ids) {
      this._els[id] = document.getElementById(id);
    }
  }

  /* ================================================================ */
  /*  1. Window Controls                                               */
  /* ================================================================ */

  _bindWindowControls() {
    const { btnMinimize, btnMaximize, btnClose } = this._els;
    if (btnMinimize) btnMinimize.addEventListener('click', () => window.aegis.minimize());
    if (btnMaximize) btnMaximize.addEventListener('click', () => window.aegis.maximize());
    if (btnClose) btnClose.addEventListener('click', () => window.aegis.close());
  }

  /* ================================================================ */
  /*  2. Sidebar Navigation                                            */
  /* ================================================================ */

  _bindNavigation() {
    const navItems = document.querySelectorAll('.sidebar__nav-item[data-panel]');
    navItems.forEach(item => {
      item.addEventListener('click', () => {
        const panel = item.getAttribute('data-panel');
        if (panel && this._views.includes(panel)) {
          this._switchView(panel);
        }
      });
    });
  }

  _switchView(view) {
    this._activeView = view;

    // Active class on nav
    document.querySelectorAll('.sidebar__nav-item[data-panel]').forEach(item => {
      item.classList.toggle(
        'sidebar__nav-item--active',
        item.getAttribute('data-panel') === view
      );
    });

    this._renderWorkspaceView(view);
    this._renderSidebarContent(view);

    if (window.bus) {
      window.bus.emit(window.EVENTS.NAV_CHANGE, { view });
      window.bus.emit(window.EVENTS.VIEW_CHANGE, { view });
    }
  }

  /* ================================================================ */
  /*  3. Workspace View Switching                                      */
  /* ================================================================ */

  _renderWorkspaceView(view) {
    const { globeContainer, workspace } = this._els;

    // Remove any previous injected view panel
    const prev = workspace ? workspace.querySelector('.view-panel') : null;
    if (prev) prev.remove();

    // Globe is the default — show it only for globe view
    if (view === 'globe') {
      if (globeContainer) globeContainer.style.display = '';
      return;
    }

    if (globeContainer) globeContainer.style.display = 'none';

    const panel = document.createElement('div');
    panel.className = 'view-panel';
    panel.style.cssText =
      'position:absolute;inset:0;overflow-y:auto;padding:1.5rem;color:#c8d6e5;';

    switch (view) {
      case 'sightings':  panel.innerHTML = this._viewSightings(); break;
      case 'analysis':   panel.innerHTML = this._viewAnalysis();  break;
      case 'video':      panel.innerHTML = this._viewVideo();     break;
      case 'feeds':      panel.innerHTML = this._viewFeeds();     break;
      case 'correlation': panel.innerHTML = this._viewCorrelation(); break;
    }

    if (workspace) {
      workspace.appendChild(panel);
      this._hydrateView(view, panel);
    }
  }

  /* -- view builders -- */

  _viewSightings() {
    return [
      '<div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:1rem;">',
      '  <h2 style="margin:0;font-size:1.1rem;color:#00e5ff;text-transform:uppercase;letter-spacing:1px;">Sighting Reports</h2>',
      '  <button id="btnCreateSighting" style="background:#00e5ff;color:#0a0e17;border:none;padding:0.4rem 1rem;border-radius:4px;cursor:pointer;font-weight:600;font-size:0.85rem;">+ NEW REPORT</button>',
      '</div>',
      '<div id="sightingsListView" style="display:flex;flex-direction:column;gap:0.5rem;">',
      '  <div style="color:#5a6a7a;text-align:center;padding:2rem;">Loading sightings\u2026</div>',
      '</div>'
    ].join('\n');
  }

  _viewAnalysis() {
    return [
      '<div style="margin-bottom:1rem;">',
      '  <h2 style="margin:0;font-size:1.1rem;color:#00e5ff;text-transform:uppercase;letter-spacing:1px;">Analysis Engine</h2>',
      '</div>',
      '<div id="analyzerStatus" style="background:rgba(0,229,255,0.05);border:1px solid rgba(0,229,255,0.15);border-radius:6px;padding:1rem;margin-bottom:1rem;">',
      '  <div style="display:flex;align-items:center;gap:0.5rem;margin-bottom:0.5rem;">',
      '    <span id="analyzerDot" style="width:8px;height:8px;border-radius:50%;background:#5a6a7a;display:inline-block;"></span>',
      '    <span style="font-size:0.9rem;color:#8fa3b8;">Analyzer: <span id="analyzerStateLabel">Checking\u2026</span></span>',
      '  </div>',
      '  <div style="font-size:0.8rem;color:#5a6a7a;" id="analyzerModelInfo">Querying models\u2026</div>',
      '</div>',
      '<div id="analysisResults" style="display:flex;flex-direction:column;gap:0.5rem;">',
      '  <div style="color:#5a6a7a;text-align:center;padding:2rem;">No analyses run yet.</div>',
      '</div>'
    ].join('\n');
  }

  _viewVideo() {
    return [
      '<div style="margin-bottom:1rem;">',
      '  <h2 style="margin:0;font-size:1.1rem;color:#00e5ff;text-transform:uppercase;letter-spacing:1px;">Video Forensics Lab</h2>',
      '</div>',
      '<div style="display:flex;flex-direction:column;align-items:center;justify-content:center;padding:4rem 2rem;text-align:center;">',
      '  <div style="font-size:2.5rem;margin-bottom:1rem;opacity:0.3;">&#127909;</div>',
      '  <div style="color:#5a6a7a;font-size:0.95rem;max-width:400px;">',
      '    Import video files for frame-by-frame analysis, object tracking, and anomaly detection. Drag files here or use the media import function.',
      '  </div>',
      '  <button id="btnImportVideo" style="margin-top:1.5rem;background:transparent;border:1px solid rgba(0,229,255,0.3);color:#00e5ff;padding:0.5rem 1.5rem;border-radius:4px;cursor:pointer;font-size:0.85rem;">IMPORT MEDIA</button>',
      '</div>'
    ].join('\n');
  }

  _viewFeeds() {
    const card = (key, label) => [
      '<div class="feed-card" style="background:rgba(0,229,255,0.04);border:1px solid rgba(0,229,255,0.12);border-radius:6px;padding:1rem;">',
      '  <div style="display:flex;align-items:center;gap:0.5rem;margin-bottom:0.5rem;">',
      '    <span class="feed-dot" data-feed="' + this._escapeHtml(key) + '" style="width:8px;height:8px;border-radius:50%;background:#5a6a7a;display:inline-block;"></span>',
      '    <strong style="color:#c8d6e5;font-size:0.9rem;">' + this._escapeHtml(label) + '</strong>',
      '  </div>',
      '  <div style="font-size:0.8rem;color:#5a6a7a;" data-feed-info="' + this._escapeHtml(key) + '">Checking\u2026</div>',
      '</div>'
    ].join('\n');

    return [
      '<div style="margin-bottom:1rem;">',
      '  <h2 style="margin:0;font-size:1.1rem;color:#00e5ff;text-transform:uppercase;letter-spacing:1px;">Feed Status Dashboard</h2>',
      '</div>',
      '<div id="feedDashboard" style="display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:1rem;">',
      card('aircraft', 'ADS-B Aircraft'),
      card('satellites', 'Satellite TLEs'),
      card('weather', 'Space Weather'),
      card('earthquakes', 'USGS Earthquakes'),
      '</div>',
      '<div style="margin-top:1.5rem;text-align:center;">',
      '  <button id="btnRefreshFeeds" style="background:transparent;border:1px solid rgba(0,229,255,0.3);color:#00e5ff;padding:0.5rem 1.5rem;border-radius:4px;cursor:pointer;font-size:0.85rem;">REFRESH ALL FEEDS</button>',
      '</div>'
    ].join('\n');
  }

  _viewCorrelation() {
    return [
      '<div style="margin-bottom:1rem;">',
      '  <h2 style="margin:0;font-size:1.1rem;color:#00e5ff;text-transform:uppercase;letter-spacing:1px;">Link Analysis</h2>',
      '</div>',
      '<div style="display:flex;flex-direction:column;align-items:center;justify-content:center;padding:4rem 2rem;text-align:center;">',
      '  <div style="font-size:2.5rem;margin-bottom:1rem;opacity:0.3;">&#128279;</div>',
      '  <div style="color:#5a6a7a;font-size:0.95rem;max-width:400px;">',
      '    Correlation engine links sightings with aircraft transponder data, satellite passes, seismic events, and space weather to identify patterns and eliminate known objects.',
      '  </div>',
      '</div>'
    ].join('\n');
  }

  /* -- hydrate view-specific events -- */

  async _hydrateView(view, panel) {
    if (view === 'sightings') {
      const btn = panel.querySelector('#btnCreateSighting');
      if (btn) btn.addEventListener('click', () => this._createSighting());
      await this._loadSightingsList(panel);
    }
    if (view === 'analysis') {
      await this._loadAnalyzerStatus(panel);
    }
    if (view === 'feeds') {
      const btn = panel.querySelector('#btnRefreshFeeds');
      if (btn) btn.addEventListener('click', () => this._refreshAllFeeds());
      await this._loadFeedDashboard(panel);
    }
  }

  /* ================================================================ */
  /*  4. Sidebar Content Switching                                     */
  /* ================================================================ */

  _renderSidebarContent(view) {
    const el = this._els.sidebarContent;
    if (!el) return;

    switch (view) {
      case 'globe':       el.innerHTML = this._sidebarGlobe();       this._hydrateSidebarGlobe();       break;
      case 'sightings':   el.innerHTML = this._sidebarSightings();   this._hydrateSidebarSightings();   break;
      case 'analysis':    el.innerHTML = this._sidebarAnalysis();    break;
      case 'feeds':       el.innerHTML = this._sidebarFeeds();       this._hydrateSidebarFeeds();       break;
      case 'video':       el.innerHTML = this._sidebarVideo();       break;
      case 'correlation': el.innerHTML = this._sidebarCorrelation(); break;
    }
  }

  _sidebarGlobe() {
    return '<div class="sidebar-panel" style="padding:0.75rem;">' +
      '<h3 style="font-size:0.75rem;color:#00e5ff;text-transform:uppercase;letter-spacing:1.5px;margin:0 0 0.75rem 0;">Live Feeds</h3>' +
      '<div id="sidebarFeedIndicators" style="display:flex;flex-direction:column;gap:0.4rem;"></div>' +
      '</div>';
  }

  async _hydrateSidebarGlobe() {
    const list = document.getElementById('sidebarFeedIndicators');
    if (!list) return;

    const feeds = [
      { key: 'aircraft',    label: 'ADS-B Aircraft' },
      { key: 'satellites',  label: 'Satellite TLEs' },
      { key: 'weather',     label: 'Space Weather' },
      { key: 'earthquakes', label: 'USGS Earthquakes' }
    ];

    let status = {};
    try { status = await window.aegis.feeds.status(); } catch (_) { /* offline */ }

    list.innerHTML = feeds.map(f => {
      const active = status[f.key] && status[f.key].ok;
      const color = active ? '#00e676' : '#5a6a7a';
      return '<div style="display:flex;align-items:center;gap:0.5rem;padding:0.3rem 0;">' +
        '<span style="width:6px;height:6px;border-radius:50%;background:' + color + ';display:inline-block;"></span>' +
        '<span style="font-size:0.8rem;color:#8fa3b8;">' + this._escapeHtml(f.label) + '</span>' +
        '</div>';
    }).join('');
  }

  _sidebarSightings() {
    return '<div class="sidebar-panel" style="padding:0.75rem;">' +
      '<h3 style="font-size:0.75rem;color:#00e5ff;text-transform:uppercase;letter-spacing:1.5px;margin:0 0 0.75rem 0;">Sightings</h3>' +
      '<input type="text" id="sidebarSightingSearch" placeholder="Search sightings\u2026" ' +
      'style="width:100%;box-sizing:border-box;background:rgba(255,255,255,0.04);border:1px solid rgba(0,229,255,0.15);color:#c8d6e5;padding:0.4rem 0.6rem;border-radius:4px;font-size:0.8rem;margin-bottom:0.75rem;outline:none;" />' +
      '<div id="sidebarSightingList" style="display:flex;flex-direction:column;gap:0.35rem;max-height:60vh;overflow-y:auto;">' +
      '<div style="color:#5a6a7a;font-size:0.8rem;text-align:center;padding:1rem 0;">Loading\u2026</div>' +
      '</div></div>';
  }

  async _hydrateSidebarSightings() {
    const input = document.getElementById('sidebarSightingSearch');
    if (input) {
      input.addEventListener('input', () => {
        clearTimeout(this._sidebarSearchTimeout);
        this._sidebarSearchTimeout = setTimeout(() => {
          this._populateSidebarSightings(input.value.trim());
        }, 300);
      });
    }
    await this._populateSidebarSightings('');
  }

  async _populateSidebarSightings(query) {
    const list = document.getElementById('sidebarSightingList');
    if (!list) return;

    try {
      let rows;
      if (query) {
        rows = await window.aegis.sightings.search(query);
      } else {
        rows = await window.aegis.sightings.list();
      }

      if (!rows || rows.length === 0) {
        list.innerHTML = '<div style="color:#5a6a7a;font-size:0.8rem;text-align:center;padding:1rem 0;">No sightings found.</div>';
        return;
      }

      rows.sort((a, b) =>
        new Date(b.date_observed || b.created_at || 0) - new Date(a.date_observed || a.created_at || 0)
      );

      list.innerHTML = rows.map(s => {
        const title = this._escapeHtml(s.title || 'Untitled');
        const loc   = this._escapeHtml(s.location_name || s.location || 'Unknown');
        const dStr  = s.date_observed || s.created_at ? new Date(s.date_observed || s.created_at).toLocaleDateString() : '';
        return '<div class="sb-sighting" data-id="' + this._escapeHtml(String(s.id)) + '" ' +
          'style="padding:0.4rem 0.5rem;border-radius:4px;cursor:pointer;background:rgba(255,255,255,0.02);border:1px solid rgba(0,229,255,0.06);transition:background 0.15s;">' +
          '<div style="font-size:0.8rem;color:#c8d6e5;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">' + title + '</div>' +
          '<div style="font-size:0.7rem;color:#5a6a7a;display:flex;justify-content:space-between;">' +
          '<span>' + loc + '</span><span>' + this._escapeHtml(dStr) + '</span>' +
          '</div></div>';
      }).join('');

      list.querySelectorAll('.sb-sighting').forEach(el => {
        el.addEventListener('mouseenter', () => { el.style.background = 'rgba(0,229,255,0.08)'; });
        el.addEventListener('mouseleave', () => { el.style.background = 'rgba(255,255,255,0.02)'; });
        el.addEventListener('click', () => {
          const id = el.getAttribute('data-id');
          if (id) this._selectSighting(id);
        });
      });
    } catch (err) {
      list.innerHTML = '<div style="color:#ff5252;font-size:0.8rem;padding:0.5rem;">' + this._escapeHtml(err.message) + '</div>';
    }
  }

  _sidebarAnalysis() {
    return '<div class="sidebar-panel" style="padding:0.75rem;">' +
      '<h3 style="font-size:0.75rem;color:#00e5ff;text-transform:uppercase;letter-spacing:1.5px;margin:0 0 0.75rem 0;">Recent Analyses</h3>' +
      '<div id="sidebarAnalysisList" style="display:flex;flex-direction:column;gap:0.35rem;max-height:60vh;overflow-y:auto;">' +
      '<div style="color:#5a6a7a;font-size:0.8rem;text-align:center;padding:1rem 0;">No recent analyses.</div>' +
      '</div></div>';
  }

  _sidebarFeeds() {
    return '<div class="sidebar-panel" style="padding:0.75rem;">' +
      '<h3 style="font-size:0.75rem;color:#00e5ff;text-transform:uppercase;letter-spacing:1.5px;margin:0 0 0.75rem 0;">Feed Sources</h3>' +
      '<div id="sidebarFeedSourceList" style="display:flex;flex-direction:column;gap:0.4rem;"></div>' +
      '</div>';
  }

  async _hydrateSidebarFeeds() {
    const list = document.getElementById('sidebarFeedSourceList');
    if (!list) return;

    const sources = [
      { key: 'aircraft',    label: 'OpenSky ADS-B' },
      { key: 'satellites',  label: 'CelesTrak TLE' },
      { key: 'weather',     label: 'NOAA SWPC' },
      { key: 'earthquakes', label: 'USGS Earthquake' }
    ];

    let status = {};
    try { status = await window.aegis.feeds.status(); } catch (_) { /* offline */ }

    list.innerHTML = sources.map(s => {
      const active = status[s.key] && status[s.key].ok;
      const color = active ? '#00e676' : '#ff5252';
      const tag   = active ? 'ONLINE' : 'OFFLINE';
      return '<div style="display:flex;align-items:center;justify-content:space-between;padding:0.35rem 0;border-bottom:1px solid rgba(255,255,255,0.04);">' +
        '<div style="display:flex;align-items:center;gap:0.5rem;">' +
        '<span style="width:6px;height:6px;border-radius:50%;background:' + color + ';display:inline-block;"></span>' +
        '<span style="font-size:0.8rem;color:#c8d6e5;">' + this._escapeHtml(s.label) + '</span>' +
        '</div>' +
        '<span style="font-size:0.65rem;color:' + color + ';letter-spacing:0.5px;">' + tag + '</span>' +
        '</div>';
    }).join('');
  }

  _sidebarVideo() {
    return '<div class="sidebar-panel" style="padding:0.75rem;">' +
      '<h3 style="font-size:0.75rem;color:#00e5ff;text-transform:uppercase;letter-spacing:1.5px;margin:0 0 0.75rem 0;">Media Library</h3>' +
      '<div style="color:#5a6a7a;font-size:0.8rem;text-align:center;padding:1rem 0;">No media imported yet.</div>' +
      '</div>';
  }

  _sidebarCorrelation() {
    return '<div class="sidebar-panel" style="padding:0.75rem;">' +
      '<h3 style="font-size:0.75rem;color:#00e5ff;text-transform:uppercase;letter-spacing:1.5px;margin:0 0 0.75rem 0;">Correlation Links</h3>' +
      '<div style="color:#5a6a7a;font-size:0.8rem;text-align:center;padding:1rem 0;">Run correlation from a sighting to see links here.</div>' +
      '</div>';
  }

  /* ================================================================ */
  /*  Sightings List + Selection                                       */
  /* ================================================================ */

  async _loadSightingsList(panel) {
    const container = panel
      ? panel.querySelector('#sightingsListView')
      : document.getElementById('sightingsListView');
    if (!container) return;

    try {
      const rows = await window.aegis.sightings.list();
      if (!rows || rows.length === 0) {
        container.innerHTML = '<div style="color:#5a6a7a;text-align:center;padding:2rem;">No sightings recorded. Click + NEW REPORT to add one.</div>';
        return;
      }

      rows.sort((a, b) =>
        new Date(b.date_observed || b.created_at || 0) - new Date(a.date_observed || a.created_at || 0)
      );

      container.innerHTML = rows.map(s => {
        const title  = this._escapeHtml(s.title || 'Untitled Sighting');
        const loc    = this._escapeHtml(s.location_name || 'Unknown location');
        const cls    = this._escapeHtml(s.classification || 'unclassified');
        const dRaw   = s.date_observed || s.created_at || '';
        const dStr   = dRaw ? new Date(dRaw).toLocaleDateString() + ' ' + new Date(dRaw).toLocaleTimeString() : '';
        const clsClr = cls === 'uap' ? '#ff9100' : cls === 'identified' ? '#00e676' : '#5a6a7a';
        return '<div class="sighting-row" data-id="' + this._escapeHtml(String(s.id)) + '" ' +
          'style="display:flex;align-items:center;justify-content:space-between;padding:0.75rem 1rem;background:rgba(0,229,255,0.03);border:1px solid rgba(0,229,255,0.08);border-radius:6px;cursor:pointer;transition:background 0.15s;">' +
          '<div style="flex:1;min-width:0;">' +
          '<div style="font-size:0.9rem;color:#c8d6e5;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">' + title + '</div>' +
          '<div style="font-size:0.75rem;color:#5a6a7a;margin-top:0.15rem;">' + loc + ' &mdash; ' + this._escapeHtml(dStr) + '</div>' +
          '</div>' +
          '<span style="font-size:0.65rem;color:' + clsClr + ';text-transform:uppercase;letter-spacing:0.5px;margin-left:1rem;white-space:nowrap;">' + cls + '</span>' +
          '</div>';
      }).join('');

      container.querySelectorAll('.sighting-row').forEach(el => {
        el.addEventListener('mouseenter', () => { el.style.background = 'rgba(0,229,255,0.08)'; });
        el.addEventListener('mouseleave', () => { el.style.background = 'rgba(0,229,255,0.03)'; });
        el.addEventListener('click', () => {
          const id = el.getAttribute('data-id');
          if (id) this._selectSighting(id);
        });
      });
    } catch (err) {
      container.innerHTML = '<div style="color:#ff5252;padding:1rem;">' + this._escapeHtml(err.message) + '</div>';
    }
  }

  async _selectSighting(id) {
    try {
      const sighting = await window.aegis.sightings.get(id);
      if (!sighting) return;
      this._selectedSighting = sighting;
      if (window.bus) {
        window.bus.emit(window.EVENTS.SIGHTING_SELECTED, sighting);
        window.bus.emit(window.EVENTS.DETAIL_PANEL_UPDATE, { type: 'sighting', data: sighting });
      }
    } catch (err) {
      this.showAlert({ type: 'error', title: 'Error', message: 'Failed to load sighting: ' + err.message });
    }
  }

  _createSighting() {
    if (window.bus) {
      window.bus.emit(window.EVENTS.SIGHTING_CREATED, {});
    }
    this.showAlert({ type: 'info', title: 'New Report', message: 'Sighting creation form will open in the detail panel.' });
  }

  /* ================================================================ */
  /*  Analyzer Status                                                  */
  /* ================================================================ */

  async _loadAnalyzerStatus(panel) {
    const dot   = panel.querySelector('#analyzerDot');
    const label = panel.querySelector('#analyzerStateLabel');
    const info  = panel.querySelector('#analyzerModelInfo');

    try {
      const ok = await window.aegis.ai.check();
      if (dot)   dot.style.background = ok ? '#00e676' : '#ff5252';
      if (label) { label.textContent = ok ? 'Online' : 'Offline'; label.style.color = ok ? '#00e676' : '#ff5252'; }

      if (ok && info) {
        try {
          const models = await window.aegis.ai.listModels();
          info.textContent = models && models.length
            ? models.length + ' models available'
            : 'No models loaded';
        } catch (_) {
          info.textContent = 'Could not query models';
        }
      } else if (info) {
        info.textContent = 'Ollama not connected';
      }
    } catch (_) {
      if (dot)   dot.style.background = '#ff5252';
      if (label) { label.textContent = 'Error'; label.style.color = '#ff5252'; }
      if (info)  info.textContent = 'Connection failed';
    }
  }

  /* ================================================================ */
  /*  Feed Dashboard                                                   */
  /* ================================================================ */

  async _loadFeedDashboard(panel) {
    try {
      const status = await window.aegis.feeds.status();
      for (const key of ['aircraft', 'satellites', 'weather', 'earthquakes']) {
        const dot  = panel.querySelector('.feed-dot[data-feed="' + key + '"]');
        const info = panel.querySelector('[data-feed-info="' + key + '"]');
        const fd   = status[key] || {};
        if (dot)  dot.style.background = fd.ok ? '#00e676' : '#ff5252';
        if (info) {
          if (fd.ok) {
            const count = fd.count || fd.items || 0;
            const last  = fd.lastUpdate ? new Date(fd.lastUpdate).toLocaleTimeString() : 'N/A';
            info.textContent = count + ' items | Last: ' + last;
          } else {
            info.textContent = 'Feed offline or no data';
          }
        }
      }
    } catch (_) { /* dots stay grey */ }
  }

  async _refreshAllFeeds() {
    this.showAlert({ type: 'info', title: 'Feeds', message: 'Refreshing all feeds\u2026' });
    try {
      await window.aegis.feeds.refresh();
      this.showAlert({ type: 'success', title: 'Feeds', message: 'All feeds refreshed.' });
      if (this._activeView === 'feeds') {
        const panel = this._els.workspace ? this._els.workspace.querySelector('.view-panel') : null;
        if (panel) await this._loadFeedDashboard(panel);
      }
    } catch (err) {
      this.showAlert({ type: 'error', title: 'Feed Error', message: err.message });
    }
  }

  /* ================================================================ */
  /*  5. Detail Panel Rendering                                        */
  /* ================================================================ */

  _bindBusEvents() {
    if (!window.bus) return;

    window.bus.on(window.EVENTS.DETAIL_PANEL_UPDATE, (p) => this._renderDetailPanel(p));
    window.bus.on(window.EVENTS.ALERT_SHOW, (o) => this.showAlert(o));
    window.bus.on(window.EVENTS.DB_STATS_UPDATE, (s) => this._updateDbStats(s));
    window.bus.on(window.EVENTS.AI_STATUS_CHANGE, (s) => this._updateAiStatus(s));

    window.bus.on(window.EVENTS.FEED_AIRCRAFT_UPDATE, (data) => {
      const el = this._els.hudAircraftCount;
      if (el) el.textContent = Array.isArray(data) ? data.length : (data && data.count) || 0;
    });
  }

  _renderDetailPanel(payload) {
    const { detailPanel, detailBody } = this._els;
    if (!detailPanel || !detailBody) return;

    const { type, data } = payload || {};
    if (!type || !data) {
      detailBody.innerHTML = '<div style="color:#5a6a7a;text-align:center;padding:2rem;">Select an item to view details.</div>';
      detailPanel.classList.add('detail-panel--open');
      return;
    }

    switch (type) {
      case 'aircraft':   detailBody.innerHTML = this._detailAircraft(data);   break;
      case 'earthquake': detailBody.innerHTML = this._detailEarthquake(data); break;
      case 'sighting':   detailBody.innerHTML = this._detailSighting(data);   break;
      case 'satellite':  detailBody.innerHTML = this._detailSatellite(data);  break;
      default:
        detailBody.innerHTML = '<div style="color:#5a6a7a;padding:1rem;">Unknown entity type: ' + this._escapeHtml(type) + '</div>';
    }

    detailPanel.classList.add('detail-panel--open');
    this._hydrateDetailButtons(type, data);
  }

  /* -- detail renderers -- */

  _detailAircraft(d) {
    const alt = d.altitude != null ? Math.round(d.altitude) + ' m'
      : d.baro_altitude != null ? Math.round(d.baro_altitude) + ' m' : 'N/A';
    const vel = d.velocity != null ? Math.round(d.velocity) + ' m/s' : 'N/A';
    const hdg = (d.heading != null || d.true_track != null)
      ? Math.round(d.heading != null ? d.heading : d.true_track) + '\u00B0' : 'N/A';

    return '<div style="padding:1rem;">' +
      '<div style="font-size:0.7rem;color:#00e5ff;text-transform:uppercase;letter-spacing:1px;margin-bottom:0.5rem;">Aircraft</div>' +
      '<h3 style="margin:0 0 1rem 0;color:#c8d6e5;font-size:1.1rem;">' + this._escapeHtml(d.callsign || 'Unknown') + '</h3>' +
      '<table style="width:100%;font-size:0.8rem;border-collapse:collapse;">' +
      this._row('ICAO24', d.icao24) +
      this._row('Callsign', d.callsign) +
      this._row('Origin Country', d.origin_country || d.originCountry) +
      this._row('Altitude', alt) +
      this._row('Velocity', vel) +
      this._row('Heading', hdg) +
      '</table></div>';
  }

  _detailEarthquake(d) {
    const mag   = d.magnitude != null ? d.magnitude : (d.properties && d.properties.mag);
    const place = d.location || (d.properties && d.properties.place) || 'Unknown';
    const depth = d.depth != null ? d.depth : (d.geometry && d.geometry.coordinates && d.geometry.coordinates[2]);
    const time  = d.time || (d.properties && d.properties.time);
    const url   = d.url || (d.properties && d.properties.url) || '';
    const tStr  = time ? new Date(time).toUTCString() : 'N/A';

    return '<div style="padding:1rem;">' +
      '<div style="font-size:0.7rem;color:#ff9100;text-transform:uppercase;letter-spacing:1px;margin-bottom:0.5rem;">Earthquake</div>' +
      '<h3 style="margin:0 0 1rem 0;color:#c8d6e5;font-size:1.1rem;">M' + this._escapeHtml(String(mag != null ? mag : '?')) + '</h3>' +
      '<table style="width:100%;font-size:0.8rem;border-collapse:collapse;">' +
      this._row('Magnitude', mag) +
      this._row('Location', place) +
      this._row('Depth', depth != null ? depth + ' km' : 'N/A') +
      this._row('Time (UTC)', tStr) +
      '</table>' +
      (url
        ? '<a href="' + this._escapeHtml(url) + '" target="_blank" rel="noopener" style="display:inline-block;margin-top:1rem;font-size:0.8rem;color:#00e5ff;text-decoration:none;border:1px solid rgba(0,229,255,0.3);padding:0.3rem 0.8rem;border-radius:4px;">View on USGS</a>'
        : '') +
      '</div>';
  }

  _detailSighting(d) {
    const lat    = d.latitude  != null ? Number(d.latitude).toFixed(4)  : null;
    const lon    = d.longitude != null ? Number(d.longitude).toFixed(4) : null;
    const coords = (lat && lon) ? lat + ', ' + lon : 'N/A';
    const hasPos = d.latitude != null && d.longitude != null;

    return '<div style="padding:1rem;">' +
      '<div style="font-size:0.7rem;color:#e040fb;text-transform:uppercase;letter-spacing:1px;margin-bottom:0.5rem;">Sighting Report</div>' +
      '<h3 style="margin:0 0 1rem 0;color:#c8d6e5;font-size:1.1rem;">' + this._escapeHtml(d.title || 'Untitled') + '</h3>' +
      '<table style="width:100%;font-size:0.8rem;border-collapse:collapse;">' +
      this._row('Location', d.location_name || d.location) +
      this._row('Coordinates', coords) +
      this._row('Classification', d.classification || 'Unclassified') +
      this._row('Shape', d.shape) +
      this._row('Duration', d.duration_seconds ? d.duration_seconds + 's' : d.duration) +
      this._row('Date', d.date_observed ? new Date(d.date_observed).toUTCString() : 'N/A') +
      '</table>' +
      (d.description
        ? '<div style="margin-top:1rem;padding:0.75rem;background:rgba(255,255,255,0.02);border-radius:4px;font-size:0.8rem;color:#8fa3b8;line-height:1.5;max-height:200px;overflow-y:auto;">' + this._escapeHtml(d.description) + '</div>'
        : '') +
      '<div style="display:flex;gap:0.5rem;margin-top:1rem;">' +
      (hasPos
        ? '<button class="detail-btn-flyto" data-lat="' + this._escapeHtml(String(d.latitude)) + '" data-lon="' + this._escapeHtml(String(d.longitude)) + '" style="background:#00e5ff;color:#0a0e17;border:none;padding:0.4rem 1rem;border-radius:4px;cursor:pointer;font-weight:600;font-size:0.8rem;">FLY TO</button>'
        : '') +
      '<button class="detail-btn-analyze" data-id="' + this._escapeHtml(String(d.id)) + '" style="background:transparent;border:1px solid rgba(0,229,255,0.3);color:#00e5ff;padding:0.4rem 1rem;border-radius:4px;cursor:pointer;font-size:0.8rem;">ANALYZE</button>' +
      '</div></div>';
  }

  _detailSatellite(d) {
    return '<div style="padding:1rem;">' +
      '<div style="font-size:0.7rem;color:#69f0ae;text-transform:uppercase;letter-spacing:1px;margin-bottom:0.5rem;">Satellite</div>' +
      '<h3 style="margin:0 0 1rem 0;color:#c8d6e5;font-size:1.1rem;">' + this._escapeHtml(d.name || d.satname || 'Unknown') + '</h3>' +
      '<table style="width:100%;font-size:0.8rem;border-collapse:collapse;">' +
      this._row('Name', d.name || d.satname) +
      this._row('NORAD ID', d.norad_id || d.satid || d.noradId) +
      this._row('Altitude', d.altitude != null ? Math.round(d.altitude) + ' km' : 'N/A') +
      this._row('Velocity', d.velocity_km_s != null ? Number(d.velocity_km_s).toFixed(1) + ' km/s' : (d.velocity != null ? Number(d.velocity).toFixed(1) + ' km/s' : 'N/A')) +
      '</table></div>';
  }

  _row(label, value) {
    const v = (value != null && value !== '') ? String(value) : 'N/A';
    return '<tr style="border-bottom:1px solid rgba(255,255,255,0.04);">' +
      '<td style="padding:0.35rem 0;color:#5a6a7a;white-space:nowrap;vertical-align:top;width:40%;">' + this._escapeHtml(label) + '</td>' +
      '<td style="padding:0.35rem 0;color:#c8d6e5;word-break:break-word;">' + this._escapeHtml(v) + '</td></tr>';
  }

  _hydrateDetailButtons(type, data) {
    const body = this._els.detailBody;
    if (!body) return;

    const flyBtn = body.querySelector('.detail-btn-flyto');
    if (flyBtn) {
      flyBtn.addEventListener('click', () => {
        const lat = parseFloat(flyBtn.getAttribute('data-lat'));
        const lon = parseFloat(flyBtn.getAttribute('data-lon'));
        if (!isNaN(lat) && !isNaN(lon) && window.bus) {
          window.bus.emit(window.EVENTS.GLOBE_FLY_TO, { lat, lon, alt: 50000 });
        }
      });
    }

    const analyzeBtn = body.querySelector('.detail-btn-analyze');
    if (analyzeBtn) {
      analyzeBtn.addEventListener('click', async () => {
        const id = analyzeBtn.getAttribute('data-id');
        if (!id) return;
        analyzeBtn.disabled = true;
        analyzeBtn.textContent = 'ANALYZING\u2026';
        try {
          await window.aegis.analysis.start({ sightingId: Number(id), type: 'full' });
          this.showAlert({ type: 'success', title: 'Analysis', message: 'Analysis started for sighting #' + id });
        } catch (err) {
          this.showAlert({ type: 'error', title: 'Analysis Error', message: err.message });
        } finally {
          analyzeBtn.disabled = false;
          analyzeBtn.textContent = 'ANALYZE';
        }
      });
    }
  }

  /* ================================================================ */
  /*  6. Modals — About + Settings                                     */
  /* ================================================================ */

  _bindModals() {
    const { btnAbout, aboutModal, aboutClose,
            btnSettings, settingsModal, settingsClose,
            btnSaveSettings } = this._els;

    if (btnAbout)      btnAbout.addEventListener('click', () => this._openAbout());
    if (aboutClose)    aboutClose.addEventListener('click', () => this._closeModal(aboutModal));
    if (aboutModal)    aboutModal.addEventListener('click', (e) => { if (e.target === aboutModal) this._closeModal(aboutModal); });

    if (btnSettings)   btnSettings.addEventListener('click', () => this._openSettings());
    if (settingsClose) settingsClose.addEventListener('click', () => this._closeModal(settingsModal));
    if (settingsModal) settingsModal.addEventListener('click', (e) => { if (e.target === settingsModal) this._closeModal(settingsModal); });

    if (btnSaveSettings) btnSaveSettings.addEventListener('click', () => this._saveSettings());
  }

  async _openAbout() {
    const { aboutModal, aboutPlatform, aboutElectron, aboutChrome, aboutNode } = this._els;
    if (!aboutModal) return;

    try {
      const v = await window.aegis.system.version();
      if (v && typeof v === 'object') {
        if (aboutPlatform) aboutPlatform.textContent = v.platform || 'linux';
        if (aboutElectron) aboutElectron.textContent = v.electron || 'N/A';
        if (aboutChrome)   aboutChrome.textContent   = v.chrome   || 'N/A';
        if (aboutNode)     aboutNode.textContent     = v.node     || 'N/A';
      } else if (typeof v === 'string') {
        if (aboutPlatform) aboutPlatform.textContent = v;
      }
    } catch (_) { /* leave defaults */ }

    aboutModal.style.display = 'flex';
    aboutModal.hidden = false;
    aboutModal.classList.add('modal--open');
    if (window.bus) window.bus.emit(window.EVENTS.MODAL_OPEN, { modal: 'about' });
  }

  async _openSettings() {
    const { settingsModal } = this._els;
    if (!settingsModal) return;

    // Map setting keys to input element IDs
    const map = {
      'ollama.vision_model':        'settingVisionModel',
      'ollama.text_model':          'settingTextModel',
      'ollama.embedding_model':     'settingEmbeddingModel',
      'ollama.report_model':        'settingReportModel',
      'analysis.gpu_preferred':     'settingGpu',
      'analysis.max_concurrent':    'settingMaxConcurrent',
      'feeds.auto_refresh_minutes': 'settingRefreshMin'
    };

    for (const [key, elId] of Object.entries(map)) {
      try {
        const val = await window.aegis.settings.get(key);
        const el = this._els[elId];
        if (el && val != null) {
          if (el.type === 'checkbox') {
            el.checked = val === true || val === 'true' || val === 1;
          } else {
            el.value = val;
          }
        }
      } catch (_) { /* setting may not exist yet */ }
    }

    settingsModal.style.display = 'flex';
    settingsModal.hidden = false;
    settingsModal.classList.add('modal--open');
    if (window.bus) window.bus.emit(window.EVENTS.MODAL_OPEN, { modal: 'settings' });
  }

  async _saveSettings() {
    const map = {
      'ollama.vision_model':        'settingVisionModel',
      'ollama.text_model':          'settingTextModel',
      'ollama.embedding_model':     'settingEmbeddingModel',
      'ollama.report_model':        'settingReportModel',
      'analysis.gpu_preferred':     'settingGpu',
      'analysis.max_concurrent':    'settingMaxConcurrent',
      'feeds.auto_refresh_minutes': 'settingRefreshMin'
    };

    try {
      for (const [key, elId] of Object.entries(map)) {
        const el = this._els[elId];
        if (!el) continue;

        let value;
        if (el.type === 'checkbox') {
          value = el.checked;
        } else if (el.type === 'number') {
          value = el.value !== '' ? Number(el.value) : null;
        } else {
          value = el.value;
        }

        if (value != null) {
          await window.aegis.settings.set(key, value);
        }
      }

      this.showAlert({ type: 'success', title: 'Settings', message: 'Settings saved.' });
      this._closeModal(this._els.settingsModal);
    } catch (err) {
      this.showAlert({ type: 'error', title: 'Settings Error', message: 'Failed to save: ' + err.message });
    }
  }

  _closeModal(modal) {
    if (!modal) return;
    modal.style.display = 'none';
    modal.hidden = true;
    modal.classList.remove('modal--open');
    if (window.bus) window.bus.emit(window.EVENTS.MODAL_CLOSE, {});
  }

  /* ================================================================ */
  /*  7. Status Lights                                                 */
  /* ================================================================ */

  async _onSystemReady() {
    const { statusEngine, statusPython, statusOllama, statusFeedsCount } = this._els;

    // Engine always green — the app is running (status-light is a dot, class controls color)
    if (statusEngine) {
      statusEngine.className = 'status-light status-light--online';
    }

    // Python — pythonStatus() returns { running: bool, port: number|null }
    if (statusPython) {
      try {
        const py = await window.aegis.system.pythonStatus();
        const ok = py && py.running;
        statusPython.className = 'status-light ' + (ok ? 'status-light--online' : 'status-light--offline');
      } catch (_) {
        statusPython.className = 'status-light status-light--offline';
      }
    }

    // Ollama — ai.check() returns { connected: bool, ... }
    if (statusOllama) {
      try {
        const result = await window.aegis.ai.check();
        const ok = result && result.connected;
        statusOllama.className = 'status-light ' + (ok ? 'status-light--online' : 'status-light--offline');
      } catch (_) {
        statusOllama.className = 'status-light status-light--offline';
      }
    }

    // Feed count — feeds.status() returns { aircraft: {ok, count, lastUpdate}, ... }
    if (statusFeedsCount) {
      try {
        const status = await window.aegis.feeds.status();
        let count = 0;
        if (status && typeof status === 'object') {
          for (const key of Object.keys(status)) {
            if (status[key] && status[key].ok) count++;
          }
        }
        statusFeedsCount.textContent = String(count);
      } catch (_) {
        statusFeedsCount.textContent = '0';
      }
    }

    // Also fetch DB stats — getStats() returns { sightings, media, analyses, projects, feeds }
    try {
      const stats = await window.aegis.stats();
      this._updateDbStats(stats);
    } catch (_) { /* ignore */ }

    // Populate version in status bar
    try {
      const version = await window.aegis.system.version();
      const vEl = document.querySelector('.status-bar__version');
      if (vEl && version) vEl.textContent = 'v' + (version.app || '1.0.0');
    } catch (_) { /* ignore */ }
  }

  _updateAiStatus(status) {
    const el = this._els.statusOllama;
    if (!el) return;
    const ok = status && status.connected;
    el.className = 'status-light ' + (ok ? 'status-light--online' : 'status-light--offline');
  }

  _updateDbStats(stats) {
    if (!stats) return;
    // DB getStats() returns { sightings, media, analyses, projects, feeds }
    console.log('[UI] DB stats:', stats);
  }

  /* ================================================================ */
  /*  8. Clock — UTC every second                                      */
  /* ================================================================ */

  _startClock() {
    const tick = () => {
      const now = new Date();
      const utcFull = now.toISOString().replace('T', ' ').substring(0, 19) + ' UTC';
      const utcTime = now.toISOString().slice(11, 19) + 'Z';

      if (this._els.statusClock) this._els.statusClock.textContent = utcFull;
      if (this._els.hudClock)    this._els.hudClock.textContent    = utcTime;
    };
    tick();
    this._clockInterval = setInterval(tick, 1000);
  }

  /* ================================================================ */
  /*  9. Alert Toast System                                            */
  /* ================================================================ */

  showAlert({ type = 'info', title, message, duration = 6000 } = {}) {
    const container = this._els.alertContainer;
    if (!container) return;

    const id   = ++this._alertCounter;
    const time = new Date().toISOString().slice(11, 19) + 'Z';

    const toast = document.createElement('div');
    toast.className = 'alert-toast alert-toast--' + this._escapeHtml(type);
    toast.setAttribute('data-alert-id', String(id));
    toast.innerHTML =
      '<div>' +
      '<div class="alert-toast__title">' + this._escapeHtml(title || type.toUpperCase()) + '</div>' +
      '<div class="alert-toast__message">' + this._escapeHtml(message || '') + '</div>' +
      '<div class="alert-toast__time">' + time + '</div>' +
      '</div>' +
      '<button class="alert-toast__close" data-alert="' + id + '">&times;</button>';

    container.appendChild(toast);

    requestAnimationFrame(() => toast.classList.add('alert-visible'));

    const closeBtn = toast.querySelector('.alert-toast__close');
    if (closeBtn) closeBtn.addEventListener('click', () => this._dismissAlert(toast));

    if (duration > 0) {
      setTimeout(() => this._dismissAlert(toast), duration);
    }

    return id;
  }

  _dismissAlert(toast) {
    if (!toast || !toast.parentNode) return;
    toast.classList.remove('alert-visible');
    toast.classList.add('alert-exit');
    setTimeout(() => { if (toast.parentNode) toast.remove(); }, 350);
  }

  /* ================================================================ */
  /*  10. Layer Toggles                                                */
  /* ================================================================ */

  _bindLayerToggles() {
    document.querySelectorAll('.layer-toggle[data-layer]').forEach(btn => {
      btn.addEventListener('click', () => {
        const layer = btn.getAttribute('data-layer');
        if (!layer) return;
        const active = btn.classList.toggle('layer-toggle--active');
        if (window.bus) {
          window.bus.emit(window.EVENTS.GLOBE_LAYER_TOGGLE, { layer, active });
        }
      });
    });
  }

  /* ================================================================ */
  /*  11. Global Search (debounced)                                    */
  /* ================================================================ */

  _bindSearch() {
    const input = this._els.globalSearch;
    if (!input) return;

    input.addEventListener('input', () => {
      clearTimeout(this._searchTimeout);
      this._searchTimeout = setTimeout(() => {
        const query = input.value.trim();
        if (window.bus) {
          window.bus.emit(window.EVENTS.SEARCH_QUERY, { query });
        }
      }, 350);
    });

    input.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        input.value = '';
        input.blur();
      }
    });
  }

  /* ================================================================ */
  /*  12. Escape Key — close modals                                    */
  /* ================================================================ */

  _bindKeyboard() {
    document.addEventListener('keydown', (e) => {
      if (e.key !== 'Escape') return;
      const { aboutModal, settingsModal } = this._els;
      if (aboutModal && (aboutModal.style.display === 'flex' || aboutModal.classList.contains('modal--open'))) {
        this._closeModal(aboutModal);
      }
      if (settingsModal && (settingsModal.style.display === 'flex' || settingsModal.classList.contains('modal--open'))) {
        this._closeModal(settingsModal);
      }
    });
  }

  /* ================================================================ */
  /*  XSS Prevention                                                   */
  /* ================================================================ */

  _escapeHtml(str) {
    if (str == null) return '';
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  /* ================================================================ */
  /*  Cleanup                                                          */
  /* ================================================================ */

  destroy() {
    if (this._clockInterval) clearInterval(this._clockInterval);
    clearTimeout(this._searchTimeout);
    clearTimeout(this._sidebarSearchTimeout);
    this._clockInterval = null;
  }
}

window.UIController = UIController;
