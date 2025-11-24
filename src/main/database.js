// AEGIS — SQLite Database Manager
// better-sqlite3, WAL mode, FTS5

const Database = require('better-sqlite3');
const crypto = require('crypto');

class DatabaseManager {
  constructor(dbPath) {
    this.dbPath = dbPath;
    this.db = null;
  }

  initialize() {
    this.db = new Database(this.dbPath);

    // Performance pragmas
    this.db.pragma('journal_mode = WAL');
    this.db.pragma('foreign_keys = ON');
    this.db.pragma('synchronous = NORMAL');
    this.db.pragma('cache_size = -64000'); // 64MB cache

    this.createTables();
    this.seedDefaults();
  }

  createTables() {
    this.db.exec(`
      -- ═══════════════════════════════════════════════
      -- SIGHTINGS - Core UAP case records
      -- ═══════════════════════════════════════════════
      CREATE TABLE IF NOT EXISTS sightings (
        id              TEXT PRIMARY KEY,
        title           TEXT NOT NULL,
        description     TEXT,
        date_observed   TEXT,
        time_observed   TEXT,
        duration_seconds REAL,
        location_name   TEXT,
        latitude        REAL,
        longitude       REAL,
        altitude_meters REAL,
        source          TEXT,
        source_url      TEXT,
        classification  TEXT DEFAULT 'unknown',
        shape           TEXT,
        color           TEXT,
        size_estimate   TEXT,
        witness_count   INTEGER DEFAULT 1,
        credibility     REAL,
        tags            TEXT,
        notes           TEXT,
        created_at      TEXT NOT NULL DEFAULT (datetime('now')),
        updated_at      TEXT NOT NULL DEFAULT (datetime('now'))
      );

      CREATE INDEX IF NOT EXISTS idx_sightings_date ON sightings(date_observed);
      CREATE INDEX IF NOT EXISTS idx_sightings_location ON sightings(latitude, longitude);
      CREATE INDEX IF NOT EXISTS idx_sightings_classification ON sightings(classification);
      CREATE INDEX IF NOT EXISTS idx_sightings_source ON sightings(source);

      -- ═══════════════════════════════════════════════
      -- MEDIA - Video/photo files
      -- ═══════════════════════════════════════════════
      CREATE TABLE IF NOT EXISTS media (
        id              TEXT PRIMARY KEY,
        sighting_id     TEXT,
        file_name       TEXT NOT NULL,
        file_path       TEXT NOT NULL,
        file_size_bytes INTEGER,
        mime_type       TEXT NOT NULL,
        media_type      TEXT NOT NULL,
        width           INTEGER,
        height          INTEGER,
        duration_seconds REAL,
        frame_count     INTEGER,
        fps             REAL,
        codec           TEXT,
        hash_sha256     TEXT,
        is_reference    INTEGER DEFAULT 0,
        thumbnail_path  TEXT,
        metadata_json   TEXT,
        imported_at     TEXT NOT NULL DEFAULT (datetime('now')),
        FOREIGN KEY (sighting_id) REFERENCES sightings(id) ON DELETE SET NULL
      );

      CREATE INDEX IF NOT EXISTS idx_media_sighting ON media(sighting_id);
      CREATE INDEX IF NOT EXISTS idx_media_hash ON media(hash_sha256);
      CREATE INDEX IF NOT EXISTS idx_media_type ON media(media_type);

      -- ═══════════════════════════════════════════════
      -- ANALYSES - Analysis runs and results
      -- ═══════════════════════════════════════════════
      CREATE TABLE IF NOT EXISTS analyses (
        id              TEXT PRIMARY KEY,
        media_id        TEXT NOT NULL,
        sighting_id     TEXT,
        analyzer_type   TEXT NOT NULL,
        status          TEXT NOT NULL DEFAULT 'queued',
        progress        REAL DEFAULT 0.0,
        started_at      TEXT,
        completed_at    TEXT,
        duration_seconds REAL,
        gpu_used        INTEGER DEFAULT 0,
        error_message   TEXT,
        result_json     TEXT,
        confidence      REAL,
        anomaly_count   INTEGER DEFAULT 0,
        output_video_path TEXT,
        output_files_json TEXT,
        options_json    TEXT,
        created_at      TEXT NOT NULL DEFAULT (datetime('now')),
        FOREIGN KEY (media_id) REFERENCES media(id) ON DELETE CASCADE,
        FOREIGN KEY (sighting_id) REFERENCES sightings(id) ON DELETE SET NULL
      );

      CREATE INDEX IF NOT EXISTS idx_analyses_media ON analyses(media_id);
      CREATE INDEX IF NOT EXISTS idx_analyses_sighting ON analyses(sighting_id);
      CREATE INDEX IF NOT EXISTS idx_analyses_type ON analyses(analyzer_type);
      CREATE INDEX IF NOT EXISTS idx_analyses_status ON analyses(status);

      -- ═══════════════════════════════════════════════
      -- ANNOTATIONS - User/auto annotations on media
      -- ═══════════════════════════════════════════════
      CREATE TABLE IF NOT EXISTS annotations (
        id              TEXT PRIMARY KEY,
        media_id        TEXT NOT NULL,
        analysis_id     TEXT,
        annotation_type TEXT NOT NULL,
        label           TEXT,
        description     TEXT,
        x               REAL,
        y               REAL,
        width           REAL,
        height          REAL,
        frame_start     INTEGER,
        frame_end       INTEGER,
        time_start      REAL,
        time_end        REAL,
        color           TEXT DEFAULT '#00ff00',
        data_json       TEXT,
        is_auto         INTEGER DEFAULT 0,
        created_at      TEXT NOT NULL DEFAULT (datetime('now')),
        updated_at      TEXT NOT NULL DEFAULT (datetime('now')),
        FOREIGN KEY (media_id) REFERENCES media(id) ON DELETE CASCADE,
        FOREIGN KEY (analysis_id) REFERENCES analyses(id) ON DELETE SET NULL
      );

      CREATE INDEX IF NOT EXISTS idx_annotations_media ON annotations(media_id);
      CREATE INDEX IF NOT EXISTS idx_annotations_analysis ON annotations(analysis_id);

      -- ═══════════════════════════════════════════════
      -- DATA_FEEDS - Cached external feed data
      -- ═══════════════════════════════════════════════
      CREATE TABLE IF NOT EXISTS data_feeds (
        id              TEXT PRIMARY KEY,
        feed_source     TEXT NOT NULL,
        feed_type       TEXT NOT NULL,
        title           TEXT,
        content         TEXT,
        url             TEXT,
        date_published  TEXT,
        latitude        REAL,
        longitude       REAL,
        raw_json        TEXT,
        is_read         INTEGER DEFAULT 0,
        is_bookmarked   INTEGER DEFAULT 0,
        linked_sighting_id TEXT,
        fetched_at      TEXT NOT NULL DEFAULT (datetime('now')),
        FOREIGN KEY (linked_sighting_id) REFERENCES sightings(id) ON DELETE SET NULL
      );

      CREATE INDEX IF NOT EXISTS idx_feeds_source ON data_feeds(feed_source);
      CREATE INDEX IF NOT EXISTS idx_feeds_date ON data_feeds(date_published);
      CREATE INDEX IF NOT EXISTS idx_feeds_location ON data_feeds(latitude, longitude);

      -- ═══════════════════════════════════════════════
      -- PROJECTS - Group sightings
      -- ═══════════════════════════════════════════════
      CREATE TABLE IF NOT EXISTS projects (
        id              TEXT PRIMARY KEY,
        name            TEXT NOT NULL,
        description     TEXT,
        created_at      TEXT NOT NULL DEFAULT (datetime('now')),
        updated_at      TEXT NOT NULL DEFAULT (datetime('now'))
      );

      CREATE TABLE IF NOT EXISTS project_sightings (
        project_id      TEXT NOT NULL,
        sighting_id     TEXT NOT NULL,
        added_at        TEXT NOT NULL DEFAULT (datetime('now')),
        PRIMARY KEY (project_id, sighting_id),
        FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
        FOREIGN KEY (sighting_id) REFERENCES sightings(id) ON DELETE CASCADE
      );

      -- ═══════════════════════════════════════════════
      -- EMBEDDINGS - Vector storage for RAG
      -- ═══════════════════════════════════════════════
      CREATE TABLE IF NOT EXISTS sighting_embeddings (
        sighting_id TEXT PRIMARY KEY REFERENCES sightings(id) ON DELETE CASCADE,
        embedding   BLOB NOT NULL,
        text_content TEXT,
        model_used  TEXT DEFAULT 'nomic-embed-text',
        created_at  TEXT DEFAULT (datetime('now'))
      );

      -- ═══════════════════════════════════════════════
      -- SETTINGS - Key-value store
      -- ═══════════════════════════════════════════════
      CREATE TABLE IF NOT EXISTS settings (
        key         TEXT PRIMARY KEY,
        value       TEXT,
        updated_at  TEXT NOT NULL DEFAULT (datetime('now'))
      );

      -- ═══════════════════════════════════════════════
      -- FULL-TEXT SEARCH (FTS5)
      -- ═══════════════════════════════════════════════
      CREATE VIRTUAL TABLE IF NOT EXISTS sightings_fts USING fts5(
        title,
        description,
        location_name,
        notes,
        tags,
        content='sightings',
        content_rowid='rowid'
      );

      -- FTS sync triggers
      CREATE TRIGGER IF NOT EXISTS sightings_ai AFTER INSERT ON sightings BEGIN
        INSERT INTO sightings_fts(rowid, title, description, location_name, notes, tags)
        VALUES (new.rowid, new.title, new.description, new.location_name, new.notes, new.tags);
      END;

      CREATE TRIGGER IF NOT EXISTS sightings_ad AFTER DELETE ON sightings BEGIN
        INSERT INTO sightings_fts(sightings_fts, rowid, title, description, location_name, notes, tags)
        VALUES ('delete', old.rowid, old.title, old.description, old.location_name, old.notes, old.tags);
      END;

      CREATE TRIGGER IF NOT EXISTS sightings_au AFTER UPDATE ON sightings BEGIN
        INSERT INTO sightings_fts(sightings_fts, rowid, title, description, location_name, notes, tags)
        VALUES ('delete', old.rowid, old.title, old.description, old.location_name, old.notes, old.tags);
        INSERT INTO sightings_fts(rowid, title, description, location_name, notes, tags)
        VALUES (new.rowid, new.title, new.description, new.location_name, new.notes, new.tags);
      END;

      CREATE VIRTUAL TABLE IF NOT EXISTS feeds_fts USING fts5(
        title,
        content,
        content='data_feeds',
        content_rowid='rowid'
      );

      CREATE TRIGGER IF NOT EXISTS feeds_ai AFTER INSERT ON data_feeds BEGIN
        INSERT INTO feeds_fts(rowid, title, content) VALUES (new.rowid, new.title, new.content);
      END;

      CREATE TRIGGER IF NOT EXISTS feeds_ad AFTER DELETE ON data_feeds BEGIN
        INSERT INTO feeds_fts(feeds_fts, rowid, title, content) VALUES ('delete', old.rowid, old.title, old.content);
      END;
    `);
  }

