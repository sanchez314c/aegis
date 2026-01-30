// ===================================================================
//  AEGIS GLOBE — CesiumJS 3D Globe Controller
//  Handles aircraft, earthquakes, satellites, sightings, military zones
// ===================================================================

if (!window.CESIUM_BASE_URL) {
  window.CESIUM_BASE_URL = '../../node_modules/cesium/Build/Cesium/';
}

class AegisGlobe {
  constructor(containerSelector) {
    this.container = document.querySelector(containerSelector);
    this.viewer = null;
    this.layers = {
      aircraft: true,
      satellites: false,
      earthquakes: true,
      sightings: true,
      military: false,
      weather: false,
    };
    this.entities = {
      aircraft: new Map(),
      satellites: new Map(),
      earthquakes: new Map(),
      sightings: new Map(),
      military: [],
    };
    this._hudAnimId = null;
    this._init();
  }

  // ── Initialization ──────────────────────────────────────────

  async _init() {
    if (!this.container) {
      console.warn('[Globe] Container not found');
      return;
    }

    // Disable default Cesium Ion token requirement
    Cesium.Ion.defaultAccessToken = undefined;

    // CartoDB Dark Matter tiles — free, no API key
    const darkMatterProvider = new Cesium.UrlTemplateImageryProvider({
      url: 'https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}.png',
      subdomains: ['a', 'b', 'c', 'd'],
      credit: new Cesium.Credit('CartoDB'),
      minimumLevel: 0,
      maximumLevel: 18,
    });

    this.viewer = new Cesium.Viewer(this.container, {
      imageryProvider: darkMatterProvider,
      baseLayerPicker: false,
      geocoder: false,
      homeButton: false,
      sceneModePicker: false,
      selectionIndicator: false,
      navigationHelpButton: false,
      animation: false,
      timeline: false,
      fullscreenButton: false,
      infoBox: false,
      creditContainer: document.createElement('div'),
      requestRenderMode: false,
      maximumRenderTimeChange: Infinity,
      skyBox: false,
      skyAtmosphere: false,
      contextOptions: {
        webgl: {
          alpha: false,
          antialias: true,
          preserveDrawingBuffer: false,
        },
      },
    });

    const scene = this.viewer.scene;

    // Dark atmosphere
    scene.backgroundColor = Cesium.Color.BLACK;
    scene.globe.baseColor = Cesium.Color.fromCssColorString('#0a0e17');
    scene.globe.showGroundAtmosphere = false;
    scene.globe.enableLighting = false;
    scene.fog.enabled = false;
    if (scene.sun) scene.sun.show = false;
    if (scene.moon) scene.moon.show = false;

    // Bloom post-processing for glow effects
    if (scene.postProcessStages) {
      const bloom = scene.postProcessStages.bloom;
      if (bloom) {
        bloom.enabled = true;
        bloom.contrast = 119;
        bloom.brightness = -0.3;
        bloom.glowOnly = false;
        bloom.delta = 0.9;
        bloom.sigma = 3.78;
        bloom.stepSize = 5;
      }
    }

    // Initial camera — North America overview
    this.viewer.camera.setView({
      destination: Cesium.Cartesian3.fromDegrees(-98.5795, 39.8283, 15000000),
      orientation: {
        heading: 0,
        pitch: Cesium.Math.toRadians(-90),
        roll: 0,
      },
    });

    // Click handler
    const handler = new Cesium.ScreenSpaceEventHandler(scene.canvas);
    handler.setInputAction((click) => this._handleClick(click), Cesium.ScreenSpaceEventType.LEFT_CLICK);

    // Mouse move for coordinate HUD
    handler.setInputAction((movement) => this._handleMouseMove(movement), Cesium.ScreenSpaceEventType.MOUSE_MOVE);

    this._bindEvents();
    this._startHUDLoop();

    const bus = window.bus;
    const EVENTS = window.EVENTS;
    if (bus && EVENTS) {
      bus.emit(EVENTS.GLOBE_READY);
    }
    console.log('[Globe] CesiumJS initialized');
  }

  // ── Event Binding ───────────────────────────────────────────

