// Plan editor: the drawing tools. Keeps the plan (paths and defense zones), draws it on the
// field's overlay layer, handles the mouse and keyboard, undo/redo, and auto-saves the plan
// to the server (plans/<name>.json). Plan format: see sim/path.py.
//
// The browser draws the shapes itself so dragging feels instant; the server is the source
// of truth for samples, headings along the path and collisions (/api/path/analyze), and for
// the gray areas (/api/gray-areas).

import { surfaceHeight } from './ground.js';
import * as THREE from 'three';
import { units } from './units.js';
import { actionName, seconds } from './actions.js';
import { cssColor } from './theme.js';

const IN = 0.0254;
const Z = 0.02; // overlay height above the carpet (it is drawn on top of everything anyway)
// Speed modes differ in width as well as color, so they can be told apart without color.
export const SPEED_MODES = {
  slow: { color: 0x4fa3ff, label: 'Slow', width: 0.7 },
  normal: { color: 0x3ecf8e, label: 'Normal', width: 1 },
  max: { color: 0xff7a45, label: 'Max', width: 1.4 },
};
const SPEED_ORDER = ['slow', 'normal', 'max'];
const DEFAULT_SPEED = 'max';
const CURVE_DRAW_STEPS = 48;
const PICK_PX = 10; // click tolerance in screen pixels
const LAYER = { gray: 1, zone: 2, collision: 3, path: 4, handle: 5, robot: 6, ghost: 7 };
const FADED = 0.22; // the part of a path that auto has no time for
const NAME_PATTERN = /^[A-Za-z0-9 _-]{1,60}$/;
const LAST_PLAN_KEY = '5924sim.plan';

export const TOOLS = {
  select: 'Select: drag points, curve handles and zone corners; click a path\'s line to pick the whole path. Drag a path\'s start onto another path\'s end to join them. Delete removes what is selected.',
  straight: 'Point to point: click to add points. Click the last point again, press Enter or double-click to finish.',
  curve: 'Curved: click to add points; each new segment bends. Drag the diamond handle to shape the curve.',
  stopreach: 'Stop / Reach: click a point to switch it. Square = Stop (comes to rest), ring = Reach (rolls through).',
  zone: 'Zone: click the corners of a defense zone. Click the first corner or press Enter to close it.',
  orientation: 'Orientation: move along a path to see the robot there. Click-drag on the path to set which way it faces (Shift snaps to 15°).',
  speed: 'Speed: click a segment to switch its speed mode: Slow → Normal → Max.',
  action: 'Action: click a point to set what the robot does there (pick up, score, climb, wait) and how long it takes. The robot stops for it.',
  cycle: 'Cycle: click a path to close it into a loop and set how many laps. Click a loop again to change the laps (0 opens it). To drive on after the laps, click the gold ring with Point to point or Curved.',
};
const FOUL_LABEL = { start: 'Illegal start', start_touch: 'Illegal start', crossing: 'Crosses the line', score_from: 'Outside the scoring area', climb_at: "Can't climb here", pieces: 'Not enough pieces' };
const MAX_LAPS = 20; // sim/path.py MAX_LAPS
const PLAN_FORMAT = 3; // sim/path.py PLAN_FORMAT
const DEFAULT_LAPS = 3;

let nextId = 1;
const newId = (prefix) => `${prefix}${Date.now().toString(36)}${(nextId++).toString(36)}`;

export class PlanEditor {
  constructor(fieldView, { getSeason, onStatus, onAnalysis, onPlanList, onSaveState, onChange, onGrayHeading, onPlanSeason, onConflict, onMode, onActionTarget }) {
    this.onMode = onMode ?? (() => {}); // 'free' or 'auto'
    this.onActionTarget = onActionTarget ?? (() => {}); // the Action tool's point changed
    this.actionTarget = null; // {path: path id, waypoint: waypoint id}
    this.rules = null; // the season's match rules (auto options and points), null = none
    this.onPlanSeason = onPlanSeason ?? (() => {});
    this.onConflict = onConflict ?? (() => {});
    this.onGrayHeading = onGrayHeading ?? (() => {});
    this.view = fieldView;
    this.getSeason = getSeason;
    this.onStatus = onStatus ?? (() => {});
    this.onAnalysis = onAnalysis ?? (() => {});
    this.onPlanList = onPlanList ?? (() => {});
    this.onSaveState = onSaveState ?? (() => {});
    this.onChange = onChange ?? (() => {});

    this.plan = null;
    this.tool = 'select';
    this.selection = null;
    this.drawing = null;
    this.drag = null;
    this.hoverPoint = null;
    this.ghost = null;
    this.undoStack = [];
    this.redoStack = [];
    this.analysis = [];
    this.robot = null;
    this.grayOn = false;
    this.gray = null;

    this.group = new THREE.Group();
    this.grayGroup = new THREE.Group();
    this.labels = new THREE.Group(); // action names next to their points
    this.labels.renderOrder = 45; // a group's order counts first: over the handles and the Play robot (40)
    this.labelTextures = new Map();
    this.view.overlay.add(this.grayGroup, this.group, this.labels);

    this.saveTimer = null;
    this.saving = Promise.resolve(); // saves and checks run one after the other
    this.version = null; // the saved version this tab's plan is based on (the server's ETag)
    this.conflict = null; // {missing}: the plan changed (or disappeared) in another tab
    this.unsaved = false;
    this.analyzeTimer = null;
    this.analyzeRequest = 0;
    this.grayTimer = null;
    this.grayRequest = 0;
    this.lastFinish = 0;

    window.addEventListener('keydown', (e) => this.handleKey(e));
    // Coming back to this tab: did another one change the plan meanwhile?
    window.addEventListener('focus', () => this.checkForNewer());
    document.addEventListener('visibilitychange', () => { if (!document.hidden) this.checkForNewer(); });
    window.addEventListener('beforeunload', (e) => { if (this.conflict && this.unsaved) e.preventDefault(); });
  }

  // ---------- Plans: load, save, list ----------

  async start() {
    const list = await this.fetchList();
    // Link option ?plan=NAME opens that plan; otherwise the last one used.
    const wanted = new URLSearchParams(location.search).get('plan') ?? localStorage.getItem(LAST_PLAN_KEY);
    const name = list.find((p) => p.name === wanted)?.name ?? list[0]?.name;
    if (name) await this.open(name);
    else await this.create(await this.uniqueName('My plan'));
  }

  async fetchList() {
    const list = await (await fetch('/api/plans')).json();
    this.onPlanList(list, this.plan?.name);
    return list;
  }

  async open(name) {
    await this.leavePlan();
    const response = await fetch(`/api/plans/${encodeURIComponent(name)}`);
    if (!response.ok) throw new Error((await response.json()).detail);
    this.setPlan(await response.json(), response.headers.get('ETag'));
  }

  // version: the server's version of this plan (what the next save is based on).
  setPlan(plan, version = null) {
    clearTimeout(this.saveTimer);
    this.saveTimer = null;
    this.version = version;
    this.unsaved = false;
    this.setConflict(null);
    this.plan = upgradePlan({ paths: [], zones: [], ...plan });
    // A path left with one point (drawing never finished) isn't a path.
    this.plan.paths = this.plan.paths.filter((p) => p.waypoints.length >= 2);
    localStorage.setItem(LAST_PLAN_KEY, plan.name);
    this.undoStack = [];
    this.redoStack = [];
    this.selection = null;
    this.drawing = null;
    this.analysis = [];
    this.setActionTarget(null);
    this.onMode(this.mode());
    // A plan belongs to the season it was drawn on: show that field.
    if (plan.season != null && String(plan.season) !== this.getSeason()) this.onPlanSeason(String(plan.season));
    this.redraw();
    this.scheduleAnalyze(0);
    this.fetchList();
    this.onSaveState('Saved');
  }

  emptyPlan(name) {
    return { format_version: PLAN_FORMAT, name, season: this.getSeason(), mode: this.mode(), paths: [], zones: [] };
  }

  async create(name) {
    await this.leavePlan();
    const plan = this.emptyPlan(name);
    this.setPlan(plan, await this.put(plan));
  }