  seedDefaults() {
    const stmt = this.db.prepare(
      'INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)'
    );
    const defaults = {
      'app.version': '1.0.0',
      'analysis.gpu_preferred': 'true',
      'analysis.max_concurrent': '3',
      'analysis.default_confidence_threshold': '0.5',
      'media.auto_thumbnail': 'true',
      'media.copy_on_import': 'true',
      'feeds.auto_refresh_minutes': '60',
      'ollama.vision_model': 'qwen3-vl:8b',
      'ollama.text_model': 'qwen3-nothink:8b',
      'ollama.embedding_model': 'nomic-embed-text',
      'ollama.report_model': 'qwen3:30b-nothink',
      'ui.layout': '',
    };
    const insertMany = this.db.transaction(() => {
      for (const [key, value] of Object.entries(defaults)) {
        stmt.run(key, value);
      }
    });
    insertMany();
  }

  // ── SIGHTINGS CRUD ──
  createSighting(data) {
    const id = data.id || crypto.randomUUID();
    const stmt = this.db.prepare(`
      INSERT INTO sightings (id, title, description, date_observed, time_observed,
        duration_seconds, location_name, latitude, longitude, altitude_meters,
        source, source_url, classification, shape, color, size_estimate,
        witness_count, credibility, tags, notes)
      VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    `);
    stmt.run(id, data.title, data.description, data.date_observed, data.time_observed,
      data.duration_seconds, data.location_name, data.latitude, data.longitude,
      data.altitude_meters, data.source, data.source_url, data.classification || 'unknown',
      data.shape, data.color, data.size_estimate, data.witness_count || 1,
      data.credibility, JSON.stringify(data.tags || []), data.notes);
    return this.getSighting(id);
  }

