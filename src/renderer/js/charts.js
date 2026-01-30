// ═══════════════════════════════════════════════════════════
//  AEGIS CHARTS — ECharts Integration with Dark Glow Theme
// ═══════════════════════════════════════════════════════════

class AegisCharts {
  constructor() {
    this._instances = new Map();
    this._theme = this._buildTheme();

    // Register custom theme
    if (typeof echarts !== 'undefined') {
      echarts.registerTheme('aegis', this._theme);
    }
  }

  _buildTheme() {
    return {
      backgroundColor: 'transparent',
      textStyle: {
        fontFamily: 'Share Tech Mono, monospace',
        fontSize: 10,
        color: '#94a3b8',
      },
      title: {
        textStyle: {
          fontFamily: 'Orbitron, sans-serif',
          fontSize: 11,
          fontWeight: 600,
          color: '#00f0ff',
        },
      },
      color: ['#00f0ff', '#00ff88', '#f5a623', '#ff3333', '#a855f7', '#00a8b3'],
      grid: {
        left: '8%',
        right: '4%',
        top: '15%',
        bottom: '12%',
        containLabel: true,
      },
      categoryAxis: {
        axisLine: { lineStyle: { color: 'rgba(0,240,255,0.1)' } },
        axisTick: { lineStyle: { color: 'rgba(0,240,255,0.1)' } },
        splitLine: { lineStyle: { color: 'rgba(0,240,255,0.04)' } },
        axisLabel: { color: '#475569', fontSize: 9 },
      },
      valueAxis: {
        axisLine: { lineStyle: { color: 'rgba(0,240,255,0.1)' } },
        splitLine: { lineStyle: { color: 'rgba(0,240,255,0.04)' } },
        axisLabel: { color: '#475569', fontSize: 9 },
      },
      tooltip: {
        backgroundColor: 'rgba(13,19,33,0.95)',
        borderColor: 'rgba(0,240,255,0.2)',
        borderWidth: 1,
        textStyle: {
          fontFamily: 'Share Tech Mono, monospace',
          fontSize: 10,
          color: '#e2e8f0',
        },
        extraCssText: 'box-shadow: 0 0 20px rgba(0,240,255,0.1);',
      },
      legend: {
        textStyle: { color: '#64748b', fontSize: 9 },
      },
    };
  }

  // ── Chart Factory ──
  create(containerId, options = {}) {
    if (typeof echarts === 'undefined') {
      console.warn('[Charts] ECharts not loaded');
      return null;
    }

    const container = document.getElementById(containerId);
    if (!container) return null;

    // Dispose existing instance
    this.dispose(containerId);

    const chart = echarts.init(container, 'aegis', { renderer: 'canvas' });
    chart.setOption(options);
    this._instances.set(containerId, chart);

    // Auto-resize
    const resizeObserver = new ResizeObserver(() => chart.resize());
    resizeObserver.observe(container);

    return chart;
  }

  update(containerId, options) {
    const chart = this._instances.get(containerId);
    if (chart) chart.setOption(options, false);
  }

  dispose(containerId) {
    const chart = this._instances.get(containerId);
    if (chart) {
      chart.dispose();
      this._instances.delete(containerId);
    }
  }

  disposeAll() {
    for (const [id] of this._instances) {
      this.dispose(id);
    }
  }

  // ── Pre-built Chart Types ──

