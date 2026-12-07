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
    box.append(line(`Path ${path.number}`, `${length(path.length_m)} · ${path.points} points · ${path.stops} stops`));
    if (path.time_s != null) {
      const delay = path.zone_delay_s ? ` (incl. ${path.zone_delay_s.toFixed(1)} s defense delay)` : '';
      box.append(line(`⏱ ${path.time_s.toFixed(2)} s${delay}`, `top ${speed(path.peak_m_s)}`, 'time'));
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
