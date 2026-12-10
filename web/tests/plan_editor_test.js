// Drives the drawing tools like a person would (clicks, drags, keys) against a fake field
// and a fake server, and checks the plan that comes out. Run by tests/test_browser.py.

import * as THREE from 'three';
import { PlanEditor } from '/js/plan_editor.js';
import { ChartsView, ticks, valueAt } from '/js/charts_view.js';

const results = [];
const check = (name, ok, detail = '') => results.push(`${ok ? 'PASS' : 'FAIL'} ${name}${ok ? '' : ` ${detail}`}`);

// ---------- Fake server ----------
const saved = {};
const puts = [];
window.fetch = async (url, options = {}) => {
  const u = new URL(url, location.href);
  const reply = (body, status = 200) => ({ ok: status < 400, status, json: async () => body });
  const name = decodeURIComponent(u.pathname.split('/').pop());
  if (u.pathname === '/api/plans') return reply(Object.keys(saved).map((n) => ({ name: n })));
  if (u.pathname.startsWith('/api/plans/')) {
    if (options.method === 'PUT') {
      saved[name] = JSON.parse(options.body);
      puts.push(name);
      return reply({ saved: name });
    }
    if (options.method === 'DELETE') { delete saved[name]; return reply({ deleted: true }); }
    return saved[name] ? reply(saved[name]) : reply({ detail: 'missing' }, 404);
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
const editor = new PlanEditor(view, { getSeason: () => '2026' });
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

  // ---------- Charts (web/js/charts_view.js) ----------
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
