// ═══════════════════════════════════════════════════════════
//  AEGIS VIDEO FORENSICS LAB
//  Frame-by-frame analysis, metadata extraction, filters
// ═══════════════════════════════════════════════════════════

class VideoForensicsLab {
  constructor() {
    this.videoEl = null;
    this.canvasEl = null;
    this.ctx = null;
    this.currentMedia = null;
    this.frames = [];
    this.currentFrame = 0;
    this.isPlaying = false;
    this.playbackRate = 1.0;
    this.filters = {
      brightness: 100,
      contrast: 100,
      saturation: 100,
      invert: false,
      grayscale: false,
      edgeDetect: false,
    };
    this._analysisResults = {};
  }

  // ── Initialize with a workspace container ──
  init(containerId) {
    const container = document.getElementById(containerId);
    if (!container) return;

    container.innerHTML = this._buildUI();
    this.videoEl = container.querySelector('#forensics-video');
    this.canvasEl = container.querySelector('#forensics-canvas');
    this.ctx = this.canvasEl?.getContext('2d');

    this._bindControls(container);
    this._bindFilters(container);
    console.log('[Forensics] Lab initialized');
  }

  _buildUI() {
    return `
      <div class="forensics-lab">
        <div class="forensics-lab__viewport">
          <video id="forensics-video" crossorigin="anonymous" preload="auto" style="display:none;"></video>
          <canvas id="forensics-canvas" class="forensics-lab__canvas"></canvas>
          <div class="forensics-lab__overlay" id="forensics-overlay">
            <div class="label" style="color:var(--cyan);">NO MEDIA LOADED</div>
            <div style="font-size:10px;color:var(--text-muted);margin-top:4px;">
              Select a sighting with media to begin analysis
            </div>
          </div>
        </div>

        <div class="forensics-lab__controls">
          <div class="forensics-lab__transport">
            <button class="action-btn" id="btn-prev-frame" title="Previous Frame">&#9664;&#9664;</button>
            <button class="action-btn action-btn--primary" id="btn-play-pause" title="Play/Pause">&#9654;</button>
            <button class="action-btn" id="btn-next-frame" title="Next Frame">&#9654;&#9654;</button>
            <select id="playback-speed" class="settings-input settings-input--small" style="width:60px;">
              <option value="0.1">0.1x</option>
              <option value="0.25">0.25x</option>
              <option value="0.5">0.5x</option>
              <option value="1" selected>1x</option>
              <option value="2">2x</option>
            </select>
            <span class="data-value" id="frame-counter" style="margin-left:auto;">0 / 0</span>
          </div>

          <div class="forensics-lab__timeline">
            <input type="range" id="frame-scrubber" min="0" max="100" value="0"
              style="width:100%;accent-color:var(--cyan);">
            <div class="forensics-lab__timecodes">
              <span class="data-value" id="timecode-current">00:00:00.000</span>
              <span class="data-value" id="timecode-duration">00:00:00.000</span>
            </div>
          </div>
        </div>

        <div class="forensics-lab__sidebar">
          <div class="panel-header">
            <div class="panel-header__indicator"></div>
            <span class="panel-header__title">FILTERS</span>
          </div>
          <div style="padding:var(--space-sm);">
            <div class="forensics-filter">
              <label class="label">BRIGHTNESS</label>
              <input type="range" id="filter-brightness" min="0" max="300" value="100" data-filter="brightness">
            </div>
            <div class="forensics-filter">
              <label class="label">CONTRAST</label>
              <input type="range" id="filter-contrast" min="0" max="300" value="100" data-filter="contrast">
            </div>
            <div class="forensics-filter">
              <label class="label">SATURATION</label>
              <input type="range" id="filter-saturation" min="0" max="300" value="100" data-filter="saturation">
            </div>
            <div style="display:flex;gap:8px;margin-top:8px;">
              <button class="layer-toggle" id="filter-invert" data-toggle="invert">INVERT</button>
              <button class="layer-toggle" id="filter-grayscale" data-toggle="grayscale">B&W</button>
              <button class="layer-toggle" id="filter-edge" data-toggle="edgeDetect">EDGE</button>
            </div>
            <button class="action-btn" id="btn-reset-filters" style="margin-top:12px;width:100%;">RESET FILTERS</button>
          </div>

          <div class="panel-header" style="margin-top:8px;">
            <div class="panel-header__indicator"></div>
            <span class="panel-header__title">METADATA</span>
          </div>
          <div class="data-readout" id="media-metadata" style="padding:var(--space-sm);">
            <span class="data-readout__label">FORMAT</span>
            <span class="data-readout__value" id="meta-format">--</span>
            <span class="data-readout__label">RESOLUTION</span>
            <span class="data-readout__value" id="meta-resolution">--</span>
            <span class="data-readout__label">FPS</span>
            <span class="data-readout__value" id="meta-fps">--</span>
            <span class="data-readout__label">DURATION</span>
            <span class="data-readout__value" id="meta-duration">--</span>
            <span class="data-readout__label">SIZE</span>
            <span class="data-readout__value" id="meta-size">--</span>
            <span class="data-readout__label">CODEC</span>
            <span class="data-readout__value" id="meta-codec">--</span>
          </div>

          <div style="padding:var(--space-sm);">
            <button class="action-btn action-btn--primary" id="btn-run-analysis" style="width:100%;">
              RUN ANALYSIS
            </button>
            <button class="action-btn" id="btn-export-frame" style="width:100%;margin-top:4px;">
              EXPORT FRAME
            </button>
          </div>
        </div>
      </div>
    `;
  }

