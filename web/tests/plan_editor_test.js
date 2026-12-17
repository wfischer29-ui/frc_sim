// Drives the drawing tools like a person would (clicks, drags, keys) against a fake field
// and a fake server, and checks the plan that comes out. Run by tests/test_browser.py.

import * as THREE from 'three';
import { PlanEditor } from '/js/plan_editor.js';
import { climbables, restPose, surfaceHeight } from '/js/ground.js';
import { renderPlanSummary } from '/js/plan_summary_view.js';
import { ChartsView, lapSpans, ticks, valueAt } from '/js/charts_view.js';

const results = [];
const check = (name, ok, detail = '') => results.push(`${ok ? 'PASS' : 'FAIL'} ${name}${ok ? '' : ` ${detail}`}`);

// ---------- Fake server ----------
const saved = {};
const puts = [];
const versions = {}; // like sim/plans.py: a save must be based on the latest version
let versionCount = 0;
let slowSave = 0; // ms a save takes
const saveAs = (name, plan) => { saved[name] = plan; versions[name] = `v${++versionCount}`; };
window.fetch = async (url, options = {}) => {
  const u = new URL(url, location.href);
  const reply = (body, status = 200, etag = null) => ({ ok: status < 400, status, json: async () => body, headers: new Headers(etag ? { ETag: etag } : {}) });
  const name = decodeURIComponent(u.pathname.split('/').pop());
  if (u.pathname === '/api/plans') return reply(Object.keys(saved).map((n) => ({ name: n })));
  if (u.pathname.startsWith('/api/plans/')) {
    const match = options.headers?.['If-Match'];
    if ((match && match !== versions[name]) || (options.headers?.['If-None-Match'] && saved[name])) return reply({ detail: 'conflict' }, 412);
    if (options.method === 'PUT') {
      if (slowSave) await new Promise((r) => setTimeout(r, slowSave));
      saveAs(name, JSON.parse(options.body));
      puts.push(name);
      return reply({ saved: name }, 200, versions[name]);
    }
    if (options.method === 'DELETE') { delete saved[name]; delete versions[name]; return reply({ deleted: true }); }
    return saved[name] ? reply(JSON.parse(JSON.stringify(saved[name])), 200, versions[name]) : reply({ detail: 'missing' }, 404);
  }
  if (u.pathname === '/api/path/analyze') {
    return reply({ length_m: 1, samples: [{ x: 0, y: 0, s: 0, heading_deg: 0 }], segment_start_s: [0], waypoint_s: [0, 1], collisions: [] });
  }
  if (u.pathname === '/api/gray-areas') return reply({ heading_deg: 0, polygons: [], wall_bands: [] });
  throw new Error(`unexpected fetch ${url}`);
};

// ---------- Fake field view: 16 x 8 m field, 100 px per meter ----------
const view = {
  overlay: new THREE.Group(),
  field: { size: { length: 16, width: 8 } },
  renderer: { domElement: document.createElement('canvas') },
  metersPerPixel: () => 0.01,
};
let conflict = null;
const editor = new PlanEditor(view, { getSeason: () => '2026', onConflict: (c) => { conflict = c; } });
const plan = () => editor.plan;
const path = (i = 0) => editor.plan.paths[i];
const ev = { shiftKey: false };
const click = (x, y) => {
  editor.handlePointer({ type: 'down', point: { x, y }, event: ev });
  editor.handlePointer({ type: 'up', point: { x, y }, event: ev });
};
const drag = (from, to) => {
  editor.handlePointer({ type: 'down', point: from, event: ev });
  editor.handlePointer({ type: 'move', point: { x: (from.x + to.x) / 2, y: (from.y + to.y) / 2 }, event: ev });
  editor.handlePointer({ type: 'move', point: to, event: ev });
  editor.handlePointer({ type: 'up', point: to, event: ev });
};
const key = (k, extra = {}) => window.dispatchEvent(new KeyboardEvent('keydown', { key: k, ...extra }));
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
// A path's end: its last point, or for a loop with no exit its start (as plan_editor.js tail()).
const tailOf = (p) => (p.cycle && p.cycle.loop_points === p.waypoints.length ? p.waypoints[0] : p.waypoints.at(-1));

