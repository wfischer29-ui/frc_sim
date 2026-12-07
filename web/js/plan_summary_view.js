// The "Plan" block in the Charts & data window: path lengths and collision warnings.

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
    box.append(line(`Path ${path.number}${path.cycle ? ' (loop)' : ''}`, `${length(path.cycle ? path.length_m / path.cycle.repeat : path.length_m)}${path.cycle ? ' per lap' : ''} · ${path.points} points · ${path.stops} stops`));
    if (path.time_s != null) {
      const delay = path.zone_delay_s ? ` (incl. ${path.zone_delay_s.toFixed(1)} s defense delay)` : '';
      box.append(line(`⏱ ${path.time_s.toFixed(2)} s${delay}`, `top ${speed(path.peak_m_s)}`, 'time'));
    }
    if (path.cycle) {
      const laps = path.cycle.laps;
      const first = laps[0].time_s;
      const later = laps.length > 1 ? laps[1].time_s : null;
      const rest = later != null && Math.abs(later - first) > 0.005 ? ` · next laps ${later.toFixed(2)} s each` : '';
      box.append(line(`🔁 ${laps.length} lap${laps.length > 1 ? 's' : ''}: lap 1 ${first.toFixed(2)} s${rest}`, null, 'time'));
    }
    if (!path.collisions.length) box.append(line('✓ Robot fits along the whole path', null, 'ok'));
    for (const hit of path.collisions) box.append(line(collisionText(hit), null, 'hit'));
  }
  if (summary.zones) box.append(line(`${summary.zones} defense zone${summary.zones > 1 ? 's' : ''}`));
  el.replaceChildren(box);
}

function collisionText(hit) {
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