  // ── Load Media ──
  async loadMedia(mediaRecord) {
    if (!this.videoEl || !mediaRecord?.file_path) return;

    this.currentMedia = mediaRecord;
    const overlay = document.getElementById('forensics-overlay');
    if (overlay) overlay.style.display = 'none';

    this.videoEl.src = `file://${mediaRecord.file_path}`;
    await new Promise((resolve) => {
      this.videoEl.onloadedmetadata = resolve;
    });

    // Update metadata display
    this._updateMetadata(mediaRecord);

    // Size canvas
    this.canvasEl.width = this.videoEl.videoWidth;
    this.canvasEl.height = this.videoEl.videoHeight;

    // Update scrubber
    const scrubber = document.getElementById('frame-scrubber');
    if (scrubber) scrubber.max = Math.floor(this.videoEl.duration * 1000);

    this._renderFrame();
    console.log(`[Forensics] Loaded: ${mediaRecord.file_path}`);
  }

  // ── Transport Controls ──
  _bindControls(container) {
    const playPause = container.querySelector('#btn-play-pause');
    playPause?.addEventListener('click', () => this.togglePlayback());

    container.querySelector('#btn-prev-frame')?.addEventListener('click', () => this.stepFrame(-1));
    container.querySelector('#btn-next-frame')?.addEventListener('click', () => this.stepFrame(1));

    const speedSelect = container.querySelector('#playback-speed');
    speedSelect?.addEventListener('change', () => {
      this.playbackRate = parseFloat(speedSelect.value);
      if (this.videoEl) this.videoEl.playbackRate = this.playbackRate;
    });

    const scrubber = container.querySelector('#frame-scrubber');
    scrubber?.addEventListener('input', () => {
      if (this.videoEl) {
        this.videoEl.currentTime = parseInt(scrubber.value) / 1000;
        this._renderFrame();
      }
    });

    container.querySelector('#btn-run-analysis')?.addEventListener('click', () => {
      if (this.currentMedia) {
        bus.emit(EVENTS.ANALYSIS_STARTED, { mediaId: this.currentMedia.id });
      }
    });

    container.querySelector('#btn-export-frame')?.addEventListener('click', () => this.exportCurrentFrame());

    // Frame update loop
    if (this.videoEl) {
      this.videoEl.addEventListener('timeupdate', () => {
        this._updateTimecodes();
        this._renderFrame();
      });
    }

    // Keyboard shortcuts
    document.addEventListener('keydown', (e) => {
      if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') return;

      switch (e.key) {
        case ' ':
          e.preventDefault();
          this.togglePlayback();
          break;
        case 'ArrowLeft':
          this.stepFrame(-1);
          break;
        case 'ArrowRight':
          this.stepFrame(1);
          break;
        case '[':
          this.playbackRate = Math.max(0.1, this.playbackRate - 0.25);
          if (this.videoEl) this.videoEl.playbackRate = this.playbackRate;
          break;
        case ']':
          this.playbackRate = Math.min(4, this.playbackRate + 0.25);
          if (this.videoEl) this.videoEl.playbackRate = this.playbackRate;
          break;
      }
    });
  }