  // Save a plan and return its new version. version: what the change is based on (null = a new
  // plan, whose name must be free). Throws with err.conflict when another tab got there first.
  async put(plan, version = null) {
    const response = await fetch(`/api/plans/${encodeURIComponent(plan.name)}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json', ...(version ? { 'If-Match': version } : { 'If-None-Match': '*' }) },
      body: JSON.stringify(plan),
    });
    if (!response.ok) throw await planError(response);
    return response.headers.get('ETag');
  }

  async remove(name, version) {
    const response = await fetch(`/api/plans/${encodeURIComponent(name)}`, { method: 'DELETE', headers: { 'If-Match': version } });
    if (!response.ok) throw await planError(response);
  }

  scheduleSave() {
    this.unsaved = true;
    if (this.conflict) return this.setConflict(this.conflict); // nothing is saved until the user chooses
    clearTimeout(this.saveTimer);
    this.onSaveState('Saving…');
    this.saveTimer = setTimeout(() => this.saveNow(), 400);
  }

  // Saves wait for each other: each one is based on the version the one before it made.
  saveNow() {
    clearTimeout(this.saveTimer);
    this.saveTimer = null;
    const plan = this.plan;
    this.saving = this.saving.then(async () => {
      if (plan !== this.plan || this.conflict) return;
      this.unsaved = true;
      try {
        this.version = await this.put(plan, this.version);
        if (this.saveTimer) return; // changed again meanwhile: that save is on its way
        this.unsaved = false;
        this.onSaveState('Saved');
      } catch (err) {
        if (err.conflict) await this.findConflict();
        if (!this.conflict) this.onSaveState(`Not saved: ${err.message}`);
      }
    });
    return this.saving;
  }

  // ---------- The same plan open in two tabs ----------

  checkForNewer() {
    this.saving = this.saving.then(() => this.findConflict());
    return this.saving;
  }

  // Compare the saved plan with the version this tab is based on.
  async findConflict() {
    const { plan, version } = this;
    if (!plan || !version) return;
    try {
      const response = await fetch(`/api/plans/${encodeURIComponent(plan.name)}`);
      if (plan !== this.plan || version !== this.version || (!response.ok && response.status !== 404)) return;
      if (response.status === 404) this.setConflict({ missing: true });
      else if (response.headers.get('ETag') !== version) this.setConflict({ missing: false });
    } catch { /* server not running: the next save says so */ }
  }

  setConflict(conflict) {
    this.conflict = conflict;
    if (conflict) {
      clearTimeout(this.saveTimer);
      this.saveTimer = null;
      this.onSaveState(this.unsaved ? 'Not saved' : 'Older version');
    }
    this.onConflict(conflict && { ...conflict, name: this.plan.name, unsaved: this.unsaved });
  }

  // Before switching to another plan: finish saving this one, and never drop it during a conflict.
  async leavePlan() {
    if (!this.plan) return;
    if (this.saveTimer) this.saveNow();
    await this.saving;
    if (this.conflict) {
      this.onPlanList(await (await fetch('/api/plans')).json(), this.plan.name);
      throw new Error('This plan changed in another tab: first choose what to do in the yellow box above the field.');
    }
  }

  // Conflict choice 1: drop this tab's version and show the saved one (or, if it's gone, another plan).
  async loadNewer() {
    const name = this.plan.name;
    const response = await fetch(`/api/plans/${encodeURIComponent(name)}`);
    if (response.ok) this.setPlan(await response.json(), response.headers.get('ETag'));
    else if (response.status === 404) {
      this.plan = null;
      this.setConflict(null);
      await this.start();
    } else throw await planError(response);
  }

  // Conflict choice 2: keep this tab's version as a plan of its own; the other one stays as it is.
  async keepAsCopy() {
    const name = await this.uniqueName(this.conflict?.missing ? this.plan.name : `${this.plan.name.slice(0, 49)} copy`);
    const copy = { ...JSON.parse(JSON.stringify(this.plan)), name };
    this.setPlan(copy, await this.put(copy));
    this.onStatus(`Saved this tab's version as "${name}".`);
  }

  // New plans: unusable characters are dropped (e.g. "Wes's plan" -> "Wess plan"), and a name
  // that's taken gets a number.
  async askName(typed) {
    const clean = cleanName(typed);
    if (!clean) {
      window.alert('Plan names need at least one letter or number.');
      return null;
    }
    return this.uniqueName(clean);
  }

  async uniqueName(base) {
    const names = new Set((await (await fetch('/api/plans')).json()).map((p) => p.name));
    let name = base.replace(/[^A-Za-z0-9 _-]/g, '').slice(0, 54).trim() || 'Plan';
    if (!names.has(name)) return name;
    for (let i = 2; ; i++) if (!names.has(`${name} ${i}`)) return `${name} ${i}`;
  }

  async newPlan() {
    const name = window.prompt('Name for the new plan:', await this.uniqueName('Plan'));
    if (name == null) return;
    const clean = await this.askName(name);
    if (clean) await this.create(clean);
  }

  async renamePlan() {
    const old = this.plan.name;
    let name = window.prompt('New name for this plan:', old);
    if (name == null || name === old) return;
    const clean = cleanName(name);
    if (!clean) return window.alert('Plan names need at least one letter or number.');
    const exists = (await (await fetch('/api/plans')).json()).some((p) => p.name === clean);
    if (exists) return window.alert(`There is already a plan named "${clean}".`);
    name = clean;
    await this.leavePlan();
    const oldVersion = this.version;
    this.version = await this.put({ ...this.plan, name });
    this.plan.name = name;
    localStorage.setItem(LAST_PLAN_KEY, name);
    try {
      await this.remove(old, oldVersion);
    } catch (err) {
      if (!err.conflict) throw err;
      this.onStatus(`"${old}" was changed in another tab, so both plans were kept.`);
    }
    this.fetchList();
  }

  async deletePlan() {
    if (!window.confirm(`Delete the plan "${this.plan.name}"? This can't be undone (export it first to keep a copy).`)) return;
    await this.leavePlan();
    try {
      await this.remove(this.plan.name, this.version);
    } catch (err) {
      if (err.conflict) await this.findConflict();
      throw err;
    }
    this.plan = null;
    localStorage.removeItem(LAST_PLAN_KEY);
    await this.start();
  }

  exportPlan() {
    const blob = new Blob([JSON.stringify(this.plan, null, 1)], { type: 'application/json' });
    const link = Object.assign(document.createElement('a'), {
      href: URL.createObjectURL(blob), download: `${this.plan.name}.json`,
    });
    link.click();
    URL.revokeObjectURL(link.href);
  }

  async importPlan(file) {
    try {
      const plan = JSON.parse(await file.text());
      plan.name = await this.uniqueName(plan.name ?? file.name.replace(/\.json$/i, ''));
      await this.leavePlan();
      this.setPlan(plan, await this.put(plan));
      this.onStatus(`Imported "${plan.name}".`);
    } catch (err) {
      this.onStatus(`Could not import that file: ${err.message}`);
    }
  }

  // ---------- Free drive / Auto, and actions at points ----------

  mode() {
    return this.plan?.mode ?? 'free';
  }

  setMode(mode) {
    if (!this.plan || mode === this.mode()) return;
    this.plan.mode = mode;
    this.planSettingChanged();
    this.onMode(mode);
  }

  // Only used for a season without official rules.
  setAutoLength(length) {
    this.plan.auto_length_s = length;
    this.planSettingChanged();
  }

  planSettingChanged() {
    this.scheduleSave();
    this.scheduleAnalyze(0);
    this.redraw();
  }

  setRules(rules) {
    this.rules = rules;
    this.redraw();
    this.onActionTarget();
  }

  newId(prefix) {
    return newId(prefix);
  }

  setActionTarget(target) {
    this.actionTarget = target;
    this.redraw();
    this.onActionTarget();
  }

  // The point the Action box is open for (found by id, so undo and other edits can't mix points up).
  actionPoint() {
    const t = this.actionTarget;
    const pi = t ? this.plan?.paths.findIndex((p) => p.id === t.path) ?? -1 : -1;
    const path = this.plan?.paths[pi];
    const index = path ? path.waypoints.findIndex((w) => w.id === t.waypoint) : -1;
    return index < 0 ? null : { path, pathNumber: pi + 1, index, waypoint: path.waypoints[index] };
  }

  changeActions(mutate) {
    const found = this.actionPoint();
    if (!found) return;
    this.commit(() => {
      const list = [...(found.waypoint.actions ?? [])];
      mutate(list);
      if (list.length) found.waypoint.actions = list;
      else delete found.waypoint.actions;
    });
  }

  setLaps(pathIndex, laps) {
    const cycle = this.plan.paths[pathIndex]?.cycle;
    if (cycle) this.commit(() => { cycle.repeat = laps; });
  }

  // ---------- Undo / redo ----------

  snapshot() {
    return JSON.stringify({ paths: this.plan.paths, zones: this.plan.zones });
  }

  beginChange() {
    this.undoStack.push(this.snapshot());
    if (this.undoStack.length > 200) this.undoStack.shift();
    this.redoStack = [];
  }

  changed() {
    this.redraw();
    this.scheduleSave();
    this.scheduleAnalyze();
    this.onChange();
  }

  commit(mutate) {
    this.beginChange();
    mutate();
    this.changed();
  }

  undo() { this.restore(this.undoStack, this.redoStack); }
  redo() { this.restore(this.redoStack, this.undoStack); }

  restore(from, to) {
    if (!from.length) return;
    to.push(this.snapshot());
    Object.assign(this.plan, JSON.parse(from.pop()));
    this.selection = null;
    this.drawing = null;
    this.analysis = [];
    this.changed();
  }

  // ---------- Tools ----------

  setTool(tool) {
    if (this.drawing) this.finishDrawing();
    this.tool = tool;
    this.ghost = null;
    if (this.actionTarget) this.setActionTarget(null);
    this.redraw();
    this.onStatus(TOOLS[tool]);
    this.scheduleGray();
  }

  setRobot(settings) {
    this.robot = settings;
    this.redraw();
    this.scheduleAnalyze();
    this.markGrayStale();
  }

  setGray(on) {
    this.grayOn = on;
    if (!on) {
      this.gray = null;
      this.drawGray();
    } else this.scheduleGray(0);
  }

  // ---------- Mouse ----------

  handlePointer({ type, point, event }) {
    if (!this.plan || !point) return;
    if (type === 'down') this.pointerDown(point, event);
    else if (type === 'move') this.drag ? this.pointerDrag(point, event) : this.pointerHover(point);
    else if (type === 'up' && this.drag) {
      const moved = this.drag.moved;
      this.drag = null;
      if (moved && this.mergeTarget) this.mergePaths(this.mergeTarget);
      this.mergeTarget = null;
      if (moved) this.changed();
      else {
        // A click that changed nothing shouldn't leave an undo step.
        if (this.undoStack.at(-1) === this.snapshot()) this.undoStack.pop();
        this.redraw();
      }
    }
  }

  // ---------- Joining paths (drag a start onto an end) ----------

  // While a waypoint is dragged: is it one path's start near another path's end (or its end near
  // another's start)? The first path keeps going into the second. A loop can only come first
  // (its laps happen before anything else); its end is its tail (the gold ring, or its exit's end).
  findMergeTarget(drag, q) {
    const paths = this.plan.paths;
    const dragged = paths[drag.path];
    const isStart = drag.index === 0 && !dragged.cycle;
    const isEnd = dragged.waypoints[drag.index] === tail(dragged) && !(dragged.cycle && drag.index === 0);
    if (!isStart && !isEnd) return null;
    const snap = this.tolerance() * 1.5;
    for (let pi = 0; pi < paths.length; pi++) {
      if (pi === drag.path) continue;
      const other = paths[pi];
      if (isStart) {
        const end = tail(other);
        if (Math.hypot(q.x - end.x, q.y - end.y) <= snap) {
          return { first: pi, second: drag.path, at: { x: end.x, y: end.y },
            message: `Let go to join: Path ${pi + 1} continues into Path ${drag.path + 1}.` };
        }
      } else if (!other.cycle) {
        const start = other.waypoints[0];
        if (Math.hypot(q.x - start.x, q.y - start.y) <= snap) {
          return { first: drag.path, second: pi, at: { x: start.x, y: start.y },
            message: `Let go to join: Path ${drag.path + 1} continues into Path ${pi + 1}.` };
        }
      }
    }
    return null;
  }

  // Path `second` is appended to path `first` (whose end is where second starts) and removed.
  // Called inside the drag's undo step, so one Undo splits them again.
  mergePaths({ first, second }) {
    const a = this.plan.paths[first];
    const b = this.plan.paths[second];
    if (a.cycle) a.cycle.loop_points = loopPoints(a); // b becomes (part of) the drive after the loop
    const join = tail(a);
    if (join.heading_deg == null) join.heading_deg = b.waypoints[0].heading_deg ?? null;
    if (b.waypoints[0].actions) join.actions = [...(join.actions ?? []), ...b.waypoints[0].actions];
    if (join !== a.waypoints[0]) join.stop = false; // now a middle point: roll through (Stop / Reach to change)
    const offset = a.segments.length;
    a.waypoints.push(...b.waypoints.slice(1));
    a.segments.push(...b.segments);
    a.heading_points = [...(a.heading_points ?? []), ...(b.heading_points ?? []).map((h) => ({ ...h, segment: h.segment + offset }))];
    this.plan.paths.splice(second, 1);
    this.analysis = [];
    const merged = first > second ? first - 1 : first;
    this.selection = { kind: 'path', path: merged };
    this.onStatus(`Joined into Path ${merged + 1}: ${a.waypoints.length} points. The join point rolls through (Stop / Reach to change). Undo splits them again.`);
  }

  handleDoubleClick() {
    if (this.drawing) {
      this.finishDrawing();
      return true;
    }
    // A double-click that just finished a path must not also reset the view.
    return this.tool !== 'select' || performance.now() - this.lastFinish < 600;
  }

  tolerance() {
    return PICK_PX * this.view.metersPerPixel();
  }

  pointerDown(p, event) {
    const tol = this.tolerance();
    const hit = this.hitTest(p, tol);
    switch (this.tool) {
      case 'select': {
        this.selection = hit && ['waypoint', 'control', 'heading', 'zone', 'zoneVertex'].includes(hit.kind) ? hit : null;
        if (!hit) {
          // Clicking the line itself picks the whole path (Delete removes it all).
          const line = this.nearestOnPaths(p, tol * 0.8);
          if (line) this.selection = { kind: 'path', path: line.path };
        }
        if (hit) {
          this.beginChange();
          this.drag = { ...hit, start: p, moved: false, original: hit.kind === 'zone' ? structuredClone(this.plan.zones[hit.zone].polygon) : null };
        }
        this.redraw();
        this.describeSelection();
        break;
      }
      case 'straight':
      case 'curve':
        this.drawPoint(p, hit);
        break;
      case 'stopreach':
        if (hit?.kind === 'waypoint') this.toggleStop(hit);
        break;
      case 'action': {
        const w = hit?.kind === 'waypoint' ? this.plan.paths[hit.path] : null;
        this.setActionTarget(w && { path: w.id, waypoint: w.waypoints[hit.index].id });
        this.onStatus(w || !this.nearestOnPaths(p, tol * 1.5) ? TOOLS.action
          : 'Actions happen at points: click a square or ring on the path. To add a point, draw it with Point to point or Curved.');
        break;
      }
      case 'speed': {
        const seg = this.nearestOnPaths(p, tol * 1.5);
        if (seg) this.commit(() => {
          const s = this.plan.paths[seg.path].segments[seg.segment];
          s.speed_mode = SPEED_ORDER[(SPEED_ORDER.indexOf(s.speed_mode) + 1) % SPEED_ORDER.length];
          this.onStatus(`Segment speed: ${SPEED_MODES[s.speed_mode].label}`);
        });
        break;
      }
      case 'zone':
        this.zonePoint(p, tol);
        break;
      case 'orientation':
        this.orientationDown(p, hit, tol, event);
        break;
      case 'cycle':
        this.cycleClick(p, hit, tol);
        break;
    }
  }

  pointerDrag(p, event) {
    const d = this.drag;
    if (!d.moved && Math.hypot(p.x - d.start.x, p.y - d.start.y) < this.tolerance() * 0.3) return;
    d.moved = true;
    const q = this.clampToField(p);
    if (d.kind === 'waypoint') {
      this.mergeTarget = this.findMergeTarget(d, q);
      const at = this.mergeTarget?.at ?? q;
      Object.assign(this.plan.paths[d.path].waypoints[d.index], { x: at.x, y: at.y });
      if (this.mergeTarget) this.onStatus(this.mergeTarget.message);
    }
    else if (d.kind === 'control') this.plan.paths[d.path].segments[d.segment].control = [q.x, q.y];
    else if (d.kind === 'zoneVertex') this.plan.zones[d.zone].polygon[d.vertex] = [q.x, q.y];
    else if (d.kind === 'zone') {
      const dx = p.x - d.start.x;
      const dy = p.y - d.start.y;
      this.plan.zones[d.zone].polygon = d.original.map(([x, y]) => [x + dx, y + dy]);
    } else if (d.kind === 'heading') {
      const at = this.keyPosition(d);
      if (Math.hypot(p.x - at.x, p.y - at.y) < this.tolerance() * 1.5) return;
      let deg = (Math.atan2(p.y - at.y, p.x - at.x) * 180) / Math.PI;
      if (event.shiftKey) deg = Math.round(deg / 15) * 15;
      deg = Math.round(deg * 10) / 10;
      this.setKeyHeading(d, deg);
      this.ghost = { ...at, heading: deg, path: d.path };
      this.onStatus(`Facing ${deg.toFixed(0)}° (0° = toward the red wall, 90° = away from the scoring table)`);
      this.scheduleGray();
    }
    this.redraw();
    this.scheduleAnalyze();
  }

  pointerHover(p) {
    this.hoverPoint = p;
    const tol = this.tolerance();
    if (this.tool === 'orientation') {
      const near = this.nearestOnPaths(p, tol * 4);
      this.ghost = near ? { x: near.x, y: near.y, heading: this.headingAt(near), path: near.path } : null;
      if (near) {
        const along = this.alongDistance(near);
        this.onStatus(`Path ${near.path + 1} · ${formatLength(along)} from the start · facing ${this.ghost.heading.toFixed(0)}° · click-drag to set the heading`);
        this.scheduleGray();
      }
      this.redraw();
      return;
    }
    const canvas = this.view.renderer.domElement;
    const hit = this.hitTest(p, tol);
    const clickable = this.tool === 'select' ? Boolean(hit) : ['stopreach', 'action'].includes(this.tool) ? hit?.kind === 'waypoint' : true;
    canvas.style.cursor = clickable ? (this.tool === 'select' ? 'grab' : 'crosshair') : 'default';
    if (this.drawing) this.redraw(); // rubber band to the pointer
  }

  clampToField(p) {
    const { length, width } = this.view.field.size;
    return { x: Math.min(length, Math.max(0, p.x)), y: Math.min(width, Math.max(0, p.y)) };
  }

  // ---------- Drawing paths ----------

  drawPoint(p, hit) {
    const q = this.clampToField(p);
    const type = this.tool === 'curve' ? 'curve' : 'straight';
    if (this.drawing?.kind === 'path') {
      const path = this.plan.paths[this.drawing.path];
      const last = tail(path);
      if (Math.hypot(q.x - last.x, q.y - last.y) < this.tolerance()) {
        this.finishDrawing();
        return;
      }
      this.commit(() => {
        if (path.cycle) path.cycle.loop_points = loopPoints(path); // written out before the exit grows
        path.segments.push(makeSegment(type, last, q));
        path.waypoints.push(makeWaypoint(q, true));
        // New middle points roll through by default (a path's first point and a loop's start keep theirs).
        if (last !== path.waypoints[0]) last.stop = false;
      });
      this.drag = { kind: 'waypoint', path: this.drawing.path, index: path.waypoints.length - 1, start: p, moved: false };
      return;
    }
    // Continue an existing path from its end (a loop: from its start, the gold ring), or start a new one.
    const hitPath = hit?.kind === 'waypoint' ? this.plan.paths[hit.path] : null;
    if (hitPath && hitPath.waypoints[hit.index] === tail(hitPath)) {
      this.drawing = { kind: 'path', path: hit.path };
      this.onStatus(hitPath.cycle
        ? `Driving on after the ${hitPath.cycle.repeat} lap${hitPath.cycle.repeat > 1 ? 's' : ''}: click to add points; Enter to finish.`
        : 'Continuing this path. Click to add points; Enter to finish.');
      this.redraw();
      return;
    }
    if (hitPath?.cycle && hit.index === loopPoints(hitPath) - 1) {
      this.onStatus('To drive on after the laps, click the loop\'s start point (the gold ring).');
      return;
    }
    this.commit(() => {
      this.plan.paths.push({ id: newId('p'), waypoints: [makeWaypoint(q, true, 0)], segments: [], heading_points: [] });
    });
    this.drawing = { kind: 'path', path: this.plan.paths.length - 1 };
    this.onStatus('Path started. Click to add points; click the last point again or press Enter to finish.');
  }

  finishDrawing() {
    const drawing = this.drawing;
    this.drawing = null;
    this.lastFinish = performance.now();
    if (drawing?.kind === 'path') {
      const path = this.plan.paths[drawing.path];
      if (path && path.waypoints.length < 2) {
        this.plan.paths.splice(drawing.path, 1); // a single point isn't a path
        this.changed();
      } else {
        this.onStatus(`Path ${drawing.path + 1} finished: ${path.waypoints.length} points. Use Stop / Reach, Orientation and Speed to set it up.`);
      }
    } else if (drawing?.kind === 'zone') {
      if (drawing.points.length >= 3) {
        this.commit(() => this.plan.zones.push({
          id: newId('z'), type: 'defense', polygon: drawing.points, speed_cap_fraction: 0.6, delay_s: 0,
        }));
        this.onStatus('Defense zone added. Robots will drive slower inside it (see the time it costs in Charts & data).');
      } else this.onStatus('Zone cancelled: it needs at least 3 corners.');
    }
    this.redraw();
  }

  // ---------- Cycles (loops) ----------

  // Close a path into a loop (one segment back to its first point) and ask how many laps;
  // on a loop, change the laps, or open it again with 0.
  cycleClick(p, hit, tol) {
    const pi = hit?.kind === 'waypoint' || hit?.kind === 'control' ? hit.path : this.nearestOnPaths(p, tol * 1.5)?.path;
    if (pi == null) {
      this.onStatus('Click on a path to make it a loop.');
      return;
    }
    const path = this.plan.paths[pi];
    if (path.waypoints.length < 2) return;
    const current = path.cycle?.repeat;
    const typed = window.prompt(current
      ? `Path ${pi + 1} is a loop. How many laps (1–${MAX_LAPS})? Type 0 to open the loop again.`
      : `Make path ${pi + 1} a loop: the robot drives back to its first point and repeats. How many laps (1–${MAX_LAPS})?`,
    String(current ?? DEFAULT_LAPS));
    if (typed == null) return;
    const laps = Number(typed.trim());
    if (!Number.isInteger(laps) || laps < 0 || laps > MAX_LAPS) {
      this.onStatus(`Laps must be a whole number from 1 to ${MAX_LAPS} (0 opens a loop).`);
      return;
    }
    if (laps === 0) {
      if (!current) return;
      this.commit(() => openLoop(path));
      this.onStatus(`Path ${pi + 1} is no longer a loop.`);
      return;
    }
    this.commit(() => {
      if (!current) closeLoop(path, tol * 3);
      path.cycle = current ? { ...path.cycle, repeat: laps } : { repeat: laps, loop_points: path.waypoints.length };
    });
    this.onStatus(`Path ${pi + 1}: a loop driven ${laps} time${laps > 1 ? 's' : ''}. Lap times are in Charts & data; Play shows every lap.`);
  }

  toggleStop(hit) {
    const path = this.plan.paths[hit.path];
    if (alwaysStops(path, hit.index)) {
      this.onStatus('The first point always starts at rest and the last point always stops.');
      return;
    }
    if (path.waypoints[hit.index].actions?.length) {
      this.onStatus('The robot always stops here, because this point has an action. Remove the action first (Action tool) to roll through.');
      return;
    }
    this.commit(() => {
      const w = path.waypoints[hit.index];
      w.stop = !w.stop;
      if (path.cycle && hit.index === 0) {
        const after = hasExit(path) ? ' and before driving on' : '';
        this.onStatus(w.stop ? `Stop: the robot stops here at the end of every lap${after}.` : `Reach: the robot rolls through the start point from one lap into the next${after} (it still starts at rest).`);
        return;
      }
      this.onStatus(w.stop ? 'Stop: the robot comes to rest here, then accelerates to the next point.' : 'Reach: the robot rolls through this point, carrying its speed.');
    });
  }

  zonePoint(p, tol) {
    const q = this.clampToField(p);
    if (this.drawing?.kind !== 'zone') {
      if (this.drawing) this.finishDrawing();
      this.drawing = { kind: 'zone', points: [[q.x, q.y]] };
      this.onStatus('Zone started: click more corners, then click the first corner or press Enter.');
    } else {
      const [fx, fy] = this.drawing.points[0];
      if (this.drawing.points.length >= 3 && Math.hypot(q.x - fx, q.y - fy) < tol) this.finishDrawing();
      else this.drawing.points.push([q.x, q.y]);
    }
    this.redraw();
  }

  // ---------- Orientation (heading keys) ----------

  orientationDown(p, hit, tol) {
    let key = null;
    if (hit?.kind === 'waypoint' || hit?.kind === 'heading') key = hit;
    if (!key) {
      const near = this.nearestOnPaths(p, tol * 2);
      if (!near) return;
      const heading = this.headingAt(near);
      this.beginChange();
      const point = { id: newId('h'), segment: near.segment, u: near.u, heading_deg: Math.round(heading) };
      this.plan.paths[near.path].heading_points.push(point);
      key = { kind: 'heading', path: near.path, id: point.id };
      this.drag = { ...key, start: p, moved: true }; // a new key always saves
    } else {
      this.beginChange();
      this.drag = { ...key, start: p, moved: false };
      if (key.kind === 'waypoint' && this.plan.paths[key.path].waypoints[key.index].heading_deg == null) {
        this.setKeyHeading(key, Math.round(this.headingAt({ path: key.path, ...this.waypointPosition(key) })));
        this.drag.moved = true;
      }
    }
    this.selection = key;
    this.redraw();
  }

  keyPosition(key) {
    const path = this.plan.paths[key.path];
    if (key.kind === 'waypoint') return { ...path.waypoints[key.index] };
    const h = path.heading_points.find((k) => k.id === key.id);
    return pointAt(path, h.segment, h.u);
  }

  waypointPosition(key) {
    const path = this.plan.paths[key.path];
    const m = loopPoints(path);
    if (m && key.index >= m) return { segment: key.index, u: 1 }; // an exit point ends its segment
    const segment = Math.min(key.index, path.segments.length - 1);
    return { segment, u: key.index > segment ? 1 : 0 };
  }

  setKeyHeading(key, deg) {
    const path = this.plan.paths[key.path];
    if (key.kind === 'waypoint') path.waypoints[key.index].heading_deg = deg;
    else path.heading_points.find((k) => k.id === key.id).heading_deg = deg;
  }

  // Heading at a spot on a path, from the server's samples (falls back to 0 until they arrive).
  headingAt({ path, segment: drawn, u }) {
    const a = this.analysis[path];
    if (!a?.samples?.length) return 0;
    const segment = servedSegment(this.plan.paths[path], drawn);
    const start = a.segment_start_s[segment] ?? 0;
    const end = a.waypoint_s[segment + 1] ?? start;
    const s = start + u * (end - start);
    let best = a.samples[0];
    for (const sample of a.samples) if (Math.abs(sample.s - s) < Math.abs(best.s - s)) best = sample;
    return best.heading_deg;
  }

  alongDistance({ path, segment: drawn, u }) {
    const a = this.analysis[path];
    if (!a) return 0;
    const segment = servedSegment(this.plan.paths[path], drawn);
    const start = a.segment_start_s[segment] ?? 0;
    return start + u * ((a.waypoint_s[segment + 1] ?? start) - start);
  }

  // ---------- Delete ----------

  // Delete: the selected item; with whole = true (Shift+Delete) the whole path it belongs to.
  // With nothing selected, the trash button offers to clear the field (undo brings it back).
  deleteSelection(whole = false) {
    const sel = this.selection;
    if (!sel && this.actionTarget) return this.onStatus('To remove an action, use the 🗑 next to it in its box. To delete the point, pick it with Select first.');
    if (!sel) return this.clearAll();
    this.commit(() => {
      if (sel.kind === 'path' || (whole && sel.path != null)) {
        this.plan.paths.splice(sel.path, 1);
        this.analysis.splice(sel.path, 1);
      } else if (sel.kind === 'waypoint') removeWaypoint(this.plan, sel.path, sel.index);
      else if (sel.kind === 'heading') {
        const path = this.plan.paths[sel.path];
        path.heading_points = path.heading_points.filter((k) => k.id !== sel.id);
      } else if (sel.kind === 'control') {
        Object.assign(this.plan.paths[sel.path].segments[sel.segment], { type: 'straight', control: null });
      } else if (sel.kind === 'zone' || sel.kind === 'zoneVertex') {
        const zone = this.plan.zones[sel.zone];
        if (sel.kind === 'zoneVertex' && zone.polygon.length > 3) zone.polygon.splice(sel.vertex, 1);
        else this.plan.zones.splice(sel.zone, 1);
      }
    });
    this.selection = null;
    this.redraw();
  }

  clearAll() {
    const count = this.plan.paths.length + this.plan.zones.length;
    if (!count) return this.onStatus('Nothing to delete.');
    if (!window.confirm(`Delete all ${this.plan.paths.length} paths and ${this.plan.zones.length} zones in this plan? (Undo brings them back.)`)) return;
    this.commit(() => {
      this.plan.paths = [];
      this.plan.zones = [];
      this.analysis = [];
    });
    this.selection = null;
    this.redraw();
    this.onStatus('Cleared. Cmd/Ctrl+Z to undo.');
  }

  describeSelection() {
    const sel = this.selection;
    if (!sel) return this.onStatus(TOOLS[this.tool]);
    const texts = {
      waypoint: () => {
        const w = this.plan.paths[sel.path].waypoints[sel.index];
        return `Path ${sel.path + 1}, point ${sel.index + 1}: ${w.actions?.length ? w.actions.map((a) => actionName(a, this.rules)).join(', ') : w.stop ? 'Stop' : 'Reach'}${w.heading_deg != null ? `, facing ${w.heading_deg}°` : ''}. Drag to move, Delete to remove, Shift+Delete removes the whole path.`;
      },
      control: () => 'Curve handle: drag to bend the curve. Delete makes the segment straight.',
      heading: () => 'Heading point: Delete removes it. Use the Orientation tool to turn it.',
      zone: () => 'Defense zone: drag to move, Delete to remove.',
      zoneVertex: () => 'Zone corner: drag to move, Delete to remove the corner.',
      path: () => `Path ${sel.path + 1} selected: Delete removes the whole path.`,
    };
    this.onStatus(texts[sel.kind]());
  }

  // ---------- Keyboard ----------

  handleKey(e) {
    if (e.target.closest?.('input, select, textarea') || !this.plan) return;
    const mod = e.metaKey || e.ctrlKey;
    if (mod && e.key.toLowerCase() === 'z') {
      e.preventDefault();
      e.shiftKey ? this.redo() : this.undo();
    } else if (mod && e.key.toLowerCase() === 'y') {
      e.preventDefault();
      this.redo();
    } else if (e.key === 'Enter' && this.drawing) {
      this.finishDrawing();
    } else if (e.key === 'Escape') {
      if (this.drawing?.kind === 'zone') {
        this.drawing = null;
        this.onStatus('Zone cancelled.');
        this.redraw();
      } else if (this.drawing) this.finishDrawing();
      else {
        this.selection = null;
        this.setActionTarget(null);
      }
    } else if ((e.key === 'Delete' || e.key === 'Backspace') && this.selection) {
      e.preventDefault();
      this.deleteSelection(e.shiftKey);
    }
  }

  // ---------- Hit testing ----------

  hitTest(p, tol) {
    const near = (x, y, t = tol) => Math.hypot(p.x - x, p.y - y) <= t;
    const paths = this.plan.paths;
    for (let pi = paths.length - 1; pi >= 0; pi--) {
      const path = paths[pi];
      for (let i = path.waypoints.length - 1; i >= 0; i--) {
        if (near(path.waypoints[i].x, path.waypoints[i].y)) return { kind: 'waypoint', path: pi, index: i };
      }
      for (let s = 0; s < path.segments.length; s++) {
        const c = path.segments[s].control;
        if (path.segments[s].type === 'curve' && c && near(c[0], c[1])) return { kind: 'control', path: pi, segment: s };
      }
      for (const h of path.heading_points ?? []) {
        const at = pointAt(path, h.segment, h.u);
        if (near(at.x, at.y)) return { kind: 'heading', path: pi, id: h.id };
      }
    }
    for (let zi = this.plan.zones.length - 1; zi >= 0; zi--) {
      const poly = this.plan.zones[zi].polygon;
      for (let v = 0; v < poly.length; v++) if (near(poly[v][0], poly[v][1])) return { kind: 'zoneVertex', zone: zi, vertex: v };
    }
    for (let zi = this.plan.zones.length - 1; zi >= 0; zi--) {
      if (insidePolygon(p, this.plan.zones[zi].polygon)) return { kind: 'zone', zone: zi };
    }
    return null;
  }

  // Closest point on any path within `maxDist`: {path, segment, u, x, y, dist}.
  nearestOnPaths(p, maxDist = Infinity) {
    let best = null;
    this.plan.paths.forEach((path, pi) => {
      path.segments.forEach((seg, si) => {
        const pts = segmentPolyline(segmentStart(path, si), segmentEnd(path, si), seg);
        const lengths = cumulative(pts);
        const total = lengths.at(-1) || 1;
        for (let k = 0; k < pts.length - 1; k++) {
          const [ax, ay] = pts[k];
          const [bx, by] = pts[k + 1];
          const dx = bx - ax;
          const dy = by - ay;
          const len2 = dx * dx + dy * dy || 1e-12;
          const t = Math.max(0, Math.min(1, ((p.x - ax) * dx + (p.y - ay) * dy) / len2));
          const x = ax + t * dx;
          const y = ay + t * dy;
          const dist = Math.hypot(p.x - x, p.y - y);
          if (dist <= maxDist && (!best || dist < best.dist)) {
            best = { path: pi, segment: si, u: (lengths[k] + t * (lengths[k + 1] - lengths[k])) / total, x, y, dist };
          }
        }
      });
    });
    return best;
  }

  // ---------- Server: analysis and gray areas ----------

  scheduleAnalyze(delay = 150) {
    clearTimeout(this.analyzeTimer);
    this.analyzeTimer = setTimeout(() => this.analyze(), delay);
  }

  async analyze() {
    if (!this.plan || !this.robot) return;
    const id = ++this.analyzeRequest;
    const season = this.getSeason();
    try {
      const results = await Promise.all(this.plan.paths.map(async (path) => {
        if (path.waypoints.length < 2) return null;
        const response = await fetch(`/api/path/analyze?season=${season}`, {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ path, robot: this.robot, zones: this.plan.zones, auto: this.mode() === 'auto' ? { length_s: this.plan.auto_length_s ?? null } : null }),
        });
        return response.ok ? response.json() : null;
      }));
      if (id !== this.analyzeRequest) return;
      this.analysis = results;
      this.redraw();
      this.onAnalysis(this.summary());
    } catch (err) {
      this.onStatus(`Could not check the paths: ${err.message}`);
    }
  }

  summary() {
    return {
      name: this.plan.name,
      zones: this.plan.zones.length,
      paths: this.plan.paths.filter((path) => path.waypoints.length >= 2).map((path) => [path, this.plan.paths.indexOf(path)]).map(([path, i]) => ({
        number: i + 1,
        points: path.waypoints.length,
        stops: path.waypoints.filter((w, j) => stopsAt(path, j)).length,
        cycle: this.analysis[i]?.cycle ?? null,
        length_m: this.analysis[i]?.length_m ?? 0,
        time_s: this.analysis[i]?.motion?.time_s ?? null,
        action_time_s: this.analysis[i]?.motion?.action_time_s ?? 0,
        auto: this.analysis[i]?.auto ?? null,
        zone_delay_s: this.analysis[i]?.motion?.zone_delay_s ?? 0,
        collisions: this.analysis[i]?.collisions ?? [],
        metrics: this.analysis[i]?.metrics ?? [],
      })),
    };
  }

  // The heading the gray areas are drawn for: the robot under the pointer, else the selected key.
  grayHeading() {
    if (this.ghost) return this.ghost.heading;
    const sel = this.selection;
    if (sel?.kind === 'waypoint') return this.plan.paths[sel.path].waypoints[sel.index].heading_deg ?? 0;
    if (sel?.kind === 'heading') return this.plan.paths[sel.path].heading_points.find((k) => k.id === sel.id)?.heading_deg ?? 0;
    return 0;
  }

  scheduleGray(delay = 120) {
    if (!this.grayOn) return;
    const heading = Math.round(this.grayHeading());
    if (this.gray && this.gray.heading_deg === heading && !this.grayStale) return;
    clearTimeout(this.grayTimer);
    this.grayTimer = setTimeout(() => this.fetchGray(heading), delay);
  }

  async fetchGray(heading) {
    if (!this.robot) return;
    const id = ++this.grayRequest;
    const response = await fetch(`/api/gray-areas?season=${this.getSeason()}&heading=${heading}`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(this.robot),
    });
    if (id !== this.grayRequest || !response.ok || !this.grayOn) return;
    this.gray = await response.json();
    this.grayStale = false;
    this.onGrayHeading(Math.round(this.gray.heading_deg));
    this.drawGray();
  }

  markGrayStale() {
    this.grayStale = true;
    this.scheduleGray();
  }

  // ---------- Drawing on the field ----------

  robotSize() {
    const r = this.robot ?? { frame_length_in: 27, frame_width_in: 27, bumper_thickness_in: 3.25 };
    return {
      length: (r.frame_length_in + 2 * r.bumper_thickness_in) * IN,
      width: (r.frame_width_in + 2 * r.bumper_thickness_in) * IN,
    };
  }

  drawGray() {
    disposeChildren(this.grayGroup, { keepMaterials: true });
    if (!this.gray) return;
    if (!this.grayMaterial) {
      // The stencil keeps overlapping areas from stacking darker: each pixel is shaded once.
      // Light diagonal stripes, so the blocked area doesn't look like field shading.
      // ShapeGeometry's texture coordinates are field meters: 4 stripe tiles per meter.
      const c = Object.assign(document.createElement('canvas'), { width: 16, height: 16 });
      const g = c.getContext('2d');
      g.fillStyle = 'rgba(5,7,10,0.55)';
      g.fillRect(0, 0, 16, 16);
      g.strokeStyle = 'rgba(201,210,223,0.55)';
      g.lineWidth = 3;
      for (const k of [-16, 0, 16]) { g.beginPath(); g.moveTo(k, 16); g.lineTo(k + 16, 0); g.stroke(); }
      const texture = new THREE.CanvasTexture(c);
      texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
      texture.repeat.set(4, 4);
      this.grayMaterial = new THREE.MeshBasicMaterial({ map: texture, transparent: true, depthTest: false, depthWrite: false, side: THREE.DoubleSide });
      Object.assign(this.grayMaterial, {
        stencilWrite: true, stencilRef: 1,
        stencilFunc: THREE.NotEqualStencilFunc, stencilZPass: THREE.ReplaceStencilOp,
      });
    }
    const material = this.grayMaterial;
    for (const poly of [...this.gray.wall_bands, ...this.gray.polygons.map((p) => p.polygon)]) {
      this.grayGroup.add(layer(new THREE.Mesh(polygonGeometry(poly), material), LAYER.gray));
    }
  }

  redraw() {
    disposeChildren(this.group);
    for (const label of this.labels.children) label.material.dispose();
    this.labels.clear();
    if (!this.plan || !this.view.field) return;
    const mpp = this.view.metersPerPixel();
    const handle = Math.max(0.06, 6 * mpp);
    const lineWidth = Math.max(0.03, 3 * mpp);

    // Defense zones.
    this.plan.zones.forEach((zone, zi) => {
      const selected = this.selection?.zone === zi;
      this.add(new THREE.Mesh(polygonGeometry(zone.polygon), flatMaterial(0xd94141, 0.22)), LAYER.zone);
      this.add(outline(zone.polygon, selected ? 0xf2b632 : 0xff6b6b, true), LAYER.zone);
      if (this.tool === 'select') zone.polygon.forEach(([x, y]) => this.add(square(x, y, handle * 0.8, 0xff6b6b), LAYER.handle));
    });

    this.plan.paths.forEach((path, pi) => {
      // Segments, colored by speed mode.
      // Draw what the robot really drives (rounded corners) once the server has worked it out;
      // while dragging, draw the quick local shape so it follows the mouse instantly.
      const served = !this.drag && this.analysis[pi]?.samples;
      // Auto: where the robot is when time runs out. What comes after it is drawn faded.
      const stop = !this.drag && this.mode() === 'auto' ? this.analysis[pi]?.auto?.stop : null;
      path.segments.forEach((seg, si) => {
        let pts = segmentPolyline(segmentStart(path, si), segmentEnd(path, si), seg);
        let late = null; // the part auto has no time for
        if (served) {
          const sj = servedSegment(path, si); // a loop's segments: lap 1; exit segments: after the last lap
          const own = served.filter((p) => p.segment === sj);
          const next = served.find((p) => p.segment === sj + 1);
          if (next) own.push(next);
          if (own.length >= 2) {
            const xy = (list) => list.map((p) => [p.x, p.y]);
            pts = xy(own);
            if (stop && own.at(-1).s > stop.s) {
              const at = [stop.x, stop.y];
              const inTime = own.filter((p) => p.s <= stop.s);
              pts = inTime.length ? [...xy(inTime), at] : [];
              late = inTime.length ? [at, ...xy(own.slice(inTime.length))] : xy(own);
            }
          }
        }
        const mode = SPEED_MODES[seg.speed_mode] ?? SPEED_MODES.normal;
        if (this.selection?.kind === 'path' && this.selection.path === pi) {
          this.add(new THREE.Mesh(ribbon(late ? [...pts, ...late] : pts, lineWidth * 3.2), flatMaterial(0xf2b632, 0.6)), LAYER.path);
        }
        if (pts.length > 1) this.add(new THREE.Mesh(ribbon(pts, lineWidth * mode.width), flatMaterial(mode.color, 0.95)), LAYER.path);
        if (late?.length > 1) this.add(new THREE.Mesh(ribbon(late, lineWidth * mode.width), flatMaterial(mode.color, FADED)), LAYER.path);
        if (seg.type === 'curve' && seg.control && ['select', 'curve'].includes(this.tool)) {
          const [cx, cy] = seg.control;
          const a = segmentStart(path, si);
          const b = segmentEnd(path, si);
          this.add(outline([[a.x, a.y], [cx, cy], [b.x, b.y]], 0x9aa4b2, false), LAYER.handle);
          this.add(diamond(cx, cy, handle, this.isSelected('control', pi, si) ? 0xf2b632 : 0xe6e9ef), LAYER.handle);
        }
      });

      // Collisions, in red over the path.
      for (const hit of this.analysis[pi]?.collisions ?? []) {
        const pts = this.analysis[pi].samples.filter((s) => s.s >= hit.s_start - 1e-6 && s.s <= hit.s_end + 1e-6).map((s) => [s.x, s.y]);
        if (pts.length === 1) pts.push([pts[0][0] + 1e-3, pts[0][1]]);
        if (!pts.length) continue;
        // A wide red band with dashes on top, plus a warning triangle where the trouble starts.
        this.add(new THREE.Mesh(ribbon(pts, lineWidth * 4), flatMaterial(0xff2d2d, 0.45)), LAYER.collision);
        this.add(new THREE.Mesh(ribbon(dashes(pts, 8 * mpp, 5 * mpp), lineWidth * 1.6, true), flatMaterial(0xff2d2d, 1)), LAYER.handle);
        const [wx, wy] = pts[0];
        const r = handle * 2;
        this.add(new THREE.Mesh(polygonGeometry([[wx, wy + r], [wx - r * 0.9, wy - r * 0.6], [wx + r * 0.9, wy - r * 0.6]]), flatMaterial(0xff2d2d, 1)), LAYER.handle);
      }

      // Where to stop speeding up (green bar) and where to start braking (red bar).
      for (const e of this.analysis[pi]?.motion?.events ?? []) {
        const color = e.to === 'brake' ? 0xff4d4d : e.from === 'accel' ? 0x3ecf8e : null;
        if (color == null || (stop && e.s > stop.s)) continue;
        const sample = this.analysis[pi].samples.find((s) => s.s >= e.s) ?? e;
        const angle = Math.atan2(sample.y - e.y, sample.x - e.x) || this.pathAngle(pi, e.s);
        const half = lineWidth * 3.2;
        const nx = -Math.sin(angle) * half;
        const ny = Math.cos(angle) * half;
        this.add(new THREE.Mesh(ribbon([[e.x - nx, e.y - ny], [e.x + nx, e.y + ny]], lineWidth * 1.3), flatMaterial(color, 1)), LAYER.handle);
      }

      // Robot outlines where the heading is set, and at the start.
      const size = this.robotSize();
      const start = path.waypoints[0];
      const startHeading = this.analysis[pi]?.samples?.[0]?.heading_deg ?? start.heading_deg ?? 0;
      this.add(robotOutline(start.x, start.y, startHeading, size, 0xe6e9ef, 0.7), LAYER.robot);
      path.waypoints.forEach((w, i) => {
        if (i > 0 && w.heading_deg != null) this.add(robotOutline(w.x, w.y, w.heading_deg, size, 0xf2b632, 0.55), LAYER.robot);
      });
      for (const h of path.heading_points ?? []) {
        const at = pointAt(path, h.segment, h.u);
        this.add(robotOutline(at.x, at.y, h.heading_deg, size, 0xf2b632, 0.55), LAYER.robot);
        this.add(circle(at.x, at.y, handle * 0.75, this.isSelected('heading', pi, h.id) ? 0xffffff : 0xf2b632), LAYER.handle);
      }

      // Waypoints: square = Stop, ring = Reach.
      path.waypoints.forEach((w, i) => {
        const stops = stopsAt(path, i);
        const target = this.actionTarget?.waypoint === w.id && this.actionTarget.path === path.id;
        const color = target || this.isSelected('waypoint', pi, i) ? 0xf2b632 : 0xffffff;
        this.add(stops ? square(w.x, w.y, handle * 1.1, color) : ring(w.x, w.y, handle, color), LAYER.handle);
        this.addActionLabel(path, pi, w);
      });
      if (stop) {
        this.add(ring(stop.x, stop.y, handle * 1.5, 0xff4d4d), LAYER.handle);
        this.addLabel(`Auto ends (${seconds(this.analysis[pi].auto.length_s)})`, stop, { color: '--bad', below: true });
      }
      // Broken rules, where they happen.
      for (const c of (!this.drag && this.mode() === 'auto' && this.analysis[pi]?.auto?.checks) || []) {
        if ((c.level === 'foul' || ['climb_at', 'pieces'].includes(c.id)) && c.x != null) this.addLabel(`⚠ ${FOUL_LABEL[c.id] ?? 'Rule'}`, c, { color: '--bad', below: true });
      }
      // A loop's start: a gold ring around its first point (laps start and end here).
      if (path.cycle) this.add(ring(path.waypoints[0].x, path.waypoints[0].y, handle * 2, 0xf2b632), LAYER.handle);
    });

    // Joining paths: a big gold ring where the two paths will meet.
    if (this.mergeTarget) this.add(ring(this.mergeTarget.at.x, this.mergeTarget.at.y, handle * 2.6, 0xf2b632), LAYER.handle);

    // Rubber band while drawing.
    const p = this.hoverPoint;
    if (this.drawing?.kind === 'path' && p) {
      const drawn = this.plan.paths[this.drawing.path];
      const last = drawn && tail(drawn);
      if (last) this.add(outline([[last.x, last.y], [p.x, p.y]], 0xe6e9ef, false, 0.6), LAYER.handle);
    }
    if (this.drawing?.kind === 'zone') {
      const pts = p ? [...this.drawing.points, [p.x, p.y]] : this.drawing.points;
      this.add(outline(pts, 0xff6b6b, false), LAYER.handle);
      this.drawing.points.forEach(([x, y]) => this.add(square(x, y, handle * 0.8, 0xff6b6b), LAYER.handle));
    }

    // The robot under the pointer (Orientation tool).
    if (this.ghost) {
      const size = this.robotSize();
      const corners = footprint(this.ghost.x, this.ghost.y, this.ghost.heading, size.length, size.width);
      this.add(new THREE.Mesh(polygonGeometry(corners), flatMaterial(0xf2b632, 0.25)), LAYER.ghost);
      this.add(robotOutline(this.ghost.x, this.ghost.y, this.ghost.heading, size, 0xf2b632, 1), LAYER.ghost);
      // Turning ring: drag around it to set which way the robot faces.
      const r = Math.hypot(size.length, size.width) / 2 + handle;
      const turn = new THREE.Mesh(new THREE.RingGeometry(r, r + handle * 0.5, 64), flatMaterial(0xf2b632, 0.5));
      turn.position.set(this.ghost.x, this.ghost.y, 0);
      const holder = new THREE.Group();
      holder.add(turn);
      this.add(holder, LAYER.ghost);
    }
  }

  // What the robot does at a point, next to it. In auto, what it never gets to is crossed out.
  addActionLabel(path, pi, w) {
    if (!w.actions?.length) return;
    const results = this.mode() === 'auto' ? this.analysis[pi]?.auto?.actions : null;
    const lines = w.actions.map((a) => {
      const mine = results?.filter((r) => r.id === a.id) ?? [];
      const missed = mine.length > 0 && !mine.some((r) => r.status === 'done');
      return { missed, text: `${missed ? '✕ ' : ''}${actionName(a, this.rules, { short: true })} · ${seconds(a.seconds)}` };
    });
    this.addLabel(lines.map((l) => l.text).join('\n'), w, { faded: lines.every((l) => l.missed) });
  }

  // Text that stays the same size on screen when you zoom (a picture of the text on a sprite).
  addLabel(text, at, { color = '--text', below = false, faded = false } = {}) {
    const key = [text, cssColor(color), cssColor('--panel')].join('|');
    if (!this.labelTextures.has(key)) {
      if (this.labelTextures.size > 200) { // typing seconds makes many: start over now and then
        for (const t of this.labelTextures.values()) t.dispose();
        this.labelTextures.clear();
      }
      this.labelTextures.set(key, textTexture(text, cssColor(color) || '#ffffff', cssColor('--panel') || '#1b2029', cssColor('--border') || '#2f3846'));
    }
    const texture = this.labelTextures.get(key);
    const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: texture, transparent: true, opacity: faded ? 0.55 : 1, depthTest: false, depthWrite: false }));
    const mpp = this.view.metersPerPixel();
    const { width, height } = texture.userData;
    sprite.scale.set(width * mpp, height * mpp, 1);
    // Above the point (or below it); moved further out while it would cover another label.
    const [w, h] = [width * mpp, height * mpp];
    const step = below ? -1 : 1;
    let y = at.y + step * (14 * mpp + h / 2);
    const taken = this.labels.children.map((o) => ({ x: o.position.x, y: o.position.y, w: o.scale.x, h: o.scale.y }));
    const covers = (o) => Math.abs(o.x - at.x) < (o.w + w) / 2 && Math.abs(o.y - y) < (o.h + h) / 2 - 1e-9;
    for (let hit = taken.find(covers), n = 0; hit && n < 20; hit = taken.find(covers), n++) y = hit.y + step * ((hit.h + h) / 2 + 2 * mpp);
    sprite.position.set(at.x, y, Z);
    this.labels.add(sprite);
  }

  // Direction of travel on path pi at distance s (for drawing the event bars across the path).
  pathAngle(pi, s) {
    const samples = this.analysis[pi]?.samples ?? [];
    const i = samples.findIndex((p) => p.s >= s);
    const a = samples[Math.max(0, i - 1)];
    const b = samples[Math.min(samples.length - 1, i + 1)];
    return a && b ? Math.atan2(b.y - a.y, b.x - a.x) : 0;
  }

  isSelected(kind, path, key) {
    const s = this.selection;
    if (!s || s.kind !== kind || s.path !== path) return false;
    return kind === 'waypoint' ? s.index === key : kind === 'control' ? s.segment === key : s.id === key;
  }

  add(object, order) {
    layer(object, order);
    this.drape(object);
    // Zone areas are one big flat shape that can't follow a BUMP, so they always show through.
    this.group.add(order === LAYER.zone && object.isMesh ? object : fadeBehind(object));
  }

  // Lay a drawing on the ground: over a BUMP or CHARGE STATION it follows the surface, so the part
  // the robot drives over isn't hidden inside it. Called again while a CHARGE STATION tips.
  drape(object = this.group) {
    const ground = this.view.ground ?? [];
    if (!ground.length) return;
    const at = new THREE.Vector3();
    object.updateMatrixWorld(true);
    object.traverse((o) => {
      if (!o.geometry || o.userData.faint) return; // the faint copy shares its geometry
      const position = o.geometry.getAttribute('position');
      let moved = false;
      for (let i = 0; i < position.count; i++) {
        at.fromBufferAttribute(position, i).applyMatrix4(o.matrixWorld);
        const z = surfaceHeight(ground, at.x, at.y);
        if (Math.abs(z - position.getZ(i)) < 1e-6) continue;
        position.setZ(i, z);
        moved = true;
      }
      if (!moved) return;
      position.needsUpdate = true;
      o.geometry.boundingSphere = null;
    });
  }
}