  _bindEvents() {
    const bus = window.bus;
    const EVENTS = window.EVENTS;
    if (!bus || !EVENTS) {
      console.warn('[Globe] bus or EVENTS not found on window');
      return;
    }

    bus.on(EVENTS.GLOBE_FLY_TO, (opts) => this.flyTo(opts));
    bus.on(EVENTS.GLOBE_ADD_MARKER, (opts) => this.addMarker(opts));
    bus.on(EVENTS.GLOBE_REMOVE_MARKER, (opts) => this.removeMarker(opts));
    bus.on(EVENTS.GLOBE_CLEAR_MARKERS, (opts) => this.clearMarkers(opts?.type));
    bus.on(EVENTS.GLOBE_LAYER_TOGGLE, (opts) => this.toggleLayer(opts.layer, opts.active));

    // Feed updates — data arrives as arrays directly from main process
    bus.on(EVENTS.FEED_AIRCRAFT_UPDATE, (data) => this._updateAircraft(data));
    bus.on(EVENTS.FEED_EARTHQUAKE_UPDATE, (data) => this._updateEarthquakes(data));
    bus.on(EVENTS.FEED_SATELLITE_UPDATE, (data) => this._updateSatellites(data));

    // Sighting selection — fly to location
    bus.on(EVENTS.SIGHTING_SELECTED, (sighting) => {
      if (sighting?.latitude && sighting?.longitude) {
        this.flyTo({ lat: sighting.latitude, lon: sighting.longitude, alt: 500000 });
      }
    });
  }

  // ── Camera ──────────────────────────────────────────────────

  flyTo({ lat, lon, alt = 1000000, duration = 2 }) {
    if (!this.viewer) return;
    this.viewer.camera.flyTo({
      destination: Cesium.Cartesian3.fromDegrees(lon, lat, alt),
      duration,
    });
  }

  resetView() {
    this.flyTo({ lat: 39.8283, lon: -98.5795, alt: 15000000, duration: 2 });
  }

  // ── Layer Toggle ────────────────────────────────────────────

  toggleLayer(layer, active) {
    this.layers[layer] = active;

    if (!active) {
      // Hide all entities of this layer type
      if (layer === 'military') {
        for (const entity of this.entities.military) {
          this.viewer.entities.remove(entity);
        }
        this.entities.military = [];
      } else if (this.entities[layer]) {
        for (const [, entity] of this.entities[layer]) {
          this.viewer.entities.remove(entity);
        }
        this.entities[layer].clear();
      }
    }

    // Update toggle button UI
    const btn = document.querySelector('[data-layer="' + layer + '"]');
    if (btn) btn.classList.toggle('layer-toggle--active', active);
  }

  // ── Marker CRUD ─────────────────────────────────────────────

  addMarker({ id, type = 'sighting', lat, lon, alt, label, color, pixelSize, data }) {
    if (!this.viewer) return null;

    const colorMap = {
      sighting: '#a855f7',
      aircraft: '#00f0ff',
      earthquake: '#ff3333',
      satellite: '#00ff88',
    };

    const cssColor = color || colorMap[type] || '#00f0ff';
    const entityColor = Cesium.Color.fromCssColorString(cssColor);
    const size = pixelSize || (type === 'earthquake' ? 6 + (data?.magnitude || 0) * 2 : 8);
    const height = alt || 0;

    const entityOpts = {
      id: type + '-' + id,
      position: Cesium.Cartesian3.fromDegrees(lon, lat, height),
      point: {
        pixelSize: size,
        color: entityColor,
        outlineColor: entityColor.withAlpha(0.3),
        outlineWidth: 3,
        disableDepthTestDistance: Number.POSITIVE_INFINITY,
      },
      properties: { type: type, data: data || {} },
    };

    // Clamp ground entities to terrain
    if (type !== 'satellite') {
      entityOpts.point.heightReference = Cesium.HeightReference.CLAMP_TO_GROUND;
    }

    if (label) {
      entityOpts.label = {
        text: label,
        font: '10px Share Tech Mono',
        fillColor: Cesium.Color.fromCssColorString('#94a3b8'),
        outlineColor: Cesium.Color.BLACK,
        outlineWidth: 2,
        style: Cesium.LabelStyle.FILL_AND_OUTLINE,
        pixelOffset: new Cesium.Cartesian2(0, -16),
        disableDepthTestDistance: Number.POSITIVE_INFINITY,
        scaleByDistance: new Cesium.NearFarScalar(1e4, 1.0, 1e7, 0.4),
      };
      if (type !== 'satellite') {
        entityOpts.label.heightReference = Cesium.HeightReference.CLAMP_TO_GROUND;
      }
    }

    const entity = this.viewer.entities.add(entityOpts);

    if (type === 'military') {
      this.entities.military.push(entity);
    } else if (this.entities[type]) {
      this.entities[type].set(id, entity);
    }

    return entity;
  }

