// Charts in the Charts & data window. Each metric of kind "chart" (sim/metrics/) names which
// sample fields to plot ({x, y, lines}), so a new chart metric needs no change here.
// The gold marker follows the Play bar; click or drag on a chart to move the robot there.

import { units } from './units.js';
import { cssColor } from './theme.js';

const HEIGHT = 130; // css px per chart
const PAD = { left: 38, right: 10, top: 8, bottom: 20 };
const LAP_ROW = 14; // extra room above the plot for the lap names of a loop
const COLORS = { speed_chart: '#4fa3ff', voltage_chart: '#3ecf8e' };
// Reference lines and the Play marker follow the color mode (CSS variables, read at draw time).
const LINE_VARS = { bad: '--bad', warn: '--warn' };

export class ChartsView {
  // el: container. onSeek(t): called when the user clicks or drags on a chart (time in s).
  constructor(el, onSeek) {
    this.el = el;
    this.onSeek = onSeek;
    this.charts = [];
    this.samples = [];
    this.laps = [];
    this.time = 0;
    new ResizeObserver(() => this.draw()).observe(el);
    this.update(null);
  }

  // analysis: one path's server analysis (samples + metrics); title: e.g. "Path 2" or ''.
  update(analysis, title = '') {
    this.samples = analysis?.samples ?? [];
    this.laps = lapSpans(analysis?.cycle);
    this.autoEnd = analysis?.auto?.fits === false ? analysis.auto.length_s : null;
    const specs = (analysis?.metrics ?? []).filter((m) => m.kind === 'chart' && m.x && m.y && this.samples.length > 1);
    if (!specs.length) {
      this.charts = [];
      const empty = Object.assign(document.createElement('p'), { className: 'chart-empty' });
      empty.textContent = 'Draw a path to see its speed and battery charts here.';
      this.el.replaceChildren(empty);
      return;
    }
    this.charts = specs.map((metric) => this.build(metric, title));
    this.el.replaceChildren(...this.charts.map((c) => c.box));
    this.draw();
  }

  // Move the marker (called by the Play bar on every frame while playing).
  setTime(t) {
    this.time = t;
    for (const chart of this.charts) this.drawChart(chart);
  }

  build(metric, title) {
    const box = Object.assign(document.createElement('div'), { className: 'chart' });
    box.title = `${metric.help} Click or drag to move the robot to that moment.`;
    const head = Object.assign(document.createElement('div'), { className: 'chart-head' });
    const name = Object.assign(document.createElement('span'), { className: 'chart-title', textContent: `${metric.label}${title ? ` · ${title}` : ''}` });
    const readout = Object.assign(document.createElement('span'), { className: 'chart-readout' });
    head.append(name, readout);
    const canvas = document.createElement('canvas');
    canvas.style.height = `${HEIGHT}px`;
    box.append(head, canvas);
    if (metric.note) box.append(Object.assign(document.createElement('p'), { className: 'chart-note', textContent: metric.note }));
    const chart = { metric, box, canvas, readout };
    const seekAt = (e) => {
      const r = canvas.getBoundingClientRect();
      const t = chart.scale?.xInv(e.clientX - r.left);
      if (t != null) this.onSeek(Math.max(0, Math.min(t, this.samples.at(-1).t)));
    };
    canvas.addEventListener('pointerdown', (e) => {
      try { canvas.setPointerCapture(e.pointerId); } catch { /* synthetic events have no real pointer */ }
      seekAt(e);
    });
    canvas.addEventListener('pointermove', (e) => { if (canvas.hasPointerCapture(e.pointerId)) seekAt(e); });
    return chart;
  }

  draw() {
    for (const chart of this.charts) this.drawChart(chart);
  }

  // Display conversion: speeds follow the Imperial/Metric toggle; other units are shown as they come.
  convert(metric) {
    if (metric.unit === 'm/s') {
      const u = units().speed;
      return { f: u.fromMs, unit: u.unit, digits: 1 };
    }
    return { f: (v) => v, unit: metric.unit, digits: 2 };
  }