// ---------- Plan helpers ----------

function makeWaypoint(q, stop, heading = null) {
  return { id: newId('w'), x: q.x, y: q.y, stop, heading_deg: heading };
}

// Does the robot come to rest at point i? (Stop, an action to do, or an end of the path.)
function stopsAt(path, i) {
  const w = path.waypoints[i];
  return Boolean(w.stop || w.actions?.length || alwaysStops(path, i));
}

function makeSegment(type, a, b) {
  if (type === 'straight') return { type, speed_mode: DEFAULT_SPEED, control: null };
  // Start the curve bent a little to the left of the straight line; drag the handle to shape it.
  const mx = (a.x + b.x) / 2;
  const my = (a.y + b.y) / 2;
  const len = Math.hypot(b.x - a.x, b.y - a.y) || 1;
  const bend = 0.3 * len;
  return { type, speed_mode: DEFAULT_SPEED, control: [mx - ((b.y - a.y) / len) * bend, my + ((b.x - a.x) / len) * bend] };
}

// ---------- Loops (cycle paths): the one place that knows which points a segment joins ----------
// Plan format (sim/path.py docstring, segment_ends): waypoints 0..m-1 are the loop, segment m-1
// runs back to waypoint 0; waypoints m.. are the exit, driven once after the last lap: segment m
// runs from waypoint 0 to waypoint m, each later segment j from waypoint j-1 to waypoint j.

