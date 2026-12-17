// Entry point: loads the season's field, wires up the view toggle and the window layout.

import { FieldView } from './field_view.js';
import { setupLayout } from './layout.js';
import { PlanEditor, TOOLS } from './plan_editor.js';
import { ActionEditor } from './action_editor.js';
import { renderAuto } from './auto_view.js';
import { renderPlanSummary } from './plan_summary_view.js';
import { Playback } from './playback.js';
import { ChartsView } from './charts_view.js';
import { RobotSettings } from './robot_settings.js';
import { renderLimits, renderLimitsError } from './robot_limits_view.js';
import { onUnitsChange, setUnitSystem, unitSystem, units } from './units.js';
import { onThemeChange, setTheme, theme } from './theme.js';
import { setupTooltips } from './tooltip.js';

const statusEl = document.getElementById('field-status');
const coordsEl = document.getElementById('field-coords');
const seasonSelect = document.getElementById('season-select');
const infoEl = document.getElementById('field-info');
const button2d = document.getElementById('view-2d');
const button3d = document.getElementById('view-3d');

const fieldView = new FieldView(document.getElementById('field-canvas'), {
  onHover: showHover,
  onPointer: (info) => editor.handlePointer(info),
  onDoubleClick: () => editor.handleDoubleClick(),
});
setupLayout();

// ---------- Drawing tools and plans ----------

const planSelect = document.getElementById('plan-select');
const saveStateEl = document.getElementById('save-state');
const planInfoEl = document.getElementById('plan-info');
let toolMessage = TOOLS.select;
let lastPlanSummary = null;
let seasonLocked = false;

const editor = new PlanEditor(fieldView, {
  getSeason: () => seasonSelect.value || '2026',
  onGrayHeading: (deg) => {
    document.querySelector('#gray-legend span').textContent = `Gray = robot center can't go here (facing ${deg}°)`;
  },
  onStatus: (text) => { toolMessage = text; setStatus(text); },
  onAnalysis: (summary) => {
    renderPlanSummary(planInfoEl, (lastPlanSummary = summary));
    showAuto();
    playback?.update();
  },
  onPlanList: (list, current) => {
    planSelect.replaceChildren(...list.map((p) => new Option(p.name, p.name)));
    if (current) planSelect.value = current;
  },
  // Opening a plan shows the field it was drawn on (a ?season= link wins while the page starts).
  onPlanSeason: async (season) => {
    if (seasonLocked || ![...seasonSelect.options].some((o) => o.value === season)) return;
    seasonSelect.value = season;
    await loadSeason(season);
    editor.redraw();
    editor.scheduleAnalyze();
    editor.markGrayStale();
  },
  onSaveState: (text) => {
    saveStateEl.textContent = text;
    saveStateEl.classList.toggle('error', text.startsWith('Not saved'));
  },
  onConflict: showConflict,
  onMode: showMode,
  onChange: () => actionEditor.refresh(),
  onActionTarget: () => actionEditor?.render(),
});
const actionEditor = new ActionEditor(document.getElementById('field-canvas'), editor);
fieldView.onGroundMove = () => editor.drape();
fieldView.controls2d.addEventListener('change', () => { editor.redraw(); actionEditor.place(); }); // handles keep their size on screen

const playback = new Playback(fieldView, editor, {
  bar: document.getElementById('play-bar'),
  play: document.getElementById('play-button'),
  speed: document.getElementById('play-speed'),
  slider: document.getElementById('play-slider'),
  time: document.getElementById('play-time'),
  path: document.getElementById('play-path'),
  readout: document.getElementById('play-readout'),
  onPath: (analysis, title) => charts.update(analysis, title),
  onTime: (t) => charts.setTime(t),
});
// Clicking a chart pauses and moves the robot to that moment.
const charts = new ChartsView(document.getElementById('charts'), (t) => { playback.pause(); playback.seek(t); });

// ---------- Free drive | Auto ----------

function showMode(mode) {
  for (const key of ['free', 'auto']) {
    const button = document.getElementById(`mode-${key}`);
    button.classList.toggle('active', key === mode);
    button.setAttribute('aria-pressed', String(key === mode));
  }
  if (mode === 'free') document.getElementById('auto-info').replaceChildren();
}

