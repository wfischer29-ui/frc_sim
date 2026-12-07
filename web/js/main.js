// Entry point: loads the season's field, wires up the view toggle and the window layout.

import { FieldView } from './field_view.js';
import { setupLayout } from './layout.js';
import { RobotSettings } from './robot_settings.js';
import { renderLimits, renderLimitsError } from './robot_limits_view.js';
import { onUnitsChange, setUnitSystem, unitSystem, units } from './units.js';

const statusEl = document.getElementById('field-status');
const seasonSelect = document.getElementById('season-select');
const infoEl = document.getElementById('field-info');
const button2d = document.getElementById('view-2d');
const button3d = document.getElementById('view-3d');

const fieldView = new FieldView(document.getElementById('field-canvas'), { onHover: showHover });
setupLayout();

function setStatus(text) {
  statusEl.textContent = text;
}

function showHover(info) {
  if (!info || !info.point) {
    setStatus('Hover over the field to see coordinates.');
    return;
  }
  const where = units().point(info.point.x, info.point.y);
  const name = info.element ? `${info.element.name ?? info.element.type}  ·  ` : '';
  setStatus(name + where);
}

function setView(mode, options) {
  fieldView.setMode(mode, options);
  button2d.classList.toggle('active', mode === '2d');
  button3d.classList.toggle('active', mode === '3d');
  button2d.setAttribute('aria-pressed', String(mode === '2d'));
  button3d.setAttribute('aria-pressed', String(mode === '3d'));
}

function showFieldInfo(field) {
  const rows = [
    ['Game', `${field.game} (${field.season})`],
    ['Field', `${field.size.length.toFixed(2)} × ${field.size.width.toFixed(2)} m`],
    ['Elements', String(field.elements?.length ?? 0)],
  ];
  infoEl.replaceChildren(
    ...rows.flatMap(([k, v]) => {
      const dt = document.createElement('dt');
      dt.textContent = k;
      const dd = document.createElement('dd');
      dd.textContent = v;
      return [dt, dd];
    }),
  );
}

async function getJson(url) {
  const response = await fetch(url);
  if (!response.ok) {
    const detail = await response.json().then((b) => b.detail).catch(() => response.statusText);
    throw new Error(detail);
  }
  return response.json();
}

async function loadSeason(season) {
  setStatus(`Loading ${season} field…`);
  try {
    const field = await getJson(`/api/seasons/${season}/field`);
    fieldView.setField(field);
    showFieldInfo(field);
    setStatus('Hover over the field to see coordinates.');
  } catch (err) {
    setStatus(`Could not load the ${season} field: ${err.message}`);
  }
}

// ---------- Robot settings → limits (updates live, no reload) ----------

const limitsEl = document.getElementById('robot-limits');
let limitsTimer = null;
let limitsRequest = 0;
let lastLimits = null;

function requestLimits(settings) {
  clearTimeout(limitsTimer);
  limitsTimer = setTimeout(async () => {
    const id = ++limitsRequest;
    try {
      const response = await fetch(`/api/robot/limits?season=${seasonSelect.value || '2026'}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(settings),
      });
      const body = await response.json();
      if (id !== limitsRequest) return; // a newer change is already on its way
      if (!response.ok) renderLimitsError(limitsEl, body.detail);
      else renderLimits(limitsEl, (lastLimits = body));
    } catch (err) {
      renderLimitsError(limitsEl, `Could not reach the server: ${err.message}`);
    }
  }, 120);
}

async function startRobotSettings() {
  try {
    const parts = await getJson('/api/parts');
    const settings = new RobotSettings(document.getElementById('robot-settings'), parts, { onChange: requestLimits });
    requestLimits({ ...settings.settings });
  } catch (err) {
    renderLimitsError(limitsEl, `Could not load the parts library: ${err.message}`);
  }
}

function setupUnitsToggle() {
  const buttons = { imperial: document.getElementById('units-imperial'), metric: document.getElementById('units-metric') };
  const show = (name) => {
    for (const [key, button] of Object.entries(buttons)) {
      button.classList.toggle('active', key === name);
      button.setAttribute('aria-pressed', String(key === name));
    }
  };
  for (const [key, button] of Object.entries(buttons)) button.addEventListener('click', () => setUnitSystem(key));
  onUnitsChange((name) => {
    show(name);
    if (lastLimits) renderLimits(limitsEl, lastLimits);
  });
  show(unitSystem());
}

async function start() {
  const unitsParam = new URLSearchParams(location.search).get('units');
  if (unitsParam) setUnitSystem(unitsParam); // ?units=metric or ?units=imperial
  setupUnitsToggle();
  startRobotSettings();
  button2d.addEventListener('click', () => setView('2d'));
  button3d.addEventListener('click', () => setView('3d'));
  seasonSelect.addEventListener('change', () => loadSeason(seasonSelect.value));

  try {
    const seasons = await getJson('/api/seasons');
    if (seasons.length === 0) {
      setStatus('No seasons found. Add seasons/<year>/field.json.');
      return;
    }
    seasonSelect.replaceChildren(...seasons.map((s) => new Option(s, s)));
    await loadSeason(seasons[0]);
    // Optional: open straight into 3D with ?view=3d
    // Optional link options: ?view=3d  and  ?view=3d&look=x,y,distance[,azimuth,tilt]
    // (meters / degrees), e.g. ?view=3d&look=4.6,1.0,4 looks at the blue scoring-table TRENCH.
    const params = new URLSearchParams(location.search);
    if (params.get('view') === '3d') {
      setView('3d', { instant: true });
      const look = params.get('look')?.split(',').map(Number);
      if (look?.length >= 3 && look.every(Number.isFinite)) {
        const [x, y, distance, azimuth = -90, tilt = 55] = look;
        fieldView.focusOn(x, y, distance, azimuth, tilt, { instant: true });
      }
    }
  } catch (err) {
    setStatus(`Could not reach the server: ${err.message}`);
  }
}

start();