  getSighting(id) {
    return this.db.prepare('SELECT * FROM sightings WHERE id = ?').get(id);
  }

  listSightings(filters = {}) {
    let sql = 'SELECT * FROM sightings';
    const conditions = [];
    const params = [];

    if (filters.classification) {
      conditions.push('classification = ?');
      params.push(filters.classification);
    }
    if (filters.shape) {
      conditions.push('shape = ?');
      params.push(filters.shape);
    }
    if (filters.source) {
      conditions.push('source = ?');
      params.push(filters.source);
    }
    if (filters.dateFrom) {
      conditions.push('date_observed >= ?');
      params.push(filters.dateFrom);
    }
    if (filters.dateTo) {
      conditions.push('date_observed <= ?');
      params.push(filters.dateTo);
    }

    if (conditions.length > 0) {
      sql += ' WHERE ' + conditions.join(' AND ');
    }

    sql += ' ORDER BY date_observed DESC LIMIT ?';
    params.push(filters.limit || 500);

    return this.db.prepare(sql).all(...params);
  }

  updateSighting(id, data) {
    const fields = Object.keys(data).filter(k => k !== 'id');
    if (fields.length === 0) return this.getSighting(id);

    const sets = fields.map(f => `${f} = ?`).join(', ');
    const values = fields.map(f => f === 'tags' ? JSON.stringify(data[f]) : data[f]);
    values.push(id);

    this.db.prepare(`UPDATE sightings SET ${sets}, updated_at = datetime('now') WHERE id = ?`).run(...values);
    return this.getSighting(id);
  }

