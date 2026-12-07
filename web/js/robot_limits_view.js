// Shows the robot's limits from /api/robot/limits in the Charts & data window.

const M_TO_FT = 3.28084;
const G = 9.80665;
const LIMIT_LABELS = { motor: 'Motors', traction: 'Wheel grip', tipping: 'Tipping' };
const LIMIT_HELP = {
  motor: 'Motor torque (with the current limit) through the gearing',
  traction: 'Wheels slip above μ × g',
  tipping: 'Robot tips when acceleration × CG height > g × half the wheelbase',
};

export function renderLimits(el, result) {
  const top = result.top_speed_m_s;
  const theory = result.theoretical_top_speed_m_s;
  const accel = result.max_accel_m_s2;

  el.replaceChildren(
    statRow([
      stat('Top speed', `${(top * M_TO_FT).toFixed(1)} ft/s`, `${top.toFixed(2)} m/s · theoretical ${(theory * M_TO_FT).toFixed(1)} ft/s`),
      stat('Max acceleration', `${(accel / G).toFixed(2)} g`,
        `${(accel * M_TO_FT).toFixed(1)} ft/s² · limited by ${LIMIT_LABELS[result.limiting_factor].toLowerCase()}`),
    ]),
    statRow([
      stat('Robot mass', `${(result.mass_kg / 0.45359237).toFixed(1)} lb`, 'with bumpers and battery'),
      stat('Time to top speed', `≈ ${result.time_to_top_speed_s.toFixed(2)} s`, 'rough estimate until Phase 5'),
    ]),
    accelBars(result),
    warnings(result),
  );
}

export function renderLimitsError(el, message) {
  const p = document.createElement('p');
  p.className = 'error';
  p.textContent = message;
  el.replaceChildren(p);
}

function statRow(stats) {
  const row = document.createElement('div');
  row.className = 'stat-row';
  row.append(...stats);
  return row;
}

function stat(label, value, sub) {
  const box = document.createElement('div');
  box.className = 'stat';
  box.innerHTML = '<span class="stat-label"></span><span class="stat-value"></span><span class="stat-sub"></span>';
  box.querySelector('.stat-label').textContent = label;
  box.querySelector('.stat-value').textContent = value;
  box.querySelector('.stat-sub').textContent = sub;
  return box;
}

function accelBars(result) {
  const box = document.createElement('div');
  box.className = 'bars';
  const title = document.createElement('div');
  title.className = 'bars-title';
  title.textContent = 'Acceleration limits (lowest one wins)';
  box.append(title);
  const limits = result.accel_limits_m_s2;
  const max = Math.max(...Object.values(limits));
  for (const [key, value] of Object.entries(limits)) {
    const row = document.createElement('div');
    row.className = 'bar-row' + (key === result.limiting_factor ? ' limiting' : '');
    row.title = LIMIT_HELP[key];
    row.innerHTML = '<span class="bar-name"></span><span class="bar-track"><span class="bar-fill"></span></span><span class="bar-value"></span>';
    row.querySelector('.bar-name').textContent = LIMIT_LABELS[key];
    row.querySelector('.bar-fill').style.width = `${(100 * value) / max}%`;
    row.querySelector('.bar-value').textContent = `${(value / G).toFixed(2)} g`;
    box.append(row);
  }
  return box;
}

function warnings(result) {
  const list = document.createElement('ul');
  list.className = 'warnings';
  for (const w of result.rule_warnings ?? []) {
    const li = document.createElement('li');
    li.className = 'rule';
    li.textContent = `${w.message} (${w.rule})`;
    list.append(li);
  }
  if (result.unverified?.length) {
    const li = document.createElement('li');
    li.className = 'unverified';
    li.textContent = `Unverified part data: ${result.unverified.join(', ')}. Results are estimates until checked against the maker's spec sheet.`;
    list.append(li);
  }
  return list;
}
