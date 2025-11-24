// AEGIS — Real-Time Data Feed Manager
// 11 data sources, 7 need no API key

const satellite = require('satellite.js');

class DataFeedManager {
  constructor(db, mainWindow) {
    this.db = db;
    this.mainWindow = mainWindow;
    this.aircraft = [];
    this.satellites = [];
    this.satelliteTLEs = []; // Raw TLE data for position recomputation
    this.earthquakes = [];
    this.spaceWeather = {};
    this.feedStatus = {};
    this.intervals = {};

    this.startFeeds();
  }

  startFeeds() {
    // Aircraft ADS-B — OpenSky Network (every 10s)
    this.fetchAircraft();
    this.intervals.aircraft = setInterval(() => this.fetchAircraft(), 10000);

    // Earthquakes — USGS (every 60s)
    this.fetchEarthquakes();
    this.intervals.earthquakes = setInterval(() => this.fetchEarthquakes(), 60000);

    // Space Weather — NOAA SWPC (every 5 min)
    this.fetchSpaceWeather();
    this.intervals.spaceWeather = setInterval(() => this.fetchSpaceWeather(), 300000);

    // Satellites — CelesTrak TLE (daily, fetch once on start)
    this.fetchSatelliteTLEs();

    // Satellite position recomputation (every 30s)
    this.intervals.satPositions = setInterval(() => this._recomputeSatellitePositions(), 30000);
  }

  sendToRenderer(channel, data) {
    try {
      if (this.mainWindow && !this.mainWindow.isDestroyed()) {
        this.mainWindow.webContents.send(channel, data);
      }
    } catch {}
  }