  deleteSighting(id) {
    return this.db.prepare('DELETE FROM sightings WHERE id = ?').run(id);
  }

  searchSightings(query) {
    return this.db.prepare(`
      SELECT s.* FROM sightings s
      JOIN sightings_fts fts ON s.rowid = fts.rowid
      WHERE sightings_fts MATCH ?
      ORDER BY rank LIMIT 100
    `).all(query);
  }

  // ── MEDIA CRUD ──
  createMedia(data) {
    const stmt = this.db.prepare(`
      INSERT INTO media (id, sighting_id, file_name, file_path, file_size_bytes,
        mime_type, media_type, width, height, duration_seconds, frame_count, fps,
        codec, hash_sha256, is_reference, thumbnail_path, metadata_json, imported_at)
      VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    `);
    stmt.run(data.id, data.sighting_id, data.file_name, data.file_path,
      data.file_size_bytes, data.mime_type, data.media_type, data.width,
      data.height, data.duration_seconds, data.frame_count, data.fps,
      data.codec, data.hash_sha256, data.is_reference || 0,
      data.thumbnail_path, data.metadata_json, data.imported_at);
    return this.getMedia(data.id);
  }

  getMedia(id) {
    return this.db.prepare('SELECT * FROM media WHERE id = ?').get(id);
  }

  listMedia(sightingId) {
    if (sightingId) {
      return this.db.prepare('SELECT * FROM media WHERE sighting_id = ? ORDER BY imported_at DESC').all(sightingId);
    }
    return this.db.prepare('SELECT * FROM media ORDER BY imported_at DESC LIMIT 200').all();
  }

  deleteMedia(id) {
    return this.db.prepare('DELETE FROM media WHERE id = ?').run(id);
  }

  // ── ANALYSES CRUD ──
  listAnalyses(mediaId) {
    if (mediaId) {
      return this.db.prepare('SELECT * FROM analyses WHERE media_id = ? ORDER BY created_at DESC').all(mediaId);
    }
    return this.db.prepare('SELECT * FROM analyses ORDER BY created_at DESC LIMIT 100').all();
  }

  getAnalysis(id) {
    return this.db.prepare('SELECT * FROM analyses WHERE id = ?').get(id);
  }

  updateAnalysis(id, data) {
    const fields = Object.keys(data).filter(k => k !== 'id');
    if (fields.length === 0) return;
    const sets = fields.map(f => `${f} = ?`).join(', ');
    const values = fields.map(f => data[f]);
    values.push(id);
    this.db.prepare(`UPDATE analyses SET ${sets} WHERE id = ?`).run(...values);
  }

  // ── SETTINGS ──
  getSetting(key) {
    const row = this.db.prepare('SELECT value FROM settings WHERE key = ?').get(key);
    return row ? row.value : null;
  }

  setSetting(key, value) {
    this.db.prepare(
      "INSERT OR REPLACE INTO settings (key, value, updated_at) VALUES (?, ?, datetime('now'))"
    ).run(key, value);
  }

  getAllSettings() {
    return this.db.prepare('SELECT key, value FROM settings').all()
      .reduce((acc, row) => { acc[row.key] = row.value; return acc; }, {});
  }

  // ── PROJECTS ──
  listProjects() {
    return this.db.prepare('SELECT * FROM projects ORDER BY updated_at DESC').all();
  }

  createProject(data) {
    const id = crypto.randomUUID();
    this.db.prepare('INSERT INTO projects (id, name, description) VALUES (?, ?, ?)').run(id, data.name, data.description);
    return this.db.prepare('SELECT * FROM projects WHERE id = ?').get(id);
  }

  addSightingToProject(projectId, sightingId) {
    this.db.prepare('INSERT OR IGNORE INTO project_sightings (project_id, sighting_id) VALUES (?, ?)').run(projectId, sightingId);
  }

  // ── STATS ──
  getStats() {
    return {
      sightings: this.db.prepare('SELECT COUNT(*) as count FROM sightings').get().count,
      media: this.db.prepare('SELECT COUNT(*) as count FROM media').get().count,
      analyses: this.db.prepare('SELECT COUNT(*) as count FROM analyses').get().count,
      projects: this.db.prepare('SELECT COUNT(*) as count FROM projects').get().count,
      feeds: this.db.prepare('SELECT COUNT(*) as count FROM data_feeds').get().count,
    };
  }

  close() {
    if (this.db) {
      this.db.close();
      this.db = null;
    }
  }
}

module.exports = { DatabaseManager };