function showAuto() {
  if (editor.mode() !== 'auto') return;
  const autos = (lastPlanSummary?.paths ?? []).filter((p) => p.auto)
    .map((p) => ({ number: p.number, pathIndex: p.number - 1, auto: p.auto, collisions: p.collisions, repeat: p.cycle?.repeat }));
  renderAuto(document.getElementById('auto-info'), {
    autos, rules: editor.rules, season: seasonSelect.value, typedLength: editor.plan.auto_length_s, several: autos.length > 1,
  }, { onLength: (s) => editor.setAutoLength(s), onLaps: (path, laps) => editor.setLaps(path, laps) });
}

// The yellow box above the field: the open plan was changed, renamed or deleted in another tab.
function showConflict(conflict) {
  document.getElementById('conflict-box').hidden = !conflict;
  if (!conflict) return;
  const { name, missing, unsaved } = conflict;
  document.getElementById('conflict-text').textContent =
    `⚠ "${name}" was ${missing ? 'deleted or renamed' : 'changed'} in another tab. `
    + (unsaved ? "This tab's latest changes are not saved." : 'This tab shows an older version.');
  const load = document.getElementById('conflict-load');
  load.textContent = missing ? 'Close this version' : 'Load the newer version';
  load.title = unsaved ? "Drops this tab's unsaved changes" : '';
  document.getElementById('conflict-copy').textContent = missing ? 'Save this version again' : 'Save this version as a copy';
}

function setupConflictBox() {
  const action = (id, fn) => document.getElementById(id).addEventListener('click', async () => {
    try { await fn(); } catch (err) { setStatus(err.message); }
  });
  action('conflict-load', () => editor.loadNewer());
  action('conflict-copy', () => editor.keepAsCopy());
}

function setupToolbar() {
  const toolButtons = [...document.querySelectorAll('.toolbar [data-tool]')];
  const choose = (tool) => {
    const switched = fieldView.mode !== '2d';
    if (switched) setView('2d');
    editor.setTool(tool);
    if (switched) setStatus(`Switched to 2D to draw. ${toolMessage}`);
    for (const b of toolButtons) b.classList.toggle('active', b.dataset.tool === tool);
  };
  for (const b of toolButtons) b.addEventListener('click', () => choose(b.dataset.tool));
  setupTooltips(document.querySelectorAll('.toolbar button'));
  const grayButton = document.getElementById('gray-toggle');
  const toggleGray = () => {
    const on = !grayButton.classList.contains('on');
    grayButton.classList.toggle('on', on);
    editor.setGray(on);
    document.getElementById('gray-legend').hidden = !on;
  };
  grayButton.addEventListener('click', toggleGray);
  document.getElementById('undo').addEventListener('click', () => editor.undo());
  document.getElementById('redo').addEventListener('click', () => editor.redo());
  document.getElementById('delete').addEventListener('click', (e) => editor.deleteSelection(e.shiftKey));

  const keys = { v: 'select', p: 'straight', c: 'curve', s: 'stopreach', z: 'zone', o: 'orientation', d: 'speed', l: 'cycle', a: 'action' };
  window.addEventListener('keydown', (e) => {
    if (e.metaKey || e.ctrlKey || e.altKey || e.target.closest?.('input, select, textarea')) return;
    const key = e.key.toLowerCase();
    if (keys[key]) choose(keys[key]);
    else if (key === 'g') toggleGray();
  });

  const menu = document.querySelector('.plan-bar .menu');
  const action = (id, fn) => document.getElementById(id).addEventListener('click', async () => {
    menu.open = false;
    try { await fn(); } catch (err) { setStatus(err.message); }
  });
  action('plan-new', () => editor.newPlan());
  action('plan-rename', () => editor.renamePlan());
  action('plan-export', () => editor.exportPlan());
  action('plan-delete', () => editor.deletePlan());
  const fileInput = document.getElementById('plan-file');
  action('plan-import', () => fileInput.click());
  fileInput.addEventListener('change', () => {
    if (fileInput.files[0]) editor.importPlan(fileInput.files[0]);
    fileInput.value = '';
  });
  planSelect.addEventListener('change', () => editor.open(planSelect.value).catch((err) => setStatus(err.message)));
}

function setStatus(text) {
  statusEl.textContent = text;
}

// Hints stay in the status line (bottom left) until the next action; what's under the
// pointer goes in its own readout (bottom right), so it never wipes a hint.
function showHover(info) {
  if (!info || !info.point) {
    coordsEl.textContent = '';
    return;
  }
  const where = units().point(info.point.x, info.point.y);
  const name = info.element ? `${info.element.name ?? info.element.type}  ·  ` : '';
  coordsEl.textContent = name + where;
}