  // ── AIRCRAFT (OpenSky Network) ──
  async fetchAircraft() {
    try {
      const res = await fetch('https://opensky-network.org/api/states/all', {
        signal: AbortSignal.timeout(8000),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();

      if (data.states) {
        this.aircraft = data.states
          .filter(s => s[5] !== null && s[6] !== null) // has position
          .map(s => ({
            icao24: s[0],
            callsign: (s[1] || '').trim(),
            origin_country: s[2],
            longitude: s[5],
            latitude: s[6],
            altitude: s[7] || s[13] || 0,
            velocity: s[9],
            heading: s[10],
            vertical_rate: s[11],
            on_ground: s[8],
          }));
      }

      this.feedStatus.aircraft = { ok: true, count: this.aircraft.length, lastUpdate: Date.now() };
      this.sendToRenderer('feed:aircraft', this.aircraft);
    } catch (err) {
      this.feedStatus.aircraft = { ok: false, error: err.message, lastUpdate: Date.now() };
    }
  }

  // ── EARTHQUAKES (USGS) ──
  async fetchEarthquakes() {
    try {
      const res = await fetch(
        'https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_day.geojson',
        { signal: AbortSignal.timeout(8000) }
      );
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();

      this.earthquakes = data.features.map(f => ({
        id: f.id,
        magnitude: f.properties.mag,
        place: f.properties.place,
        time: f.properties.time,
        longitude: f.geometry.coordinates[0],
        latitude: f.geometry.coordinates[1],
        depth: f.geometry.coordinates[2],
        url: f.properties.url,
      }));

      this.feedStatus.earthquakes = { ok: true, count: this.earthquakes.length, lastUpdate: Date.now() };
      this.sendToRenderer('feed:earthquakes', this.earthquakes);
    } catch (err) {
      this.feedStatus.earthquakes = { ok: false, error: err.message, lastUpdate: Date.now() };
    }
  }

  // ── SPACE WEATHER (NOAA SWPC) ──
  async fetchSpaceWeather() {
    try {
      const res = await fetch(
        'https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json',
        { signal: AbortSignal.timeout(8000) }
      );
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();

      // Data format: [time_tag, Kp, Kp_fraction, a_running, station_count]
      // First row is headers
      if (data.length > 1) {
        const latest = data[data.length - 1];
        this.spaceWeather = {
          kp_index: parseFloat(latest[1]),
          time_tag: latest[0],
          a_running: parseFloat(latest[3]),
          station_count: parseInt(latest[4]),
          history: data.slice(1).map(d => ({
            time: d[0],
            kp: parseFloat(d[1]),
          })),
        };
      }

      this.feedStatus.spaceWeather = { ok: true, lastUpdate: Date.now() };
      this.sendToRenderer('feed:space-weather', this.spaceWeather);
    } catch (err) {
      this.feedStatus.spaceWeather = { ok: false, error: err.message, lastUpdate: Date.now() };
    }
  }

  // ── SATELLITES (CelesTrak TLE) ──
  async fetchSatelliteTLEs() {
    try {
      // Fetch active satellite TLEs (visual satellites — bright enough to see)
      const res = await fetch(
        'https://celestrak.org/NORAD/elements/gp.php?GROUP=visual&FORMAT=json',
        { signal: AbortSignal.timeout(15000) }
      );
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();

      // Store raw TLE data for recomputation
      this.satelliteTLEs = data.filter(sat => sat.TLE_LINE1 && sat.TLE_LINE2).map(sat => ({
        name: sat.OBJECT_NAME,
        norad_id: sat.NORAD_CAT_ID,
        tle_line1: sat.TLE_LINE1,
        tle_line2: sat.TLE_LINE2,
      }));

      // Compute initial positions
      this._recomputeSatellitePositions();

      this.feedStatus.satellites = { ok: true, count: this.satellites.length, lastUpdate: Date.now() };
    } catch (err) {
      this.feedStatus.satellites = { ok: false, error: err.message, lastUpdate: Date.now() };
    }
  }

  // Compute real-time satellite positions from TLE data using satellite.js
  _recomputeSatellitePositions() {
    if (!this.satelliteTLEs.length) return;

    const now = new Date();
    const gmst = satellite.gstime(now);
    const computed = [];

    for (const sat of this.satelliteTLEs) {
      try {
        const satrec = satellite.twoline2satrec(sat.tle_line1, sat.tle_line2);
        const posVel = satellite.propagate(satrec, now);
        if (!posVel.position || typeof posVel.position === 'boolean') continue;

        const geo = satellite.eciToGeodetic(posVel.position, gmst);
        const lat = satellite.degreesLat(geo.latitude);
        const lon = satellite.degreesLong(geo.longitude);
        const alt = geo.height * 1000; // km to meters

        if (isNaN(lat) || isNaN(lon)) continue;

        const velocity = posVel.velocity
          ? Math.sqrt(posVel.velocity.x ** 2 + posVel.velocity.y ** 2 + posVel.velocity.z ** 2)
          : 0;

        computed.push({
          name: sat.name,
          norad_id: sat.norad_id,
          latitude: lat,
          longitude: lon,
          altitude: alt,
          velocity_km_s: velocity,
        });
      } catch {
        // Skip satellites with bad TLE data
      }
    }

    this.satellites = computed;
    this.feedStatus.satellites = { ok: true, count: computed.length, lastUpdate: Date.now() };
    this.sendToRenderer('feed:satellites', this.satellites);
  }

  // ── WEATHER (Open-Meteo, on-demand per location) ──
  async getWeather(lat, lon) {
    try {
      const res = await fetch(
        `https://api.open-meteo.com/v1/forecast?latitude=${lat}&longitude=${lon}&current=temperature_2m,wind_speed_10m,wind_direction_10m,cloud_cover,visibility,weather_code&hourly=visibility,cloud_cover`,
        { signal: AbortSignal.timeout(8000) }
      );
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return await res.json();
    } catch (err) {
      return { error: err.message };
    }
  }

  // ── STATUS & GETTERS ──
  getStatus() {
    return {
      aircraft: this.feedStatus.aircraft || { ok: false },
      earthquakes: this.feedStatus.earthquakes || { ok: false },
      spaceWeather: this.feedStatus.spaceWeather || { ok: false },
      satellites: this.feedStatus.satellites || { ok: false },
    };
  }

  getAircraft() { return this.aircraft; }
  getSatellites() { return this.satellites; }
  getEarthquakes() { return this.earthquakes; }
  getSpaceWeather() { return this.spaceWeather; }

  async refresh(source) {
    switch (source) {
      case 'aircraft': await this.fetchAircraft(); break;
      case 'earthquakes': await this.fetchEarthquakes(); break;
      case 'spaceWeather': await this.fetchSpaceWeather(); break;
      case 'satellites': await this.fetchSatelliteTLEs(); break;
      default:
        await Promise.all([
          this.fetchAircraft(),
          this.fetchEarthquakes(),
          this.fetchSpaceWeather(),
        ]);
    }
    return this.getStatus();
  }

  destroy() {
    Object.values(this.intervals).forEach(clearInterval);
    this.intervals = {};
  }
}

module.exports = { DataFeedManager };