  removeMarker({ id, type = 'sighting' }) {
    if (!this.viewer) return;
    const entity = this.entities[type]?.get(id);
    if (entity) {
      this.viewer.entities.remove(entity);
      this.entities[type].delete(id);
    }
  }

  clearMarkers(type) {
    if (!this.viewer) return;
    if (type) {
      if (type === 'military') {
        for (const entity of this.entities.military) {
          this.viewer.entities.remove(entity);
        }
        this.entities.military = [];
      } else if (this.entities[type]) {
        for (const [, entity] of this.entities[type]) {
          this.viewer.entities.remove(entity);
        }
        this.entities[type].clear();
      }
    } else {
      this.viewer.entities.removeAll();
      for (const key of Object.keys(this.entities)) {
        if (this.entities[key] instanceof Map) {
          this.entities[key].clear();
        } else {
          this.entities[key] = [];
        }
      }
    }
  }

  // ── Aircraft Update ─────────────────────────────────────────
  // Data format: [{ icao24, callsign, origin_country, longitude, latitude,
  //                 altitude, velocity, heading, vertical_rate, on_ground }, ...]

  _updateAircraft(data) {
    if (!this.layers.aircraft || !Array.isArray(data)) return;

    const seen = new Set();

    for (const ac of data) {
      if (ac.latitude == null || ac.longitude == null) continue;

      const id = ac.icao24;
      seen.add(id);

      const existing = this.entities.aircraft.get(id);
      if (existing) {
        // Update position of existing aircraft
        existing.position = Cesium.Cartesian3.fromDegrees(
          ac.longitude, ac.latitude, ac.altitude || 0
        );
        // Update label if callsign changed
        if (existing.label && ac.callsign) {
          existing.label.text = (ac.callsign || '').trim();
        }
      } else {
        // Add new aircraft entity
        this.addMarker({
          id: id,
          type: 'aircraft',
          lat: ac.latitude,
          lon: ac.longitude,
          alt: ac.altitude || 0,
          label: (ac.callsign || '').trim() || null,
          data: {
            icao24: ac.icao24,
            callsign: ac.callsign,
            origin_country: ac.origin_country,
            altitude: ac.altitude,
            velocity: ac.velocity,
            heading: ac.heading,
            vertical_rate: ac.vertical_rate,
            on_ground: ac.on_ground,
          },
        });
      }
    }

    // Remove stale aircraft no longer in feed
    for (const [id] of this.entities.aircraft) {
      if (!seen.has(id)) {
        this.removeMarker({ id: id, type: 'aircraft' });
      }
    }

    // Update HUD aircraft count
    const countEl = document.getElementById('hudAircraftCount');
    if (countEl) {
      countEl.textContent = String(data.length);
    }
  }

  // ── Earthquake Update ───────────────────────────────────────
  // Data format: [{ id, magnitude, place, time, longitude, latitude, depth, url }, ...]

  _updateEarthquakes(data) {
    if (!this.layers.earthquakes || !Array.isArray(data)) return;

    this.clearMarkers('earthquakes');

    for (const eq of data) {
      if (eq.latitude == null || eq.longitude == null) continue;

      const mag = eq.magnitude || 0;
      this.addMarker({
        id: eq.id,
        type: 'earthquakes',
        lat: eq.latitude,
        lon: eq.longitude,
        label: 'M' + mag.toFixed(1),
        pixelSize: 6 + mag * 2,
        color: this._earthquakeColor(mag),
        data: {
          id: eq.id,
          magnitude: mag,
          place: eq.place,
          time: eq.time,
          depth: eq.depth,
          url: eq.url,
        },
      });
    }
  }

