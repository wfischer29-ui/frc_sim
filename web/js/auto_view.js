// The Auto box at the top of Charts & data: does the auto fit, what does it score, which rules does
// it break. Everything comes from the server (sim/auto.py); this file only words it.

import { numberField } from './action_editor.js';
import { actionName, seconds } from './actions.js';
import { collisionText } from './plan_summary_view.js';
import { units } from './units.js';

const CAVEAT = "If every action works. Distance and accuracy aren't checked.";
const HOW = 'Counts only actions that finish before auto ends; pieces that land just after the buzzer are left out. '
  + "The simulator can't tell if the robot is close enough to pick up or score, and doesn't check contact with opponents.";

// autos: [{number, auto (server result), collisions, repeat, pathIndex}]; rules: the season's match rules or null.
export function renderAuto(el, { autos, rules, season, typedLength, several }, { onLength, onLaps }) {
  const box = make('div', 'auto-results');
  if (!rules) {
    const row = make('div', 'auto-length', `No ${season} auto rules yet. Auto length:`);
    row.append(numberField('Auto length', 's', typedLength ?? '', { min: 1, max: 160, step: 0.1 }, onLength));
    box.append(row);
  }
  if (!autos.length) box.append(make('p', 'auto-empty', 'Auto: draw a path from your starting position, then use the Action tool (A) to say what the robot does at each point.'));
  for (const item of autos) box.append(card(item, rules, several, onLaps));
  el.replaceChildren(box);
}

function card({ number, auto, collisions = [], repeat, pathIndex }, rules, several, onLaps) {
  const el = make('section', 'auto-card');
  el.title = HOW;
  // Only what the robot drives before time runs out.
  const hits = collisions.filter((h) => !auto.stop || h.s_start <= auto.stop.s);
  const broken = auto.checks.filter((c) => c.level === 'foul').length;
  const farClimb = auto.checks.some((c) => c.id === 'climb_at');
  const problems = [hits.length && 'hits something', farClimb && "can't climb there",
    auto.checks.some((c) => c.id === 'pieces') && 'scores more than it has', broken && `breaks ${broken} rule${broken > 1 ? 's' : ''}`].filter(Boolean).join(', ');
  const name = several ? `Path ${number}: ` : '';
  let verdict = `${auto.time_s.toFixed(1)} s${problems ? `, but ${problems}` : ''}`;
  if (auto.fits === false) verdict = `✕ ${(-auto.left_s).toFixed(1)} s too long${problems ? `, and ${problems}` : ''}`;
  else if (auto.fits) verdict = problems ? `⚠ Fits, but ${problems}` : `✓ Fits, ${auto.left_s.toFixed(1)} s to spare`;
  const level = auto.fits === false || problems ? 'auto-bad' : auto.fits ? 'auto-good' : '';
  const head = make('div', 'auto-head');
  head.append(make('span', level, name + verdict), make('span', 'auto-points', `${auto.points ? 'up to ' : ''}${points(auto.points)}`));
  el.append(head);
  const parts = [`${auto.time_s.toFixed(1)} s${auto.length_s ? ` of ${seconds(auto.length_s)}` : ''}:`,
    [`driving ${auto.drive_s.toFixed(1)} s`, auto.action_s && `actions ${auto.action_s.toFixed(1)} s`,
      auto.defense_s && `defense ${auto.defense_s.toFixed(1)} s`].filter(Boolean).join(' · ')];
  el.append(make('div', 'auto-sub', parts.join(' ')));
  const groups = groupActions(auto.actions);
  if (auto.points) el.append(make('div', 'auto-sub', CAVEAT));
  if (auto.fits === false && groups.length) {
    const longest = groups.map((g) => ({ g, s: g.reduce((sum, a) => sum + a.t_end - a.t_start, 0) })).reduce((x, y) => (y.s > x.s ? y : x));
    el.append(make('div', 'auto-cut', `To fit, save ${(-auto.left_s).toFixed(1)} s. Longest action: ${actionName(longest.g[0], rules)}, ${seconds(longest.s)}${longest.g.length > 1 ? ' in all' : ''}.`));
  }

  for (const hit of hits) el.append(make('div', 'auto-check foul', collisionText(hit)));
  for (const check of auto.checks) {
    const icon = { ok: '✓', note: 'ℹ', warn: '⚠', foul: '⚠' }[check.level];
    const move = check.move_x_m ? `. Move the start ${distance(Math.abs(check.move_x_m))} toward the ${check.move_x_m > 0 ? 'red' : 'blue'} wall` : '';
    const far = check.gap_m == null ? '' : check.reach_m ? `: ${distance(check.gap_m)} away, and a robot may reach only ${distance(check.reach_m)} past its frame` : `: its center is ${distance(check.gap_m)} away`;
    const when = check.t != null ? ` (at ${check.t.toFixed(1)} s)` : '';
    const row = make('div', `auto-check ${check.level}`, `${icon} ${check.penalty && check.level === 'foul' ? `${check.penalty}: ` : ''}${check.text}${far}${move}${when}`);
    if (check.rule || check.page) row.append(' ', make('span', 'auto-source', `[${[check.rule, check.page && `page ${check.page}`].filter(Boolean).join(', ')}]`));
    if (check.note) row.title = check.note;
    el.append(row);
  }

  const list = make('ul', 'auto-list');
  for (const group of groups) list.append(actionLine(group, rules));
  if (auto.leave) {
    const { done, label, points: earned, worth, text, page } = auto.leave;
    list.append(listLine(label, done ? 'left the starting area' : `not earned (worth ${worth})`, earned, done));
    list.lastChild.title = `${text} (page ${page})`;
  }
  if (list.children.length) el.append(list);
  if (auto.laps_fit) el.append(lapsLine(auto.laps_fit, repeat, () => onLaps(pathIndex, auto.laps_fit.laps)));
  if (auto.reminders.length) {
    const details = make('details', 'auto-reminders', make('summary', '', `Not checked: ${auto.reminders.length} rule${auto.reminders.length > 1 ? 's' : ''} to remember`));
    for (const r of auto.reminders) details.append(make('div', '', `${r.text} (${r.rule}, page ${r.page})`));
    el.append(details);
  }
  return el;
}