  togglePlayback() {
    if (!this.videoEl) return;

    if (this.videoEl.paused) {
      this.videoEl.play();
      this.isPlaying = true;
      const btn = document.getElementById('btn-play-pause');
      if (btn) btn.innerHTML = '&#10074;&#10074;';
    } else {
      this.videoEl.pause();
      this.isPlaying = false;
      const btn = document.getElementById('btn-play-pause');
      if (btn) btn.innerHTML = '&#9654;';
    }
  }

  stepFrame(direction) {
    if (!this.videoEl) return;
    // Assume ~30fps, step by ~1 frame
    const frameTime = 1 / 30;
    this.videoEl.currentTime = Math.max(0, this.videoEl.currentTime + direction * frameTime);
    this._renderFrame();
  }

  // ── Filter System ──
  _bindFilters(container) {
    container.querySelectorAll('[data-filter]').forEach((slider) => {
      slider.addEventListener('input', () => {
        this.filters[slider.dataset.filter] = parseInt(slider.value);
        this._renderFrame();
      });
    });

    container.querySelectorAll('[data-toggle]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const key = btn.dataset.toggle;
        this.filters[key] = !this.filters[key];
        btn.classList.toggle('layer-toggle--active', this.filters[key]);
        this._renderFrame();
      });
    });

    container.querySelector('#btn-reset-filters')?.addEventListener('click', () => {
      this.filters = { brightness: 100, contrast: 100, saturation: 100, invert: false, grayscale: false, edgeDetect: false };
      container.querySelectorAll('[data-filter]').forEach((s) => { s.value = 100; });
      container.querySelectorAll('[data-toggle]').forEach((b) => { b.classList.remove('layer-toggle--active'); });
      this._renderFrame();
    });
  }

  // ── Frame Rendering with Filters ──
  _renderFrame() {
    if (!this.videoEl || !this.ctx || !this.canvasEl) return;
    if (this.videoEl.readyState < 2) return;

    const { width, height } = this.canvasEl;

    // Build CSS filter string
    let filterStr = '';
    filterStr += `brightness(${this.filters.brightness}%) `;
    filterStr += `contrast(${this.filters.contrast}%) `;
    filterStr += `saturate(${this.filters.saturation}%) `;
    if (this.filters.invert) filterStr += 'invert(1) ';
    if (this.filters.grayscale) filterStr += 'grayscale(1) ';

    this.ctx.filter = filterStr.trim() || 'none';
    this.ctx.drawImage(this.videoEl, 0, 0, width, height);

    // Edge detection (Sobel approximation on canvas)
    if (this.filters.edgeDetect) {
      this._applyEdgeDetection();
    }

    // Update frame counter
    const fps = 30;
    const frame = Math.floor(this.videoEl.currentTime * fps);
    const total = Math.floor(this.videoEl.duration * fps);
    const counter = document.getElementById('frame-counter');
    if (counter) counter.textContent = `${frame} / ${total}`;

    // Update scrubber position
    const scrubber = document.getElementById('frame-scrubber');
    if (scrubber && !this._scrubbing) {
      scrubber.value = Math.floor(this.videoEl.currentTime * 1000);
    }
  }

  _applyEdgeDetection() {
    const { width, height } = this.canvasEl;
    const imageData = this.ctx.getImageData(0, 0, width, height);
    const data = imageData.data;
    const output = new Uint8ClampedArray(data.length);

    for (let y = 1; y < height - 1; y++) {
      for (let x = 1; x < width - 1; x++) {
        const idx = (y * width + x) * 4;

        // Sobel X
        const gx =
          -this._luminance(data, ((y - 1) * width + (x - 1)) * 4) +
           this._luminance(data, ((y - 1) * width + (x + 1)) * 4) +
          -2 * this._luminance(data, (y * width + (x - 1)) * 4) +
           2 * this._luminance(data, (y * width + (x + 1)) * 4) +
          -this._luminance(data, ((y + 1) * width + (x - 1)) * 4) +
           this._luminance(data, ((y + 1) * width + (x + 1)) * 4);

        // Sobel Y
        const gy =
          -this._luminance(data, ((y - 1) * width + (x - 1)) * 4) +
          -2 * this._luminance(data, ((y - 1) * width + x) * 4) +
          -this._luminance(data, ((y - 1) * width + (x + 1)) * 4) +
           this._luminance(data, ((y + 1) * width + (x - 1)) * 4) +
           2 * this._luminance(data, ((y + 1) * width + x) * 4) +
           this._luminance(data, ((y + 1) * width + (x + 1)) * 4);

        const mag = Math.min(255, Math.sqrt(gx * gx + gy * gy));
        // Cyan-tinted edges
        output[idx] = 0;
        output[idx + 1] = mag * 0.94;
        output[idx + 2] = mag;
        output[idx + 3] = 255;
      }
    }

    imageData.data.set(output);
    this.ctx.putImageData(imageData, 0, 0);
  }

  _luminance(data, idx) {
    return 0.299 * data[idx] + 0.587 * data[idx + 1] + 0.114 * data[idx + 2];
  }

  // ── Timecodes ──
  _updateTimecodes() {
    if (!this.videoEl) return;
    const current = document.getElementById('timecode-current');
    const duration = document.getElementById('timecode-duration');
    if (current) current.textContent = this._formatTimecode(this.videoEl.currentTime);
    if (duration) duration.textContent = this._formatTimecode(this.videoEl.duration);
  }

  _formatTimecode(seconds) {
    if (!seconds || !isFinite(seconds)) return '00:00:00.000';
    const h = Math.floor(seconds / 3600);
    const m = Math.floor((seconds % 3600) / 60);
    const s = Math.floor(seconds % 60);
    const ms = Math.floor((seconds % 1) * 1000);
    return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}.${String(ms).padStart(3, '0')}`;
  }

  // ── Metadata Display ──
  _updateMetadata(media) {
    const set = (id, val) => {
      const el = document.getElementById(id);
      if (el) el.textContent = val;
    };

    set('meta-format', media.mime_type || media.format || '--');
    set('meta-resolution', this.videoEl ?
      `${this.videoEl.videoWidth}x${this.videoEl.videoHeight}` : '--');
    set('meta-fps', media.fps || '~30');
    set('meta-duration', this.videoEl ?
      this._formatTimecode(this.videoEl.duration) : '--');
    set('meta-size', media.file_size ?
      `${(media.file_size / (1024 * 1024)).toFixed(1)} MB` : '--');
    set('meta-codec', media.codec || '--');
  }

  // ── Export Current Frame ──
  async exportCurrentFrame() {
    if (!this.canvasEl) return;

    const dataUrl = this.canvasEl.toDataURL('image/png');
    const link = document.createElement('a');
    link.download = `aegis-frame-${Date.now()}.png`;
    link.href = dataUrl;
    link.click();

    bus.emit(EVENTS.ALERT_SHOW, {
      type: 'info',
      title: 'FRAME EXPORTED',
      message: link.download,
    });
  }
}

window.VideoForensicsLab = VideoForensicsLab;