  _earthquakeColor(mag) {
    // Gradient from yellow (low) to deep red (high)
    if (mag >= 7) return '#ff0000';
    if (mag >= 5) return '#ff3333';
    if (mag >= 3) return '#ff6644';
    return '#ff9966';
  }

  // ── Satellite Update ────────────────────────────────────────
  // Data format: [{ name, norad_id, latitude, longitude, altitude, velocity_km_s }, ...]

  _updateSatellites(data) {
    if (!this.layers.satellites || !Array.isArray(data)) return;

    this.clearMarkers('satellites');

    for (const sat of data) {
      if (sat.latitude == null || sat.longitude == null) continue;

      const altKm = sat.altitude ? sat.altitude.toFixed(0) : '?';
      const id = sat.norad_id || sat.name;

      this.addMarker({
        id: id,
        type: 'satellites',
        lat: sat.latitude,
        lon: sat.longitude,
        alt: (sat.altitude || 400) * 1000, // Convert km to meters for Cesium
        label: sat.name + ' [' + altKm + ' km]',
        color: '#00ff88',
        pixelSize: 6,
        data: {
          name: sat.name,
          norad_id: sat.norad_id,
          latitude: sat.latitude,
          longitude: sat.longitude,
          altitude: sat.altitude,
          velocity_km_s: sat.velocity_km_s,
        },
      });
    }
  }

  // ── Sightings (from DB) ─────────────────────────────────────

  loadSightings(sightings) {
    if (!this.viewer || !this.layers.sightings) return;
    if (!Array.isArray(sightings)) return;

    this.clearMarkers('sightings');

    for (const s of sightings) {
      if (s.latitude == null || s.longitude == null) continue;

      this.addMarker({
        id: s.id,
        type: 'sightings',
        lat: s.latitude,
        lon: s.longitude,
        label: s.title || null,
        color: '#a855f7',
        pixelSize: 10,
        data: s,
      });
    }
  }

  // ── Military Airspace Zones ─────────────────────────────────

  addMilitaryZones(zones) {
    if (!this.viewer || !this.layers.military) return;
    if (!Array.isArray(zones)) return;

    // Clear existing military zones
    for (const entity of this.entities.military) {
      this.viewer.entities.remove(entity);
    }
    this.entities.military = [];

    for (const zone of zones) {
      if (!zone.coordinates || zone.coordinates.length < 3) continue;

      const positions = [];
      for (const [lon, lat] of zone.coordinates) {
        positions.push(lon, lat);
      }

      const zoneColor = Cesium.Color.fromCssColorString('#ff3333');

      const entity = this.viewer.entities.add({
        id: 'military-' + zone.id,
        polygon: {
          hierarchy: Cesium.Cartesian3.fromDegreesArray(positions),
          material: zoneColor.withAlpha(0.08),
          outline: true,
          outlineColor: zoneColor.withAlpha(0.4),
          outlineWidth: 1,
          height: 0,
          heightReference: Cesium.HeightReference.CLAMP_TO_GROUND,
        },
        label: zone.name ? {
          text: zone.name,
          font: '9px Share Tech Mono',
          fillColor: zoneColor.withAlpha(0.6),
          style: Cesium.LabelStyle.FILL,
          disableDepthTestDistance: Number.POSITIVE_INFINITY,
        } : undefined,
        properties: { type: 'military', data: zone },
      });

      this.entities.military.push(entity);
    }
  }

  // ── Sighting Connection Arcs ────────────────────────────────

  addSightingArc(fromSighting, toSighting, color) {
    if (!this.viewer) return null;
    if (!fromSighting?.latitude || !fromSighting?.longitude) return null;
    if (!toSighting?.latitude || !toSighting?.longitude) return null;

    const cssColor = color || '#a855f7';
    const id = 'arc-' + fromSighting.id + '-' + toSighting.id;

    const entity = this.viewer.entities.add({
      id: id,
      polyline: {
        positions: Cesium.Cartesian3.fromDegreesArrayHeights([
          fromSighting.longitude, fromSighting.latitude, 0,
          toSighting.longitude, toSighting.latitude, 0,
        ]),
        width: 1.5,
        material: new Cesium.PolylineGlowMaterialProperty({
          glowPower: 0.2,
          color: Cesium.Color.fromCssColorString(cssColor).withAlpha(0.6),
        }),
        arcType: Cesium.ArcType.GEODESIC,
        clampToGround: true,
      },
      properties: { type: 'arc' },
    });

    return entity;
  }