// A version 1 plan (loops had no loop_points: the whole path was the loop) as version 2.
// What the server said went wrong; 412 = another tab changed the plan first.
async function planError(response) {
  const error = new Error((await response.json()).detail);
  error.conflict = response.status === 412;
  return error;
}

function upgradePlan(plan) {
  for (const path of plan.paths ?? []) {
    if (path.cycle && path.cycle.loop_points == null) path.cycle.loop_points = path.waypoints.length;
  }
  return { ...plan, format_version: PLAN_FORMAT };
}

// How many points form the loop (0 for an ordinary path).
function loopPoints(path) {
  return path.cycle ? (path.cycle.loop_points ?? path.waypoints.length) : 0;
}

function hasExit(path) {
  const m = loopPoints(path);
  return m > 0 && m < path.waypoints.length;
}

// Indexes of the waypoints where segment si starts and ends.
function segmentEnds(path, si) {
  const m = loopPoints(path);
  if (!m || si < m - 1) return [si, si + 1];
  if (si === m - 1) return [si, 0];
  return [si === m ? 0 : si - 1, si];
}

function segmentStart(path, si) {
  return path.waypoints[segmentEnds(path, si)[0]];
}

function segmentEnd(path, si) {
  return path.waypoints[segmentEnds(path, si)[1]];
}