function setView(mode, options) {
  if (mode === '3d') editor.setActionTarget(null);
  setStatus(mode === '3d' ? '3D is for looking around: drag to orbit. Pick any tool to go back to 2D and edit.' : toolMessage);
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
    const rules = await fetch(`/api/seasons/${season}/match-rules`);
    fieldView.setField(field);
    editor.setRules(rules.ok ? await rules.json() : null); // 404: no official auto rules yet
    showFieldInfo(field);
    setStatus(toolMessage);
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
    const onChange = (s) => {
      requestLimits(s);
      editor.setRobot(s);
    };
    const settings = new RobotSettings(document.getElementById('robot-settings'), parts, { onChange });
    onChange({ ...settings.settings });
    // "Battery settings" links next to the voltage numbers.
    document.getElementById('data-window').addEventListener('click', (e) => {
      const link = e.target.closest('.settings-link');
      if (!link) return;
      const win = document.getElementById('specs-window');
      if (win.classList.contains('collapsed')) win.querySelector('.collapse').click();
      settings.showGroup(link.dataset.settings);
    });
  } catch (err) {
    renderLimitsError(limitsEl, `Could not load the parts library: ${err.message}`);
  }
}

// The ⚙ menu: Dark / Light and the 5924 colors toggle. Charts and the 3D scene read the
// colors when they draw, so they are redrawn on a change.
function setupThemeMenu() {
  const buttons = { dark: document.getElementById('theme-dark'), light: document.getElementById('theme-light') };
  const team = document.getElementById('theme-team');
  const show = ({ mode, team: on }) => {
    for (const [key, button] of Object.entries(buttons)) {
      button.classList.toggle('active', key === mode);
      button.setAttribute('aria-pressed', String(key === mode));
    }
    team.checked = on;
  };
  for (const [key, button] of Object.entries(buttons)) button.addEventListener('click', () => setTheme({ mode: key }));
  team.addEventListener('change', () => setTheme({ team: team.checked }));
  onThemeChange((next) => {
    show(next);
    fieldView.applyTheme();
    editor.redraw(); // action labels use the theme's colors
    charts.draw();
  });
  show(theme());
  fieldView.applyTheme(); // a ?theme= link may have changed it after the field was built
  // Menus close when you click anywhere else.
  document.addEventListener('pointerdown', (e) => {
    for (const menu of document.querySelectorAll('details.menu[open]')) if (!menu.contains(e.target)) menu.open = false;
  });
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
    if (lastPlanSummary) renderPlanSummary(planInfoEl, lastPlanSummary);
    showAuto();
    charts.draw();
  });
  show(unitSystem());
}

async function start() {
  const unitsParam = new URLSearchParams(location.search).get('units');
  if (unitsParam) setUnitSystem(unitsParam); // ?units=metric or ?units=imperial
  const themeParam = new URLSearchParams(location.search).get('theme');
  if (themeParam === 'light' || themeParam === 'dark') setTheme({ mode: themeParam }); // ?theme=light
  if (new URLSearchParams(location.search).has('team')) setTheme({ team: true }); // ?team=1
  setupThemeMenu();
  setupUnitsToggle();
  setupToolbar();
  setupConflictBox();
  for (const mode of ['free', 'auto']) document.getElementById(`mode-${mode}`).addEventListener('click', () => editor.setMode(mode));
  startRobotSettings();
  button2d.addEventListener('click', () => setView('2d'));
  button3d.addEventListener('click', () => setView('3d'));
  seasonSelect.addEventListener('change', async () => {
    await loadSeason(seasonSelect.value);
    if (editor.plan) {
      editor.plan.season = Number(seasonSelect.value); // the plan now belongs to this season
      editor.scheduleSave();
    }
    editor.redraw();
    editor.scheduleAnalyze();
    editor.markGrayStale();
  });

  try {
    const seasons = await getJson('/api/seasons');
    if (seasons.length === 0) {
      setStatus('No seasons found. Add seasons/<year>/field.json.');
      return;
    }
    seasonSelect.replaceChildren(...seasons.map((s) => new Option(s, s)));
    // Link option ?season=2023 opens that season's field (newest otherwise).
    const linkedSeason = new URLSearchParams(location.search).get('season');
    if (seasons.includes(linkedSeason)) seasonSelect.value = linkedSeason;
    seasonLocked = seasons.includes(linkedSeason);
    await loadSeason(seasonSelect.value);
    await editor.start().catch((err) => setStatus(`Could not load plans: ${err.message}`));
    seasonLocked = false;
    if (new URLSearchParams(location.search).get('gray') === '1') document.getElementById('gray-toggle').click();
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