  drawChart(chart) {
    const { canvas, metric } = chart;
    const width = canvas.clientWidth;
    if (!width) return;
    const dpr = window.devicePixelRatio || 1;
    if (canvas.width !== Math.round(width * dpr) || canvas.height !== Math.round(HEIGHT * dpr)) {
      canvas.width = Math.round(width * dpr);
      canvas.height = Math.round(HEIGHT * dpr);
    }
    const ctx = canvas.getContext('2d');
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, width, HEIGHT);

    const { x: xKey, y: yKey, lines = [] } = metric;
    const { f, unit, digits } = this.convert(metric);
    const pts = this.samples.filter((s) => Number.isFinite(s[xKey]) && Number.isFinite(s[yKey])).map((s) => [s[xKey], f(s[yKey])]);
    if (pts.length < 2) return;
    const refs = lines.map((l) => ({ ...l, y: f(l.value) }));

    // Ranges: speed starts at 0; other charts fit the data and their reference lines.
    const xMax = pts.at(-1)[0] || 1;
    const ys = pts.map((p) => p[1]).concat(refs.map((r) => r.y));
    let yMin = metric.unit === 'm/s' ? 0 : Math.min(...ys);
    let yMax = Math.max(...ys);
    if (yMax - yMin < 1e-6) { yMin -= 1; yMax += 1; }
    const yPad = (yMax - yMin) * 0.08;
    if (metric.unit !== 'm/s') yMin -= yPad;
    yMax += yPad;

    const laps = xKey === 't' ? this.laps : [];
    const top = PAD.top + (laps.length ? LAP_ROW : 0);
    const plotW = width - PAD.left - PAD.right;
    const plotH = HEIGHT - top - PAD.bottom;
    const sx = (x) => PAD.left + (x / xMax) * plotW;
    const sy = (y) => top + (1 - (y - yMin) / (yMax - yMin)) * plotH;
    chart.scale = { xInv: (px) => ((px - PAD.left) / plotW) * xMax };

    // Grid and axis labels.
    ctx.font = '10px -apple-system, BlinkMacSystemFont, sans-serif';
    ctx.lineWidth = 1;
    const muted = cssColor('--muted') || '#9aa4b2';
    ctx.fillStyle = muted;
    ctx.strokeStyle = 'rgba(154, 164, 178, 0.15)';
    ctx.textAlign = 'right';
    ctx.textBaseline = 'middle';
    for (const y of ticks(yMin, yMax, 5)) {
      line(ctx, PAD.left, sy(y), width - PAD.right, sy(y));
      ctx.fillText(fmt(y), PAD.left - 4, sy(y));
    }
    ctx.textAlign = 'center';
    ctx.textBaseline = 'top';
    for (const x of ticks(0, xMax, 6)) ctx.fillText(`${fmt(x)} s`, sx(x), HEIGHT - PAD.bottom + 4);
    ctx.save();
    ctx.translate(9, top + plotH / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.textBaseline = 'middle';
    ctx.fillText(unit, 0, 0);
    ctx.restore();

    // Loops: a line where each lap (and the drive after the loop) starts, its name above the plot.
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.strokeStyle = cssColor('--border') || muted;
    laps.forEach((lap, i) => {
      if (i) line(ctx, sx(lap.start), PAD.top, sx(lap.start), top + plotH);
      const room = sx(lap.end) - sx(lap.start) - 4;
      const label = [lap.label, lap.short].find((text) => ctx.measureText(text).width <= room);
      if (label) ctx.fillText(label, (sx(lap.start) + sx(lap.end)) / 2, PAD.top + LAP_ROW / 2 - 2);
    });

    // Reference lines (top speed, brownout...).
    ctx.setLineDash([4, 3]);
    ctx.textAlign = 'right';
    for (const r of refs) {
      const color = LINE_VARS[r.level] ? cssColor(LINE_VARS[r.level]) : muted;
      ctx.strokeStyle = color;
      ctx.fillStyle = color;
      line(ctx, PAD.left, sy(r.y), width - PAD.right, sy(r.y));
      ctx.textBaseline = sy(r.y) - top < 12 ? 'top' : 'bottom';
      ctx.fillText(`${r.label} ${r.y.toFixed(digits)} ${unit}`, width - PAD.right - 4, sy(r.y) + (ctx.textBaseline === 'top' ? 2 : -2));
    }
    ctx.setLineDash([]);

    // Auto: what comes after the buzzer is shaded.
    if (xKey === 't' && this.autoEnd != null && this.autoEnd < xMax) {
      const x = sx(this.autoEnd);
      ctx.save();
      ctx.fillStyle = cssColor('--overlay');
      ctx.fillRect(x, top, width - PAD.right - x, plotH);
      ctx.strokeStyle = ctx.fillStyle = cssColor('--bad');
      line(ctx, x, top, x, top + plotH);
      const right = width - PAD.right - x > 60;
      ctx.textAlign = right ? 'left' : 'right';
      ctx.textBaseline = 'middle'; // halfway up: the top and bottom have the reference lines' names
      ctx.fillText('auto ends', x + (right ? 4 : -4), top + plotH / 2);
      ctx.restore();
    }

    // The data line.
    ctx.strokeStyle = COLORS[metric.id] ?? cssColor('--text');
    ctx.lineWidth = 1.75;
    ctx.beginPath();
    pts.forEach(([x, y], i) => (i ? ctx.lineTo(sx(x), sy(y)) : ctx.moveTo(sx(x), sy(y))));
    ctx.stroke();

    // Marker at the Play bar's time.
    const t = Math.max(0, Math.min(this.time, xMax));
    const y = valueAt(pts, t);
    const marker = cssColor('--accent') || '#f2b632';
    ctx.strokeStyle = marker;
    ctx.lineWidth = 1;
    line(ctx, sx(t), top, sx(t), top + plotH);
    ctx.fillStyle = marker;
    ctx.beginPath();
    ctx.arc(sx(t), sy(y), 3.5, 0, Math.PI * 2);
    ctx.fill();
    chart.readout.textContent = `${y.toFixed(digits)} ${unit} at ${t.toFixed(2)} s`;
  }
}