  /**
   * Sightings timeline — bar chart over time
   */
  sightingsTimeline(containerId, data) {
    const dates = data.map((d) => d.date);
    const counts = data.map((d) => d.count);

    return this.create(containerId, {
      title: { text: 'SIGHTINGS TIMELINE', left: 'center' },
      tooltip: { trigger: 'axis' },
      xAxis: { type: 'category', data: dates },
      yAxis: { type: 'value', minInterval: 1 },
      series: [{
        type: 'bar',
        data: counts,
        itemStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: '#00f0ff' },
            { offset: 1, color: 'rgba(0,240,255,0.2)' },
          ]),
          borderRadius: [2, 2, 0, 0],
        },
        emphasis: {
          itemStyle: {
            shadowBlur: 10,
            shadowColor: 'rgba(0,240,255,0.3)',
          },
        },
      }],
    });
  }

  /**
   * Classification pie/donut chart
   */
  classificationDonut(containerId, data) {
    return this.create(containerId, {
      title: { text: 'CLASSIFICATION', left: 'center' },
      tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
      series: [{
        type: 'pie',
        radius: ['40%', '70%'],
        center: ['50%', '55%'],
        data: data.map((d) => ({
          name: d.name,
          value: d.value,
          itemStyle: d.color ? { color: d.color } : undefined,
        })),
        label: {
          color: '#94a3b8',
          fontSize: 9,
          fontFamily: 'Share Tech Mono',
        },
        emphasis: {
          label: { fontSize: 11, fontWeight: 'bold' },
          itemStyle: { shadowBlur: 10, shadowColor: 'rgba(0,0,0,0.5)' },
        },
      }],
    });
  }

  /**
   * Analysis gauge — anomaly score
   */
  anomalyGauge(containerId, score, label = 'ANOMALY SCORE') {
    const color = score > 0.7 ? '#ff3333' : score > 0.4 ? '#f5a623' : '#00ff88';

    return this.create(containerId, {
      series: [{
        type: 'gauge',
        startAngle: 210,
        endAngle: -30,
        min: 0,
        max: 1,
        radius: '85%',
        center: ['50%', '55%'],
        progress: {
          show: true,
          width: 8,
          itemStyle: {
            color,
            shadowBlur: 10,
            shadowColor: color,
          },
        },
        axisLine: {
          lineStyle: { width: 8, color: [[1, 'rgba(0,240,255,0.06)']] },
        },
        axisTick: { show: false },
        splitLine: { show: false },
        axisLabel: { show: false },
        pointer: { show: false },
        title: {
          show: true,
          offsetCenter: [0, '30%'],
          fontSize: 9,
          color: '#475569',
          fontFamily: 'Rajdhani',
        },
        detail: {
          valueAnimation: true,
          offsetCenter: [0, '-5%'],
          fontSize: 24,
          fontFamily: 'Orbitron',
          fontWeight: 700,
          color,
          formatter: (v) => (v * 100).toFixed(0) + '%',
        },
        data: [{ value: score, name: label }],
      }],
    });
  }

  /**
   * Feed activity sparkline
   */
  feedSparkline(containerId, data, color = '#00f0ff') {
    return this.create(containerId, {
      grid: { left: 0, right: 0, top: 0, bottom: 0 },
      xAxis: { type: 'category', show: false, data: data.map((_, i) => i) },
      yAxis: { type: 'value', show: false },
      series: [{
        type: 'line',
        data,
        smooth: true,
        symbol: 'none',
        lineStyle: { width: 1.5, color },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: color.replace(')', ',0.3)').replace('rgb', 'rgba') },
            { offset: 1, color: 'transparent' },
          ]),
        },
      }],
    });
  }

  /**
   * Heatmap — sighting density
   */
  sightingHeatmap(containerId, data) {
    return this.create(containerId, {
      title: { text: 'ACTIVITY HEATMAP', left: 'center' },
      tooltip: { position: 'top' },
      xAxis: { type: 'category', data: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'] },
      yAxis: { type: 'category', data: Array.from({ length: 24 }, (_, i) => `${String(i).padStart(2, '0')}:00`) },
      visualMap: {
        min: 0,
        max: Math.max(...data.map((d) => d[2]), 1),
        inRange: {
          color: ['rgba(0,240,255,0.05)', 'rgba(0,240,255,0.2)', '#00f0ff', '#00ff88', '#f5a623', '#ff3333'],
        },
        textStyle: { color: '#475569', fontSize: 9 },
        right: '2%',
        top: '15%',
        bottom: '15%',
      },
      series: [{
        type: 'heatmap',
        data,
        label: { show: false },
        emphasis: {
          itemStyle: { shadowBlur: 10, shadowColor: 'rgba(0,240,255,0.3)' },
        },
      }],
    });
  }
}

window.AegisCharts = AegisCharts;