// The point drawing continues from: the end of the path, or for a loop without an exit its start.
function tail(path) {
  return path.cycle && !hasExit(path) ? path.waypoints[0] : path.waypoints.at(-1);
}

// The server unrolls loops (sim/path.expand_cycle): drawn segment si is served segment si (lap 1)
// in the loop, and laps x m + (si - m) in the exit.
function servedSegment(path, si) {
  const m = loopPoints(path);
  return !m || si < m ? si : path.cycle.repeat * m + si - m;
}

// The first point starts at rest; the path's last point ends at rest (for a loop without an
// exit that is its first point again).
function alwaysStops(path, i) {
  return i === 0 || (i === path.waypoints.length - 1 && (!path.cycle || hasExit(path)));
}

// Close a path: if it already ends (nearly) where it started, that last point becomes the
// first point; otherwise add a segment back to the start, of the same kind as the last one.
function closeLoop(path, snap) {
  const first = path.waypoints[0];
  const last = path.waypoints.at(-1);
  if (path.waypoints.length > 2 && Math.hypot(last.x - first.x, last.y - first.y) < snap) {
    path.waypoints.pop(); // its segment now ends at the first point
    // What the robot did there happens when it comes back, not before lap 1.
    if (last.actions) first.actions = [...last.actions.map((a) => ({ ...a, at_start: false })), ...(first.actions ?? [])];
  } else {
    const type = path.segments.at(-1)?.type ?? 'straight';
    path.segments.push({ ...makeSegment(type, last, first), speed_mode: path.segments.at(-1)?.speed_mode ?? DEFAULT_SPEED });
  }
}