function distance(m) {
  return units().length.unit === 'cm' ? `${m.toFixed(2)} m` : `${(m * 3.28084).toFixed(1)} ft`;
}

// On a loop the same action happens every lap: one line for all of them.
export function groupActions(actions) {
  const groups = new Map();
  for (const a of actions) {
    const key = a.id ?? `${a.kind}${a.t_start}`;
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(a);
  }
  return [...groups.values()];
}

// "Score 8 × FUEL in the HUB   +8", and under it how long it takes and when it's done.
function actionLine(group, rules) {
  const inTime = group.filter((a) => a.status === 'done');
  const earned = group.reduce((sum, a) => sum + a.points, 0);
  const missed = group.find((a) => a.status !== 'done');
  const lost = group.find((a) => a.why_not);
  const took = seconds(group[0].t_end - group[0].t_start);
  let detail;
  if (group.length === 1) {
    detail = missed ? `${took}, ${missed.status === 'cut off' ? 'cut off by the end of auto' : 'not reached in time'}` : `${took}, done at ${group[0].t_end.toFixed(1)} s`;
  } else {
    const which = group.some((a) => a.lap === 0) ? ' (start + each lap)' : '';
    detail = `${took} each, ${missed ? `${inTime.length} of ${group.length}` : group.length} times${which}${missed ? ' in time' : ''}`;
  }
  if (group[0].unknown_option) detail = 'not in this game: pick another';
  else if (lost) detail += `, but ${lost.why_not}`;
  return listLine(actionName(group[0], rules), detail, earned, !missed && !lost && !group[0].unknown_option);
}

function listLine(name, detail, earned, ok) {
  const li = make('li', ok ? '' : 'missed', make('span', '', `${ok ? '' : '✕ '}${name}`));
  li.append(make('span', 'auto-earned', earned ? `+${Number(earned.toFixed(2))}` : ''), make('small', '', detail));
  return li;
}

function lapsLine(fit, repeat, onUse) {
  const row = make('div', 'auto-laps');
  const laps = `${fit.laps} lap${fit.laps === 1 ? '' : 's'}`;
  if (!fit.laps) row.append('🔁 Not even 1 lap fits in auto.');
  else if (fit.laps === repeat) row.append(`🔁 ${laps} is the most that fits.`);
  else {
    const use = make('button', '', `Use ${laps}`);
    use.addEventListener('click', onUse);
    row.append(`🔁 ${laps} would fit, with ${fit.left_s.toFixed(1)} s to spare. `, use);
  }
  return row;
}

function points(n) {
  return `${Number(n.toFixed(2))} point${n === 1 ? '' : 's'}`;
}

function make(tag, className = '', content = null) {
  const el = document.createElement(tag);
  if (className) el.className = className;
  if (content != null) el.append(content);
  return el;
}