  clearArcs() {
    if (!this.viewer) return;
    const toRemove = [];
    const values = this.viewer.entities.values;
    for (let i = 0; i < values.length; i++) {
      if (values[i].id && values[i].id.startsWith('arc-')) {
        toRemove.push(values[i]);
      }
    }
    for (const e of toRemove) {
      this.viewer.entities.remove(e);
    }
  }

  // ── Click Handler ───────────────────────────────────────────

  _handleClick(click) {
    if (!this.viewer) return;

    const picked = this.viewer.scene.pick(click.position);
    if (!Cesium.defined(picked) || !picked.id) return;

    const entity = picked.id;
    const props = entity.properties;
    if (!props) return;

    const type = props.type?.getValue();
    const data = props.data?.getValue();

    const bus = window.bus;
    const EVENTS = window.EVENTS;
    if (!bus || !EVENTS) return;

    if (type === 'sightings' && data?.id) {
      bus.emit(EVENTS.SIGHTING_SELECTED, data);
    } else if (type === 'aircraft') {
      bus.emit(EVENTS.DETAIL_PANEL_UPDATE, { type: 'aircraft', data: data });
    } else if (type === 'earthquakes') {
      bus.emit(EVENTS.DETAIL_PANEL_UPDATE, { type: 'earthquake', data: data });
    } else if (type === 'satellites') {
      bus.emit(EVENTS.DETAIL_PANEL_UPDATE, { type: 'satellite', data: data });
    }
  }

  // ── Mouse Move — HUD Coordinates ───────────────────────────

  _handleMouseMove(movement) {
    if (!this.viewer) return;

    const ray = this.viewer.camera.getPickRay(movement.endPosition);
    if (!ray) return;

    const cartesian = this.viewer.scene.globe.pick(ray, this.viewer.scene);
    if (!cartesian) return;

    const carto = Cesium.Cartographic.fromCartesian(cartesian);
    const lat = Cesium.Math.toDegrees(carto.latitude);
    const lon = Cesium.Math.toDegrees(carto.longitude);

    const coordEl = document.getElementById('hudCoords');
    if (coordEl) {
      const latDir = lat >= 0 ? 'N' : 'S';
      const lonDir = lon >= 0 ? 'E' : 'W';
      coordEl.textContent = Math.abs(lat).toFixed(4) + latDir + ' ' + Math.abs(lon).toFixed(4) + lonDir;
    }
  }

  // ── HUD Update Loop ────────────────────────────────────────

  _startHUDLoop() {
    if (!this.viewer) return;

    const tick = () => {
      if (!this.viewer || this.viewer.isDestroyed()) return;

      const cam = this.viewer.camera;
      const carto = Cesium.Cartographic.fromCartesian(cam.position);
      const alt = carto.height;

      const altEl = document.getElementById('hud-altitude');
      if (altEl) {
        if (alt > 1000000) {
          altEl.textContent = 'ALT ' + (alt / 1000000).toFixed(1) + 'M km';
        } else if (alt > 1000) {
          altEl.textContent = 'ALT ' + (alt / 1000).toFixed(1) + ' km';
        } else {
          altEl.textContent = 'ALT ' + alt.toFixed(0) + ' m';
        }
      }

      const headingEl = document.getElementById('hud-heading');
      if (headingEl) {
        const heading = Cesium.Math.toDegrees(cam.heading);
        headingEl.textContent = 'HDG ' + heading.toFixed(1);
      }

      this._hudAnimId = requestAnimationFrame(tick);
    };

    this._hudAnimId = requestAnimationFrame(tick);
  }

  // ── Cleanup ─────────────────────────────────────────────────

  destroy() {
    if (this._hudAnimId) {
      cancelAnimationFrame(this._hudAnimId);
      this._hudAnimId = null;
    }
    if (this.viewer && !this.viewer.isDestroyed()) {
      this.viewer.destroy();
      this.viewer = null;
    }
  }
}

window.AegisGlobe = AegisGlobe;