function openLoop(path) {
  const m = loopPoints(path);
  if (hasExit(path)) {
    // Keep everything: the loop is driven once, back to a copy of its start, then the exit.
    // No segment moves (segment m - 1 now ends at the copy, segment m starts there).
    const start = path.waypoints[0];
    const copy = { ...start, id: newId('w'), heading_deg: start.heading_deg };
    if (start.actions) {
      // Before driving: only what also happened before lap 1. Back at the start: all of it.
      copy.actions = start.actions.map(({ at_start, ...a }) => ({ ...a, id: newId('a') }));
      const before = start.actions.filter((a) => a.at_start !== false);
      if (before.length) start.actions = before;
      else delete start.actions;
    }
    path.waypoints.splice(m, 0, copy);
    delete path.cycle;
    return;
  }
  const closing = path.segments.length - 1;
  path.segments.pop();
  path.heading_points = (path.heading_points ?? []).filter((h) => h.segment !== closing);
  delete path.cycle;
  path.waypoints.at(-1).stop = true;
}

function removeWaypoint(plan, pi, index) {
  const path = plan.paths[pi];
  const n = path.waypoints.length;
  if (n <= 2) {
    plan.paths.splice(pi, 1);
    return;
  }
  if (path.cycle) {
    removeLoopWaypoint(path, index);
    return;
  }
  // Removing a middle point joins its two segments into one (the earlier one is kept);
  // removing an end point drops the segment that led to it. Heading points on the changed
  // segments are dropped, later ones shift down by one segment.
  const dropSeg = index === 0 ? 0 : index === n - 1 ? n - 2 : index;
  const mergedSeg = index === 0 || index === n - 1 ? -1 : index - 1;
  path.heading_points = (path.heading_points ?? [])
    .filter((h) => h.segment !== dropSeg && h.segment !== mergedSeg)
    .map((h) => (h.segment > dropSeg ? { ...h, segment: h.segment - 1 } : h));
  path.waypoints.splice(index, 1);
  path.segments.splice(dropSeg, 1);
  if (index === 0) path.waypoints[0].stop = true;
}