try {
  await editor.start();
  check('starts with a new empty plan', plan().name === 'My plan' && plan().paths.length === 0);
  editor.setRobot({ frame_length_in: 27, frame_width_in: 27, bumper_thickness_in: 3.25 });

  // Point to point: three clicks, then Enter.
  editor.setTool('straight');
  click(1, 1); click(4, 1); click(6, 3);
  key('Enter');
  check('three points make a path', path().waypoints.length === 3 && path().segments.length === 2);
  check('drawing finished', editor.drawing === null);
  check('middle point defaults to Reach, ends stop',
    path().waypoints[1].stop === false && path().waypoints[0].stop && path().waypoints[2].stop);

  // Stop / Reach.
  editor.setTool('stopreach');
  click(4, 1);
  check('Stop/Reach switches the middle point', path().waypoints[1].stop === true);
  click(1, 1);
  check('first point stays Stop', path().waypoints[0].stop === true);

  // Curved: continue from the last point.
  editor.setTool('curve');
  click(6, 3); click(9, 3); key('Enter');
  const seg = path().segments[2];
  check('curve continues the same path', plan().paths.length === 1 && path().segments.length === 3);
  check('new segment is a curve with a handle', seg?.type === 'curve' && seg.control?.length === 2);

  // Undo / redo.
  key('z', { metaKey: true });
  check('undo removes the curve segment', path().segments.length === 2, JSON.stringify(path().segments.length));
  key('z', { metaKey: true, shiftKey: true });
  check('redo brings it back', path().segments.length === 3);

  // Select: drag a point; a plain click adds no undo step.
  editor.setTool('select');
  const before = editor.undoStack.length;
  click(4, 1);
  check('click without moving adds no undo step', editor.undoStack.length === before);
  drag({ x: 4, y: 1 }, { x: 4.5, y: 1.5 });
  check('dragging moves the point', path().waypoints[1].x === 4.5 && path().waypoints[1].y === 1.5);
  check('one undo step for the drag', editor.undoStack.length === before + 1);
  drag({ x: seg.control[0], y: seg.control[1] }, { x: 7.5, y: 5 });
  check('dragging the curve handle bends it', path().segments[2].control[0] === 7.5);
  drag({ x: 1, y: 1 }, { x: -3, y: 20 });
  check('points stay on the field', path().waypoints[0].x === 0 && path().waypoints[0].y === 8);

  // Speed tool cycles the segment under the click.
  editor.setTool('speed');
  const w0 = path().waypoints[0];
  const w1 = path().waypoints[1];
  click((w0.x + w1.x) / 2, (w0.y + w1.y) / 2);
  check('speed cycles max -> slow', path().segments[0].speed_mode === 'slow', path().segments[0].speed_mode);

  // Orientation: click-drag on the middle of segment 1 sets a heading point facing +y (90).
  editor.setTool('orientation');
  const a = path().waypoints[1];
  const b = path().waypoints[2];
  const mid = { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
  drag(mid, { x: mid.x, y: mid.y + 1 });
  const h = path().heading_points[0];
  check('orientation adds a heading point', h && h.segment === 1 && Math.abs(h.u - 0.5) < 0.02, JSON.stringify(h));
  check('drag direction sets the heading', h && Math.abs(h.heading_deg - 90) < 0.5, JSON.stringify(h));

  // Zone: three corners and Enter.
  editor.setTool('zone');
  click(10, 5); click(12, 5); click(12, 7); key('Enter');
  check('zone with three corners', plan().zones.length === 1 && plan().zones[0].polygon.length === 3);

  // Delete the middle waypoint: 4 points -> 3, segments joined, heading point on them dropped.
  editor.setTool('select');
  click(a.x, a.y);
  key('Delete');
  check('deleting a middle point joins segments', path().waypoints.length === 3 && path().segments.length === 2);
  check('heading point on the joined segments is dropped', path().heading_points.length === 0);
  // Delete the last point.
  const last = path().waypoints.at(-1);
  click(last.x, last.y);
  key('Backspace');
  check('deleting the last point drops its segment', path().waypoints.length === 2 && path().segments.length === 1);

  // Auto-save.
  await wait(700);
  check('plan auto-saved', puts.includes('My plan') && saved['My plan'].paths[0].waypoints.length === 2);
  check('saved plan has the zone', saved['My plan'].zones.length === 1);

  // Whole path: click the line between two points, Delete removes the path in one step.
  const [p0, p1] = path().waypoints;
  click((p0.x + p1.x) / 2, (p0.y + p1.y) / 2);
  check('clicking a path line selects the whole path', editor.selection?.kind === 'path', JSON.stringify(editor.selection));
  key('Delete');
  check('Delete removes the whole path', plan().paths.length === 0);
  key('z', { metaKey: true });
  check('undo brings the path back', plan().paths.length === 1 && path().waypoints.length === 2);
  // Shift+Delete on a point removes its whole path.
  click(path().waypoints[0].x, path().waypoints[0].y);
  key('Delete', { shiftKey: true });
  check('Shift+Delete on a point removes the path', plan().paths.length === 0);
  // Trash with nothing selected clears the plan after asking.
  key('z', { metaKey: true });
  editor.selection = null;
  window.confirm = () => true;
  editor.deleteSelection();
  check('clear all empties paths and zones', plan().paths.length === 0 && plan().zones.length === 0);
  key('z', { metaKey: true });
  check('undo after clear all restores everything', plan().paths.length === 1 && plan().zones.length === 1);

  // Cycle tool: close the path into a loop, change the laps, open it again.
  editor.setTool('cycle');
  const [c0, c1] = path().waypoints;
  window.prompt = () => '4';
  click((c0.x + c1.x) / 2, (c0.y + c1.y) / 2);
  check('cycle closes the path with a segment back to the start',
    path().cycle?.repeat === 4 && path().segments.length === path().waypoints.length, JSON.stringify(path().cycle));
  window.prompt = () => '7';
  click(c0.x, c0.y);
  check('clicking a loop changes its laps', path().cycle?.repeat === 7 && path().segments.length === 2);
  window.prompt = () => '25';
  click(c0.x, c0.y);
  check('too many laps is refused', path().cycle?.repeat === 7);
  window.prompt = () => '0';
  click(c0.x, c0.y);
  check('0 laps opens the loop again', !path().cycle && path().segments.length === path().waypoints.length - 1);
  key('z', { metaKey: true });
  check('undo closes it again', path().cycle?.repeat === 7);

  // Loops that continue: after the laps, drive on from the loop's start (the gold ring).
  check('a loop says how many points it has', path().cycle?.loop_points === 2, JSON.stringify(path().cycle));
  const dy = c0.y < 4 ? 1.5 : -1.5;
  const e1 = { x: c0.x, y: c0.y + dy };
  const e2 = { x: c0.x + 1, y: c0.y + dy };
  const c1Stop = path().waypoints[1].stop; // (c1 is a copy from before the undo)
  editor.setTool('straight');
  click(c0.x, c0.y); // the loop's start continues the path
  click(e1.x, e1.y);
  click(e2.x, e2.y);
  key('Enter');
  check('drawing on after a loop keeps the loop', path().cycle?.loop_points === 2 && path().cycle.repeat === 7
    && path().waypoints.length === 4 && path().segments.length === 4, JSON.stringify(path().cycle));
  const onExit = editor.nearestOnPaths({ x: c0.x, y: c0.y + dy / 2 }, 0.2);
  check('the first exit segment starts at the loop start', onExit?.segment === 2, JSON.stringify(onExit));
  check("the loop's last point keeps its Stop / Reach", path().waypoints[1].stop === c1Stop);
  check('a middle exit point rolls through', path().waypoints[2].stop === false);
  check('an exit point ends its segment', JSON.stringify(editor.waypointPosition({ path: 0, index: 3 })) === '{"segment":3,"u":1}');
  editor.setTool('cycle');
  window.prompt = () => '3';
  click(c0.x, c0.y);
  check('changing the laps keeps the exit', path().cycle?.repeat === 3 && path().cycle.loop_points === 2 && path().waypoints.length === 4);
  // Exit segment 2 is served (unrolled) segment 3 laps x 2 + 0 = 6.
  const fakeStarts = [0, 1, 2, 3, 4, 5, 6.5, 7];
  editor.analysis = [{ samples: [{ s: 0, heading_deg: 0 }], segment_start_s: fakeStarts, waypoint_s: [...fakeStarts, 8], collisions: [] }];
  check('exit distances come from the samples after the laps', editor.alongDistance({ path: 0, segment: 2, u: 0 }) === 6.5,
    String(editor.alongDistance({ path: 0, segment: 2, u: 0 })));
  editor.setTool('select');
  click(e1.x, e1.y);
  key('Delete');
  check('deleting a middle exit point joins its segments', path().waypoints.length === 3 && path().segments.length === 3
    && path().cycle?.loop_points === 2, `${path().waypoints.length} ${path().segments.length}`);
  click(e2.x, e2.y);
  key('Delete');
  check('deleting the only exit point leaves the loop', path().waypoints.length === 2 && path().segments.length === 2
    && path().cycle?.loop_points === 2);
  key('z', { metaKey: true });
  key('z', { metaKey: true });
  check('undo brings the exit back', path().waypoints.length === 4 && path().segments.length === 4);
  editor.setTool('cycle');
  window.prompt = () => '0';
  click(c0.x, c0.y);
  check('0 laps with an exit: one lap back to a copy of the start, then the exit', !path().cycle
    && path().waypoints.length === 5 && path().segments.length === 4
    && path().waypoints[2].x === c0.x && path().waypoints[2].y === c0.y, JSON.stringify(path().waypoints.map((w) => [w.x, w.y])));
  key('z', { metaKey: true });
  check('undo closes the loop again', path().cycle?.loop_points === 2 && path().waypoints.length === 4);
  editor.setTool('select');
  click(c0.x, c0.y);
  key('Delete');
  check('deleting the start of a 2-point loop: an ordinary path on into the exit', !path().cycle
    && path().waypoints.length === 3 && path().segments.length === 2 && path().waypoints[0].x === c1.x,
    JSON.stringify(path().waypoints.map((w) => [w.x, w.y])));
  key('z', { metaKey: true });
  check('undo after that restores the loop', path().cycle?.loop_points === 2 && path().waypoints.length === 4);
  const loopWithExit = JSON.stringify(path());
  editor.setPlan({ format_version: 1, name: 'Old', paths: [{ id: 'p', waypoints: [{ id: 'a', x: 1, y: 1, stop: true }, { id: 'b', x: 3, y: 1, stop: true }],
    segments: [{ type: 'straight', speed_mode: 'max', control: null }, { type: 'straight', speed_mode: 'max', control: null }],
    heading_points: [], cycle: { repeat: 2 } }], zones: [] });
  check('a version 1 plan opens as version 2', plan().format_version === 2 && path().cycle.loop_points === 2);
  editor.setPlan(JSON.parse(JSON.stringify({ ...saved[Object.keys(saved)[0]], paths: [JSON.parse(loopWithExit)] })));

  // ---------- Joining paths: drag one path's start onto another path's end ----------
  const pathCount = plan().paths.length;
  editor.setTool('straight');
  click(12, 2); click(14, 2); key('Enter');           // path A: (12,2) -> (14,2)
  click(12, 5); click(14, 6); key('Enter');           // path B: (12,5) -> (14,6)
  check('two new paths to join', plan().paths.length === pathCount + 2);
  const ia = pathCount;
  editor.setTool('select');
  drag({ x: 12, y: 5 }, { x: 14.03, y: 2.02 });        // B's start onto A's end (snaps)
  check('start dropped on an end joins the paths', plan().paths.length === pathCount + 1
    && path(ia).waypoints.length === 3 && path(ia).segments.length === 2, `${plan().paths.length} ${path(ia)?.waypoints.length}`);
  check('the join snaps to the end and rolls through', path(ia).waypoints[1].x === 14 && path(ia).waypoints[1].y === 2
    && path(ia).waypoints[1].stop === false);
  check('the joined path ends where B ended', path(ia).waypoints[2].x === 14 && path(ia).waypoints[2].y === 6);
  key('z', { metaKey: true });
  check('undo splits them again', plan().paths.length === pathCount + 2 && path(ia + 1).waypoints[0].x === 12);
  drag({ x: 14, y: 2 }, { x: 12.02, y: 5.03 });        // A's end onto B's start
  check('end dropped on a start joins them too', plan().paths.length === pathCount + 1
    && path(ia).waypoints.length === 3 && path(ia).waypoints[1].x === 12 && path(ia).waypoints[1].y === 5);
  key('z', { metaKey: true });
  drag({ x: 14, y: 2 }, { x: 13, y: 3.5 });             // dropped in the open: just a move
  check('dropped away from any end: only moved', plan().paths.length === pathCount + 2 && path(ia).waypoints[1].y === 3.5);
  key('z', { metaKey: true });
  const loopTail = tailOf(path(0));
  drag({ x: 12, y: 2 }, { x: loopTail.x + 0.02, y: loopTail.y });   // A's start onto the loop's exit end
  check('a path dropped on a loop\'s end becomes more of its exit', plan().paths.length === pathCount + 1
    && path(0).cycle?.loop_points === 2 && path(0).waypoints.length === 5 && path(0).segments.length === 5,
    `${path(0).waypoints.length} ${path(0).segments.length} ${JSON.stringify(path(0).cycle)}`);
  key('z', { metaKey: true });
  drag({ x: c0.x, y: c0.y }, { x: 12.02, y: 2 });       // a loop's start can't be dropped onto a path
  check('a loop is never appended to another path', plan().paths.length === pathCount + 2 && path(0).cycle?.loop_points === 2);
  key('z', { metaKey: true });

  // ---------- The same plan open in two tabs ----------
  const sample = JSON.parse(JSON.stringify({ format_version: 2, paths: [path(pathCount)], zones: [] }));
  const other = (name, laps) => saveAs(name, { ...sample, name, zones: [{ id: `other${laps}`, polygon: [[1, 1], [2, 1], [2, 2]] }] });
  const edit = (x) => editor.commit(() => { path().waypoints[0].x = x; });
  other('Shared', 0);
  editor.setPlan({ ...sample, name: 'Scratch' }); // leave the plan above without a pending save
  editor.plan = null;
  await editor.open('Shared');
  slowSave = 600; // the next edit's save starts before this one is finished
  edit(2); await wait(500); edit(2.5); await wait(1800);
  slowSave = 0;
  check('quick edits do not conflict with their own saves', !conflict && saved.Shared.paths[0].waypoints[0].x === 2.5, JSON.stringify(conflict));
  await editor.checkForNewer();
  check('no warning when nothing changed elsewhere', !conflict);
  other('Shared', 1);
  await editor.checkForNewer();
  check('coming back to an old tab warns', conflict?.missing === false && conflict.unsaved === false, JSON.stringify(conflict));
  edit(3); await wait(600);
  check('an old tab stops saving', conflict.unsaved === true && saved.Shared.zones[0].id === 'other1');
  const refused = await editor.open('My plan').then(() => null, (e) => e.message);
  check('switching plans waits for the choice', refused?.includes('another tab') && plan().name === 'Shared', String(refused));
  await editor.keepAsCopy();
  check('keep as a copy saves both versions', !conflict && plan().name === 'Shared copy'
    && saved['Shared copy'].paths[0].waypoints[0].x === 3 && saved.Shared.zones[0].id === 'other1', Object.keys(saved).join());
  await editor.open('Shared');
  other('Shared', 2);
  edit(5); await wait(600);
  check('a save from an old version is refused and warns', conflict?.unsaved === true && saved.Shared.zones[0].id === 'other2');
  await editor.loadNewer();
  check('load the newer version', !conflict && plan().zones[0].id === 'other2');
  edit(6); await wait(600);
  check('saving works again after loading it', !conflict && saved.Shared.paths[0].waypoints[0].x === 6);
  delete saved.Shared; delete versions.Shared;
  edit(7); await wait(600);
  check('a plan deleted elsewhere is not recreated', conflict?.missing === true && !saved.Shared);
  await editor.keepAsCopy();
  check('it can be saved again under its name', !conflict && saved.Shared?.paths[0].waypoints[0].x === 7);

  // ---------- The ground under the Play robot (web/js/ground.js) ----------
  // The 2026 BUMP: 1.1278 m long, 0.1654 m peak, 0.0155 m at its ends. Slope = 0.1499 / 0.5639 = 0.2658.
  const near = (a, b, tol = 0.002) => Math.abs(a - b) <= tol;
  const bump = { type: 'bump', height: 0.1654, shape: { polygon: [[4, 1], [5.1278, 1], [5.1278, 3], [4, 3]] },
    profile: { along: 'x', reversed: false, points: [[0, 0], [0, 0.0155], [0.5639, 0.1654], [1.1278, 0.0155], [1.1278, 0]] } };
  const ground = climbables([bump, { ...bump, type: 'obstacle', height: 2, shape: { polygon: [[8, 1], [9, 1], [9, 3]] } }]);
  check('surface height: carpet, halfway up, peak', surfaceHeight(ground, 3, 2) === 0
    && near(surfaceHeight(ground, 4.28195, 2), 0.09045, 1e-4) && near(surfaceHeight(ground, 4.5639, 2), 0.1654, 1e-4));
  check('only bumps are climbed', surfaceHeight(ground, 8.8, 1.5) === 0);
  const robot = { half: { l: 0.273, w: 0.273 }, radius: 0.0508 };
  const rest = (x, y, deg) => restPose(ground, { x, y, heading: (deg * Math.PI) / 180, ...robot });
  const flat = rest(2, 2, 30);
  check('flat carpet: level at 0', flat.z === 0 && flat.front === 0 && flat.left === 0);
  // Centered on the peak the wheels are 0.273 m down each side: 0.1654 - 0.273 x 0.2658 = 0.0928,
  // plus the wheel touching the slope with its side: r (1 / cos 14.9 deg - 1) = 0.0018.
  const peak = rest(4.5639, 2, 0);
  check('on the peak: level, wheels on both slopes', near(peak.z, 0.0946) && near(peak.front, 0) && near(peak.left, 0), JSON.stringify(peak));
  const shortRobot = restPose(ground, { x: 4.28, y: 2, heading: 0, half: { l: 0.15, w: 0.15 }, radius: 0.0508 });
  check('driving up: the front is higher by the ramp slope', near(shortRobot.front, 0.2658, 0.005) && near(shortRobot.left, 0), JSON.stringify(shortRobot));
  const sideways = restPose(ground, { x: 4.28, y: 2, heading: Math.PI / 2, half: { l: 0.15, w: 0.15 }, radius: 0.0508 });
  check('sideways on the ramp: leans away from the peak', near(sideways.left, -0.2658, 0.005) && near(sideways.front, 0), JSON.stringify(sideways));
  const edge = rest(4.35, 3.1, 20); // some wheels on the BUMP, some past its side
  const sunk = edge.wheels.map((w, i) => {
    const [f, l] = [[1, 1], [1, -1], [-1, -1], [-1, 1]][i];
    return edge.z + f * 0.273 * edge.front + l * 0.273 * edge.left - surfaceHeight(ground, w.x, w.y);
  });
  check('no wheel sinks in at the edge of a BUMP', Math.min(...sunk) > -1e-9, JSON.stringify(sunk));
  // Tipped 15 deg about a hinge at (4.5639, z 0): a point 0.4 m out on the low side of a flat top.
  const plate = { type: 'bump', height: 0.2, shape: bump.shape, tilt: { axis: 'y' }, profile: { along: 'x', points: [[0, 0.2], [1.1278, 0.2]] } };
  const tipped = climbables([plate], [{ element: plate, center: { x: 4.5639, y: 2, z: 0 }, angle: Math.PI / 12 }]);
  // Plane through (0.2 sin15, 0.2 cos15) sloping down tan15: 0.19319 - (0.4 - 0.05176) x 0.26795 = 0.09987
  check('a tipped platform: its low side is lower', near(surfaceHeight(tipped, 4.9639, 2), 0.09987, 1e-4), String(surfaceHeight(tipped, 4.9639, 2)));

  // Path lines lie on the BUMP instead of running through it.
  view.ground = ground;
  editor.setPlan({ ...sample, name: 'Drape', paths: [{ id: 'd', heading_points: [], segments: [{ type: 'straight', speed_mode: 'max', control: null }],
    waypoints: [{ id: 'a', x: 2, y: 2, stop: true }, { id: 'b', x: 7, y: 2, stop: true }] }] });
  const line = editor.group.children.find((o) => o.isMesh);
  const at = line.geometry.getAttribute('position');
  const heights = Array.from({ length: at.count }, (_, i) => [at.getX(i), at.getZ(i)]);
  check('a path follows the BUMP and is flat elsewhere', near(Math.max(...heights.map((h) => h[1])), 0.1654, 0.006)
    && heights.filter(([x]) => x < 3.99 || x > 5.14).every((h) => h[1] === 0));
  view.ground = [];

  // ---------- Plan summary ----------
  const summaryEl = document.createElement('div');
  renderPlanSummary(summaryEl, { name: 'P', zones: 0, paths: [{ number: 1, points: 2, stops: 2, cycle: null, length_m: 5, time_s: 4.25, collisions: [], metrics: [
    { id: 'path_time', kind: 'number', label: 'Time', unit: 's', value: 4.25, level: 'ok' },
    { id: 'lowest_voltage', kind: 'number', label: 'Lowest voltage', unit: 'V', value: 6.84, level: 'warn', settings: 'battery' }] }] });
  check('the time is shown once', summaryEl.textContent.split('4.25').length === 2, summaryEl.textContent);
  check('voltage links to the battery settings', summaryEl.querySelector('.settings-link')?.dataset.settings === 'battery');

  // ---------- Charts (web/js/charts_view.js) ----------
  const lap = (n, t0, t1) => ({ lap: n, t_start: t0, t_end: t1 });
  check('lap marks: two laps, then the drive after the loop',
    JSON.stringify(lapSpans({ laps: [lap(1, 0, 3), lap(2, 3, 5)], exit: { t_start: 5, t_end: 6 } }).map((s) => [s.label, s.start, s.end]))
    === '[["Lap 1",0,3],["Lap 2",3,5],["After loop",5,6]]');
  check('no lap marks without a loop or for one lap', !lapSpans(null).length && !lapSpans({ laps: [lap(1, 0, 3)], exit: null }).length);
  check('time ticks every 1 s for a 3.82 s path', JSON.stringify(ticks(0, 3.82, 6)) === '[0,1,2,3]', JSON.stringify(ticks(0, 3.82, 6)));
  check('voltage ticks every 2 V', JSON.stringify(ticks(6.2, 15.5, 5)) === '[8,10,12,14]', JSON.stringify(ticks(6.2, 15.5, 5)));
  check('value between samples is interpolated', valueAt([[0, 0], [1, 10]], 0.25) === 2.5);
  check('value past the end holds the last sample', valueAt([[0, 0], [1, 10]], 5) === 10);
  const chartsEl = document.createElement('div');
  chartsEl.style.width = '320px';
  document.body.append(chartsEl);
  const seeks = [];
  const charts = new ChartsView(chartsEl, (t) => seeks.push(t));
  check('no path: charts say how to get them', chartsEl.textContent.includes('Draw a path'));
  const samples = [0, 1, 2, 3, 4].map((t) => ({ t, v: t, bus_v: 12 - t }));
  charts.update({ samples, metrics: [
    { id: 'speed_chart', kind: 'chart', label: 'Speed', unit: 'm/s', help: '', x: 't', y: 'v', lines: [] },
    { id: 'voltage_chart', kind: 'chart', label: 'Battery voltage', unit: 'V', help: '', x: 't', y: 'bus_v', lines: [{ value: 6.75, label: 'Brownout', level: 'bad' }] },
    { id: 'time', kind: 'number', label: 'Time', unit: 's', value: 4 },
  ] }, 'Path 2');
  check('one canvas per chart metric', chartsEl.querySelectorAll('canvas').length === 2);
  check('chart title names the path', chartsEl.textContent.includes('Speed · Path 2'));
  charts.setTime(2.5);
  const readouts = [...chartsEl.querySelectorAll('.chart-readout')].map((r) => r.textContent);
  check('readout follows the Play bar time', readouts[1] === '9.50 V at 2.50 s', JSON.stringify(readouts));
  const canvas = chartsEl.querySelector('canvas');
  const box = canvas.getBoundingClientRect();
  const midX = box.left + 38 + (box.width - 38 - 10) / 2; // halfway across the plot area
  canvas.dispatchEvent(new PointerEvent('pointerdown', { clientX: midX, clientY: box.top + 20, pointerId: 1, bubbles: true }));
  check('clicking a chart seeks to that time', seeks.length === 1 && Math.abs(seeks[0] - 2) < 0.05, JSON.stringify(seeks));
} catch (err) {
  check('no errors', false, `${err.message}\n${err.stack}`);
}

document.getElementById('result').textContent = `${results.join('\n')}\nDONE`;
