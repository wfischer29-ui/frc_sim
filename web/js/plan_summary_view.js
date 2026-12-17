// The "Plan" block in the Charts & data window: path lengths, collision warnings and each path's
// metrics. Metrics come from the server (sim/metrics/, one file each) and are shown generically:
// a new metric file needs no change here. Charts (kind "chart") are drawn by the charts view.

import { units } from './units.js';

export function renderPlanSummary(el, summary) {
  const box = document.createElement('div');
  box.className = 'plan-summary';
  const title = document.createElement('h3');
  title.textContent = `Plan "${summary.name}"`;
  box.append(title);
  if (!summary.paths.length) {
    box.append(line('No paths yet. Pick Point to point or Curved and click on the field.'));
  }
  for (const path of summary.paths) {
    const lapLength = path.cycle?.lap_length_m ?? (path.cycle ? path.length_m / path.cycle.repeat : null);
    box.append(line(`Path ${path.number}${path.cycle ? ' (loop)' : ''}`, `${length(path.cycle ? lapLength : path.length_m)}${path.cycle ? ' per lap' : ''} · ${path.points} points · ${path.stops} stops`));
    if (path.time_s != null) {
      const extra = [path.action_time_s && `${path.action_time_s.toFixed(1)} s of actions`, path.zone_delay_s && `${path.zone_delay_s.toFixed(1)} s defense delay`].filter(Boolean);
      const delay = extra.length ? ` (incl. ${extra.join(', ')})` : '';
      box.append(line(`⏱ ${path.time_s.toFixed(2)} s${delay}`, null, 'time'));
    }
    if (path.cycle) {
      const laps = path.cycle.laps;
      const first = laps[0].time_s;
      const later = laps.length > 1 ? laps[1].time_s : null;
      const rest = later != null && Math.abs(later - first) > 0.005 ? ` · next laps ${later.toFixed(2)} s each` : '';
      box.append(line(`🔁 ${laps.length} lap${laps.length > 1 ? 's' : ''}: lap 1 ${first.toFixed(2)} s${rest}`, null, 'time'));
      const after = path.cycle.exit;
      if (after) box.append(line(`➜ then ${after.time_s.toFixed(2)} s after the loop`, length(after.length_m), 'time'));
    }
    if (!path.collisions.length) box.append(line('✓ Robot fits along the whole path', null, 'ok'));
    // In auto, the Auto box above already says so.
    if (!path.auto) for (const hit of path.collisions) box.append(line(collisionText(hit), null, 'hit'));
    // The ⏱ line above already shows the time.
    box.append(metricsBlock((path.metrics ?? []).filter((m) => m.id !== 'path_time' || path.time_s == null)));
  }
  if (summary.zones) box.append(line(`${summary.zones} defense zone${summary.zones > 1 ? 's' : ''}`));
  el.replaceChildren(box);
}

export function collisionText(hit) {
  const where = `${length(hit.s_start)}–${length(hit.s_end)} along the path`;
  if (hit.reason === 'too_tall') {
    return `⚠ Too tall for the ${hit.element} (${height(hit.robot_height_m)} robot, ${height(hit.clearance_m)} clearance), ${where}. Lower Robot height or route around it.`;
  }
  if (hit.reason === 'wall') return `⚠ Robot hits the field wall, ${where}. Move the path away from the wall.`;
  return `⚠ Runs into the ${hit.element}, ${where}. Move the path (turn on Gray areas to see where the robot fits).`;
}

function speed(v) {
  return units().speed.unit === 'm/s' ? `${v.toFixed(2)} m/s` : `${(v * 3.28084).toFixed(1)} ft/s`;
}

function height(m) {
  return units().length.unit === 'cm' ? `${(m * 100).toFixed(1)} cm` : `${(m / 0.0254).toFixed(2)} in`;
}

function length(m) {
  return units().length.unit === 'cm' ? `${m.toFixed(2)} m` : `${(m * 3.28084).toFixed(1)} ft`;
}

function line(left, right = null, cls = '') {
  const row = document.createElement('div');
  row.className = `path-line ${cls}`;
  const a = document.createElement('span');
  a.textContent = left;
  row.append(a);
  if (right) {
    const b = document.createElement('span');
    b.textContent = right;
    row.append(b);
  }
  return row;
}

// ---------- Metrics ----------

// A small link to the group of Robot settings a number depends on (main.js opens it on a click).
export function settingsLink(group) {
  const button = Object.assign(document.createElement('button'), {
    className: 'settings-link', textContent: `${group[0].toUpperCase()}${group.slice(1)} settings`,
    title: 'Open the Robot settings this number depends on',
  });
  button.dataset.settings = group;
  return button;
}

const DIGITS = { s: 2, V: 2, A: 0, Wh: 2, '%': 0 };

function metricValue(metric) {
  const v = metric.value;
  if (typeof v !== 'number') return String(v ?? '—');
  if (metric.unit === 'm/s') return speed(v);
  return `${v.toFixed(DIGITS[metric.unit] ?? 2)}${metric.unit === '%' ? '%' : metric.unit ? ` ${metric.unit}` : ''}`;
}

function metricsBlock(metrics) {
  const box = document.createElement('div');
  box.className = 'metrics';
  for (const m of metrics.filter((x) => x.kind === 'warning')) {
    const row = line(`⚠ ${m.value}`, null, `hit level-${m.level}`);
    row.title = m.help;
    if (m.settings) row.append(settingsLink(m.settings));
    box.append(row);
  }
  const numbers = metrics.filter((x) => x.kind === 'number');
  if (!numbers.length) return box;
  const table = document.createElement('div');
  table.className = 'metric-table';
  for (const m of numbers) {
    const row = document.createElement('div');
    row.className = `metric level-${m.level}`;
    row.title = m.help;
    const name = Object.assign(document.createElement('span'), { className: 'metric-name', textContent: m.label });
    const value = Object.assign(document.createElement('span'), { className: 'metric-value', textContent: metricValue(m) });
    const detail = Object.assign(document.createElement('span'), { className: 'metric-detail', textContent: m.detail ?? '' });
    if (m.settings) detail.append(' ', settingsLink(m.settings));
    row.append(name, value, detail);
    table.append(row);
  }
  box.append(table);
  return box;
}
