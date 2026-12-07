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
    if (!path.collisions.length) box.append(line('✓ Robot fits along the whole path', null, 'ok'));
    for (const hit of path.collisions) {
      box.append(line(`⚠ Hits ${hit.element} from ${length(hit.s_start)} to ${length(hit.s_end)}`, null, 'hit'));
    }
  }
  if (summary.zones) box.append(line(`${summary.zones} defense zone${summary.zones > 1 ? 's' : ''}`));
  el.replaceChildren(box);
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