// Removing a point from a loop path (see the loop helpers above for the format).
function removeLoopWaypoint(path, index) {
  const n = path.waypoints.length;
  const m = loopPoints(path);
  const heads = path.heading_points ?? [];
  if (index >= m) {
    // An exit point. The last one drops the segment to it; a middle one joins its two segments
    // (the first is kept and now ends at the next point).
    const drop = index === n - 1 ? [index] : [index, index + 1];
    path.heading_points = heads.filter((h) => !drop.includes(h.segment))
      .map((h) => (h.segment > drop.at(-1) ? { ...h, segment: h.segment - 1 } : h));
    path.waypoints.splice(index, 1);
    path.segments.splice(drop.at(-1), 1);
    return;
  }
  if (m <= 2) {
    // Only one loop point would be left: no loop any more. The rest (the exit) is an ordinary
    // path from the point that's left.
    const keep = path.waypoints[index === 0 ? 1 : 0];
    path.heading_points = heads.filter((h) => h.segment >= m).map((h) => ({ ...h, segment: h.segment - m }));
    path.waypoints = [keep, ...path.waypoints.slice(m)];
    path.segments = path.segments.slice(m);
    path.waypoints[0].stop = true;
    delete path.cycle;
    return;
  }
  // A loop point: join the segments on each side of it (the one before it is kept). Removing the
  // start also reshapes the first exit segment, so its heading points go too.
  const before = (index - 1 + m) % m;
  const reshaped = index === 0 && m < n ? m : -1;
  path.heading_points = heads.filter((h) => h.segment !== index && h.segment !== before && h.segment !== reshaped)
    .map((h) => (h.segment > index ? { ...h, segment: h.segment - 1 } : h));
  path.waypoints.splice(index, 1);
  path.segments.splice(index, 1);
  path.cycle.loop_points = m - 1;
  if (index === 0) path.waypoints[0].stop = true; // the new start begins at rest
}

// Points along one segment (a quadratic Bezier for curves, as in sim/path.py).
function segmentPolyline(a, b, seg) {
  if (seg.type !== 'curve' || !seg.control) return [[a.x, a.y], [b.x, b.y]];
  const [cx, cy] = seg.control;
  const pts = [];
  for (let i = 0; i <= CURVE_DRAW_STEPS; i++) {
    const t = i / CURVE_DRAW_STEPS;
    const k0 = (1 - t) * (1 - t);
    const k1 = 2 * (1 - t) * t;
    const k2 = t * t;
    pts.push([k0 * a.x + k1 * cx + k2 * b.x, k0 * a.y + k1 * cy + k2 * b.y]);
  }
  return pts;
}

