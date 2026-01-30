// ═══════════════════════════════════════════════════════════
//  AEGIS PANEL MANAGER — Resizable Split Panel System
//  Bloomberg Terminal-style panel layout without bundler deps
// ═══════════════════════════════════════════════════════════

class PanelManager {
  constructor() {
    this._panels = new Map();
    this._resizers = [];
    this._init();
  }

  _init() {
    this._setupResizers();
    this._setupPanelHeaders();
    console.log('[Panels] Manager initialized');
  }

  // ── Resizable Borders ──
  _setupResizers() {
    // Sidebar ↔ Workspace resize
    this._addResizer({
      id: 'sidebar-resize',
      orientation: 'vertical',
      target: '.aegis-shell',
      property: 'grid-template-columns',
      index: 0,
      min: 160,
      max: 400,
      initial: 220,
      siblings: [null, '1fr', null],
    });

    // Workspace ↔ Detail panel resize
    this._addResizer({
      id: 'detail-resize',
      orientation: 'vertical',
      target: '.aegis-shell',
      property: 'grid-template-columns',
      index: 2,
      min: 200,
      max: 500,
      initial: 300,
      siblings: [null, '1fr', null],
    });

    // Workspace ↔ Timeline resize
    this._addResizer({
      id: 'timeline-resize',
      orientation: 'horizontal',
      target: '.aegis-shell',
      property: 'grid-template-rows',
      index: 2,
      min: 40,
      max: 200,
      initial: 60,
      siblings: ['40px', '1fr', null, '36px', '32px'],
    });
  }

  _addResizer({ id, orientation, target, property, index, min, max, initial, siblings }) {
    const shell = document.querySelector(target);
    if (!shell) return;

    const resizer = document.createElement('div');
    resizer.className = `panel-resizer panel-resizer--${orientation}`;
    resizer.dataset.resizerId = id;

    // Position resizer based on orientation
    if (orientation === 'vertical') {
      resizer.style.cssText = `
        position: absolute;
        width: 4px;
        cursor: col-resize;
        z-index: 50;
        top: 40px;
        bottom: 0;
      `;
    } else {
      resizer.style.cssText = `
        position: absolute;
        height: 4px;
        cursor: row-resize;
        z-index: 50;
        left: 0;
        right: 0;
      `;
    }

    // Hover effect
    resizer.addEventListener('mouseenter', () => {
      resizer.style.background = 'var(--cyan-30)';
    });
    resizer.addEventListener('mouseleave', () => {
      if (!resizer._dragging) resizer.style.background = 'transparent';
    });

    shell.style.position = 'relative';
    shell.appendChild(resizer);

    let startPos = 0;
    let startSize = initial;

    const onMouseDown = (e) => {
      e.preventDefault();
      resizer._dragging = true;
      resizer.style.background = 'var(--cyan-30)';
      startPos = orientation === 'vertical' ? e.clientX : e.clientY;

      // Get current size
      const computed = getComputedStyle(shell);
      const values = computed.getPropertyValue(property).split(/\s+/);
      startSize = parseFloat(values[index]) || initial;

      const onMouseMove = (e) => {
        const delta = (orientation === 'vertical' ? e.clientX : e.clientY) - startPos;
        const adjustedDelta = id === 'detail-resize' ? -delta : delta;
        const newSize = Math.min(max, Math.max(min, startSize + adjustedDelta));

        const newValues = [...siblings];
        newValues[index] = `${newSize}px`;

        // Fill in current values for non-null positions
        for (let i = 0; i < newValues.length; i++) {
          if (newValues[i] === null) {
            newValues[i] = values[i] || (property.includes('columns') ? '1fr' : 'auto');
          }
        }

        shell.style[property] = newValues.join(' ');
      };

      const onMouseUp = () => {
        resizer._dragging = false;
        resizer.style.background = 'transparent';
        document.removeEventListener('mousemove', onMouseMove);
        document.removeEventListener('mouseup', onMouseUp);
      };

      document.addEventListener('mousemove', onMouseMove);
      document.addEventListener('mouseup', onMouseUp);
    };

    resizer.addEventListener('mousedown', onMouseDown);
    this._resizers.push({ id, element: resizer });

    // Position the resizer initially
    this._positionResizer(resizer, id, shell, orientation, initial);
  }

  _positionResizer(resizer, id, shell, orientation, initial) {
    if (id === 'sidebar-resize') {
      resizer.style.left = `${initial}px`;
    } else if (id === 'detail-resize') {
      resizer.style.right = `300px`;
    } else if (id === 'timeline-resize') {
      // Position relative to timeline area
    }

    // Update position on resize
    const observer = new ResizeObserver(() => {
      if (id === 'sidebar-resize') {
        const sidebar = document.querySelector('.sidebar');
        if (sidebar) resizer.style.left = `${sidebar.offsetWidth}px`;
      } else if (id === 'detail-resize') {
        const detail = document.querySelector('.detail-panel');
        if (detail) resizer.style.right = `${detail.offsetWidth}px`;
      }
    });
    observer.observe(shell);
  }

  // ── Collapsible Panel Headers ──
  _setupPanelHeaders() {
    document.querySelectorAll('.panel-header').forEach((header) => {
      const panel = header.closest('.panel, .sidebar, .detail-panel, .timeline-bar');
      if (!panel) return;

      // Double-click to collapse
      header.addEventListener('dblclick', () => {
        const isCollapsed = panel.classList.toggle('panel--collapsed');
        if (isCollapsed) {
          panel.dataset.prevHeight = panel.style.height || '';
          panel.style.overflow = 'hidden';
        } else {
          panel.style.height = panel.dataset.prevHeight || '';
          panel.style.overflow = '';
        }
      });

      header.style.cursor = 'pointer';
    });
  }

  // ── Panel Registration ──
  registerPanel(id, options = {}) {
    this._panels.set(id, {
      id,
      title: options.title || id,
      element: options.element || document.getElementById(id),
      visible: true,
      ...options,
    });
  }

  togglePanel(id) {
    const panel = this._panels.get(id);
    if (!panel?.element) return;

    panel.visible = !panel.visible;
    panel.element.style.display = panel.visible ? '' : 'none';
  }

  showPanel(id) {
    const panel = this._panels.get(id);
    if (panel?.element) {
      panel.visible = true;
      panel.element.style.display = '';
    }
  }

  hidePanel(id) {
    const panel = this._panels.get(id);
    if (panel?.element) {
      panel.visible = false;
      panel.element.style.display = 'none';
    }
  }
}

window.PanelManager = PanelManager;