function line(ctx, x0, y0, x1, y1) {
  ctx.beginPath();
  ctx.moveTo(x0, y0);
  ctx.lineTo(x1, y1);
  ctx.stroke();
}

// Time spans to mark for a loop (the server's `cycle` summary): each lap, then the drive after it.
// Nothing to tell apart (no loop, or a single lap and no drive after it) = no marks.
export function lapSpans(cycle) {
  if (!cycle) return [];
  const spans = cycle.laps.map((l) => ({ start: l.t_start, end: l.t_end, label: `Lap ${l.lap}`, short: String(l.lap) }));
  if (cycle.exit) spans.push({ start: cycle.exit.t_start, end: cycle.exit.t_end, label: 'After loop', short: '➜' });
  return spans.length > 1 ? spans : [];
}

// Linear interpolation of y at x (points sorted by x).
export function valueAt(pts, x) {
  let lo = 0;
  let hi = pts.length - 1;
  if (x <= pts[0][0]) return pts[0][1];
  if (x >= pts[hi][0]) return pts[hi][1];
  while (hi - lo > 1) {
    const mid = (lo + hi) >> 1;
    if (pts[mid][0] <= x) lo = mid;
    else hi = mid;
  }
  const [x0, y0] = pts[lo];
  const [x1, y1] = pts[hi];
  return x1 > x0 ? y0 + ((y1 - y0) * (x - x0)) / (x1 - x0) : y0;
}

// "Nice" tick values (steps of 1, 2 or 5 × 10^n) inside [lo, hi].
export function ticks(lo, hi, count) {
  const raw = (hi - lo) / count;
  const mag = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 5, 10].map((m) => m * mag).find((s) => s >= raw);
  const out = [];
  for (let v = Math.ceil(lo / step) * step; v <= hi + step * 1e-9; v += step) out.push(Number(v.toPrecision(12)));
  return out;
}

function fmt(v) {
  return Math.abs(v) >= 10 || Number.isInteger(v) ? String(Math.round(v * 10) / 10) : v.toFixed(1);
}