function cumulative(pts) {
  const out = [0];
  for (let i = 1; i < pts.length; i++) out.push(out[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  return out;
}

// The point a fraction u of the way along a segment, by length.
function pointAt(path, segment, u) {
  const pts = segmentPolyline(segmentStart(path, segment), segmentEnd(path, segment), path.segments[segment]);
  const lengths = cumulative(pts);
  const target = u * lengths.at(-1);
  for (let i = 1; i < pts.length; i++) {
    if (lengths[i] >= target) {
      const f = lengths[i] === lengths[i - 1] ? 0 : (target - lengths[i - 1]) / (lengths[i] - lengths[i - 1]);
      return { x: pts[i - 1][0] + f * (pts[i][0] - pts[i - 1][0]), y: pts[i - 1][1] + f * (pts[i][1] - pts[i - 1][1]) };
    }
  }
  return { x: pts.at(-1)[0], y: pts.at(-1)[1] };
}

function insidePolygon(p, poly) {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i];
    const [xj, yj] = poly[j];
    if ((yi > p.y) !== (yj > p.y) && p.x < ((xj - xi) * (p.y - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

function footprint(x, y, headingDeg, length, width) {
  const c = Math.cos((headingDeg * Math.PI) / 180);
  const s = Math.sin((headingDeg * Math.PI) / 180);
  return [[length / 2, width / 2], [-length / 2, width / 2], [-length / 2, -width / 2], [length / 2, -width / 2]]
    .map(([dx, dy]) => [x + c * dx - s * dy, y + s * dx + c * dy]);
}

function cleanName(typed) {
  return typed.replace(/[^A-Za-z0-9 _-]/g, '').replace(/\s+/g, ' ').trim().slice(0, 60);
}

function formatLength(m) {
  const u = units();
  return u.length.unit === 'cm' ? `${m.toFixed(2)} m` : `${(m * 3.28084).toFixed(1)} ft`;
}

// ---------- three.js helpers (everything flat, drawn on top, field coordinates) ----------

function flatMaterial(color, opacity = 1) {
  return new THREE.MeshBasicMaterial({ color, transparent: true, opacity, depthTest: false, depthWrite: false, side: THREE.DoubleSide });
}

function layer(object, order) {
  object.renderOrder = 10 + order;
  object.position.z = Z;
  return object;
}

// 3D only: where a field element is in front, draw just a faint copy, so paths don't hide the shape
// of the HUB or a TRENCH. In 2D (seen straight down) everything stays on top at full strength.
const BEHIND_OPACITY = 0.18;
function fadeBehind(object) {
  const drawn = [];
  object.traverse((o) => { if (o.material) drawn.push(o); });
  for (const o of drawn) {
    const faint = o.clone(false);
    faint.userData.faint = true;
    faint.position.set(0, 0, 0);
    faint.rotation.set(0, 0, 0);
    faint.scale.set(1, 1, 1);
    faint.material = o.material.clone();
    faint.material.opacity *= BEHIND_OPACITY;
    faint.material.depthTest = true;
    o.onBeforeRender = (renderer, scene, camera) => { o.material.depthTest = Boolean(camera.isPerspectiveCamera); };
    faint.onBeforeRender = (renderer, scene, camera) => {
      faint.material.depthFunc = camera.isPerspectiveCamera ? THREE.GreaterDepth : THREE.NeverDepth;
    };
    o.add(faint);
  }
  return object;
}

function disposeChildren(group, { keepMaterials = false } = {}) {
  for (const child of group.children) {
    child.traverse((o) => {
      o.geometry?.dispose();
      if (!keepMaterials) o.material?.dispose();
    });
  }
  group.clear();
}

// Lines of text on a rounded box, drawn at twice the size so it stays sharp. userData: size in css px.
function textTexture(text, color, background, border) {
  const lines = text.split('\n');
  const canvas = document.createElement('canvas');
  const g = canvas.getContext('2d');
  const font = '600 12px -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif';
  g.font = font;
  const width = Math.ceil(Math.max(...lines.map((l) => g.measureText(l).width))) + 14;
  const height = lines.length * 16 + 6;
  canvas.width = width * 2;
  canvas.height = height * 2;
  g.scale(2, 2);
  g.font = font;
  g.textBaseline = 'middle';
  g.fillStyle = background;
  g.strokeStyle = border;
  g.beginPath();
  g.roundRect(0.5, 0.5, width - 1, height - 1, 5);
  g.fill();
  g.stroke();
  g.fillStyle = color;
  lines.forEach((l, i) => g.fillText(l, 7, 3 + 16 * i + 8.5));
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.userData = { width, height };
  return texture;
}

function polygonGeometry(points) {
  return new THREE.ShapeGeometry(new THREE.Shape(points.map(([x, y]) => new THREE.Vector2(x, y))));
}

// Pieces of a polyline: `on` meters drawn, `off` meters skipped, as pairs of points.
function dashes(pts, on, off) {
  const out = [];
  let drawn = 0;
  let drawing = true;
  for (let i = 0; i < pts.length - 1; i++) {
    let [ax, ay] = pts[i];
    const [bx, by] = pts[i + 1];
    let left = Math.hypot(bx - ax, by - ay);
    while (left > 1e-9) {
      const step = Math.min(left, (drawing ? on : off) - drawn);
      const f = step / left;
      const nx = ax + (bx - ax) * f;
      const ny = ay + (by - ay) * f;
      if (drawing) out.push([ax, ay], [nx, ny]);
      [ax, ay] = [nx, ny];
      left -= step;
      drawn += step;
      if (drawn >= (drawing ? on : off) - 1e-9) { drawing = !drawing; drawn = 0; }
    }
  }
  return out;
}

// The same polyline with a point at least every 4 cm, so it can bend over a BUMP (drape).
function closeSpaced(pts) {
  const out = pts.slice(0, 1);
  for (let i = 1; i < pts.length; i++) {
    const [[ax, ay], [bx, by]] = [pts[i - 1], pts[i]];
    const n = Math.max(1, Math.ceil(Math.hypot(bx - ax, by - ay) / 0.04));
    for (let k = 1; k <= n; k++) out.push(k === n ? pts[i] : [ax + ((bx - ax) * k) / n, ay + ((by - ay) * k) / n]);
  }
  return out;
}

// A flat strip of the given width along a polyline (or along separate pieces: pairs of points).
function ribbon(pts, width, pieces = false) {
  if (pieces) {
    const geometries = [];
    const positions = [];
    for (let i = 0; i + 1 < pts.length; i += 2) {
      const g = ribbon([pts[i], pts[i + 1]], width);
      positions.push(...g.getAttribute('position').array);
      g.dispose();
    }
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
    return geometry;
  }
  pts = closeSpaced(pts);
  const positions = [];
  const half = width / 2;
  const normals = pts.map((_, i) => {
    const [ax, ay] = pts[Math.max(0, i - 1)];
    const [bx, by] = pts[Math.min(pts.length - 1, i + 1)];
    const len = Math.hypot(bx - ax, by - ay) || 1;
    return [-(by - ay) / len, (bx - ax) / len];
  });
  for (let i = 0; i < pts.length - 1; i++) {
    const [ax, ay] = pts[i];
    const [bx, by] = pts[i + 1];
    const [nax, nay] = normals[i];
    const [nbx, nby] = normals[i + 1];
    const a1 = [ax + nax * half, ay + nay * half, 0];
    const a2 = [ax - nax * half, ay - nay * half, 0];
    const b1 = [bx + nbx * half, by + nby * half, 0];
    const b2 = [bx - nbx * half, by - nby * half, 0];
    positions.push(...a1, ...a2, ...b1, ...b1, ...a2, ...b2);
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  return geometry;
}

function outline(points, color, closed, opacity = 1) {
  const pts = closeSpaced(closed ? [...points, points[0]] : points).map(([x, y]) => new THREE.Vector3(x, y, 0));
  const geometry = new THREE.BufferGeometry().setFromPoints(pts);
  const material = new THREE.LineBasicMaterial({ color, transparent: true, opacity, depthTest: false, depthWrite: false });
  return closed ? new THREE.LineLoop(geometry, material) : new THREE.Line(geometry, material);
}

function square(x, y, size, color) {
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(size * 2, size * 2), flatMaterial(color));
  mesh.position.set(x, y, 0);
  const group = new THREE.Group();
  group.add(mesh);
  return group;
}

function circle(x, y, r, color) {
  const mesh = new THREE.Mesh(new THREE.CircleGeometry(r, 20), flatMaterial(color));
  mesh.position.set(x, y, 0);
  const group = new THREE.Group();
  group.add(mesh);
  return group;
}

function ring(x, y, r, color) {
  const group = new THREE.Group();
  const fill = new THREE.Mesh(new THREE.CircleGeometry(r * 0.62, 20), flatMaterial(0x1b2029));
  const edge = new THREE.Mesh(new THREE.RingGeometry(r * 0.62, r * 1.05, 24), flatMaterial(color));
  fill.position.set(x, y, 0);
  edge.position.set(x, y, 0);
  edge.renderOrder = 1;
  group.add(fill, edge);
  return group;
}

function diamond(x, y, r, color) {
  return new THREE.Mesh(polygonGeometry([[x + r, y], [x, y + r], [x - r, y], [x, y - r]]), flatMaterial(color));
}

// Robot rectangle plus a triangle showing which way the front faces.
function robotOutline(x, y, headingDeg, size, color, opacity) {
  const group = new THREE.Group();
  const corners = footprint(x, y, headingDeg, size.length, size.width);
  group.add(outline(corners, color, true, opacity));
  const c = Math.cos((headingDeg * Math.PI) / 180);
  const s = Math.sin((headingDeg * Math.PI) / 180);
  const tip = [x + c * size.length * 0.45, y + s * size.length * 0.45];
  const side = size.width * 0.18;
  const back = size.length * 0.15;
  const left = [x + c * back - s * side, y + s * back + c * side];
  const right = [x + c * back + s * side, y + s * back - c * side];
  group.add(new THREE.Mesh(polygonGeometry([tip, left, right]), flatMaterial(color, opacity)));
  return group;
}
