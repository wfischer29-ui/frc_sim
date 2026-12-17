// Shows the robot's limits from /api/robot/limits in the Charts & data window.

import { settingsLink } from './plan_summary_view.js';
import { units } from './units.js';

const G = 9.80665;
const LIMIT_LABELS = { motor: 'Motors', traction: 'Wheel grip', tipping: 'Tipping', combined: 'Real max' };
const LIMITING_TEXT = {
  motor: 'limited by the motors',
  traction: 'limited by wheel grip',
  front_grip: 'front wheels slip as weight shifts back',
  tipping: 'limited by tipping',
};
const LIMIT_HELP = {
  motor: 'Motor torque (with the current limit) through the gearing',
  traction: 'Wheels slip above μ × g',
  tipping: 'Robot tips when acceleration × CG height > g × half the wheelbase',
  combined: 'All of the above together, including weight shifting onto the back wheels',
};

export function renderLimits(el, result) {
  const top = result.top_speed_m_s;
  const theory = result.theoretical_top_speed_m_s;
  const accel = result.max_accel_m_s2;
  const u = units();
  const speed = (v) => `${u.speed.fromMs(v).toFixed(u.speed.unit === 'm/s' ? 2 : 1)} ${u.speed.unit}`;

  const heading = Object.assign(document.createElement('h3'), { className: 'limits-heading', textContent: 'This robot (any path)' });
  el.replaceChildren(
    heading,
    statRow([
      stat('Top speed', speed(top), `theoretical ${speed(theory)}`),
      stat('Max acceleration', `${(accel / G).toFixed(2)} g`,
        `${u.accel.fromMs2(accel).toFixed(1)} ${u.accel.unit} · ${LIMITING_TEXT[result.limiting_factor]}`),
    ]),
    statRow([
      stat('Robot mass', `${u.mass.fromKg(result.mass_kg).toFixed(1)} ${u.mass.unit}`, 'with bumpers and battery'),
      stat(u.speed.unit === 'm/s' ? '5 m sprint' : '16.4 ft (5 m) sprint', `${result.sprint_5m_s.toFixed(2)} s`,
        `95% of top speed after ${result.time_to_95pct_s?.toFixed(2) ?? '—'} s · with battery sag`),
    ]),
    batteryRow(result.battery),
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

function batteryRow(battery) {
  if (!battery) return document.createDocumentFragment();
  // Warn on full throttle (every motor at its limit): what a driver at full stick really asks for.
  const low = battery.full_throttle_min_bus_v;
  const margin = low - battery.brownout_v;
  const lowStat = stat('Battery at full throttle', `${low.toFixed(1)} V lowest`,
    `${Math.round(battery.full_throttle_peak_current_a)} A peak · brownout at ${battery.brownout_v} V` +
    ` · ${battery.sprint_min_bus_v.toFixed(1)} V if the driver eases off as the wheels slip`);
  if (margin < 0.5) lowStat.classList.add('warn');
  lowStat.append(settingsLink('battery'));
  lowStat.title = margin < 0 ? 'Brownout: the control system starts cutting motor power.'
    : margin < 0.5 ? 'Close to brownout. A weaker battery (higher Battery Beak resistance) would brown out.' : '';
  return statRow([
    lowStat,
    stat('Battery at top speed', `${battery.cruise_bus_v.toFixed(1)} V`,
      `${Math.round(battery.cruise_current_a)} A while cruising (friction and electronics)`),
  ]);
}

function accelBars(result) {
  const box = document.createElement('div');
  box.className = 'bars';
  const title = document.createElement('div');
  title.className = 'bars-title';
  title.textContent = 'Acceleration limits: each one alone, then the real max';
  box.append(title);
  const limits = { ...result.accel_limits_m_s2, combined: result.max_accel_m_s2 };
  const max = Math.max(...Object.values(limits));
  for (const [key, value] of Object.entries(limits)) {
    const row = document.createElement('div');
    row.className = 'bar-row' + (key === 'combined' ? ' limiting' : '');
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
