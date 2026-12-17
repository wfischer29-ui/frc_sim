// The Action tool's box: what the robot does at one point, in order. Every change goes through
// editor.commit, so it can be undone and is saved with the plan.

import { ACTIONS, newAction, optionsFor } from './actions.js';

const OTHER = '__other__'; // "Other": the user types the points

export class ActionEditor {
  // container: the element over the field the box sits in (the field canvas' parent).
  constructor(container, editor) {
    this.editor = editor;
    this.el = Object.assign(document.createElement('div'), { className: 'action-box', hidden: true });
    this.el.setAttribute('role', 'dialog');
    this.el.setAttribute('aria-label', 'Actions at this point');
    container.append(this.el);
    for (const type of ['wheel', 'pointerdown', 'dblclick']) this.el.addEventListener(type, (e) => e.stopPropagation());
    this.el.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') { e.stopPropagation(); editor.setActionTarget(null); }
    });
  }

  // Draw the box for the editor's action target (a point), or hide it.
  render() {
    const found = this.editor.actionPoint();
    this.el.hidden = !found;
    if (!found) return this.el.replaceChildren();
    const { path, waypoint, index, pathNumber } = found;
    const actions = waypoint.actions ?? [];
    const head = make('div', 'action-head', make('strong', '', `Path ${pathNumber}, point ${index + 1}`));
    const close = make('button', 'action-close', '✕');
    close.title = 'Close (Esc)';
    close.setAttribute('aria-label', 'Close');
    close.addEventListener('click', () => this.editor.setActionTarget(null));
    head.append(close);

    const rows = actions.map((action, i) => this.row(action, i, Boolean(path.cycle) && index === 0));
    const add = make('div', 'action-add', make('span', '', actions.length ? 'Then:' : 'Add:'));
    for (const [kind, { label }] of Object.entries(ACTIONS)) {
      const button = make('button', '', `+ ${label}`);
      button.dataset.add = kind;
      button.addEventListener('click', () => this.change((list) => list.push(newAction(kind, this.editor.rules, this.editor.newId('a')))));
      add.append(button);
    }
    const note = make('p', 'action-note', actions.length
      ? `The robot stops here for these.${path.cycle && index < path.cycle.loop_points ? ' They happen every lap.' : ''} Type your robot's own times.`
      : 'The robot will stop here and do these in order.');
    this.el.replaceChildren(head, ...rows, add, note);
    this.place();
  }

  row(action, i, loopStart) {
    const row = make('div', 'action-row');
    const top = make('div', 'action-line', make('strong', '', `${i + 1}. ${ACTIONS[action.kind].label}`));
    top.append(numberField('Seconds', 's', action.seconds, { min: 0, max: 160, step: 0.1 }, (v) => this.edit(i, { seconds: v })));
    const buttons = make('span', 'action-buttons');
    if (i > 0) {
      const up = make('button', '', '↑');
      up.title = 'Do this one earlier';
      up.setAttribute('aria-label', 'Do this one earlier');
      up.addEventListener('click', () => this.change((list) => list.splice(i - 1, 2, list[i], list[i - 1])));
      buttons.append(up);
    }
    const remove = make('button', '', '🗑');
    remove.title = 'Remove this action';
    remove.setAttribute('aria-label', 'Remove this action');
    remove.addEventListener('click', () => this.change((list) => list.splice(i, 1)));
    buttons.append(remove);
    top.append(buttons);
    row.append(top);

    if (action.kind === 'pickup') {
      const line = make('div', 'action-line');
      const field = numberField('How many', 'pieces', action.count ?? '', { min: 1, max: 999, step: 1 }, (v) => this.edit(i, { count: v }), true);
      field.querySelector('input').placeholder = '?'; // an older plan: pieces aren't counted until it's typed
      line.append(field);
      row.append(line);
    }
    if (action.kind === 'score' || action.kind === 'climb') {
      const line = make('div', 'action-line');
      if (action.kind === 'score') {
        line.append(numberField('How many', '×', action.count ?? 1, { min: 1, max: 999, step: 1 }, (v) => this.edit(i, { count: Math.round(v) }), true));
      }
      const options = optionsFor(action.kind, this.editor.rules);
      const known = !action.option || options.some((o) => o.id === action.option);
      if (options.length || !known) {
        const select = make('select');
        select.setAttribute('aria-label', 'What');
        select.append(...options.map((o) => new Option(`${o.label} (${o.points} pt${o.points === 1 ? '' : 's'})`, o.id)));
        if (!known) select.append(new Option(`${action.label ?? action.option} (not in this game)`, action.option));
        select.append(new Option('Other (type the points)', OTHER));
        select.value = action.option ?? OTHER;
        select.addEventListener('change', () => this.change((list) => {
          const other = select.value === OTHER;
          list[i] = { ...list[i], option: other ? null : select.value };
          if (other) {
            list[i].points ??= 0;
            delete list[i].label;
          } else {
            delete list[i].points;
            list[i].label = options.find((o) => o.id === select.value)?.label ?? list[i].label;
          }
        }));
        line.append(select);
      }
      if (!action.option) {
        const label = action.kind === 'score' ? 'points each' : 'points';
        line.append(numberField('Points', label, action.points ?? 0, { min: 0, max: 999, step: 1 }, (v) => this.edit(i, { points: v })));
      }
      row.append(line);
    }
    if (loopStart) {
      const box = Object.assign(document.createElement('input'), { type: 'checkbox', checked: action.at_start !== false });
      box.addEventListener('change', () => this.edit(i, { at_start: box.checked }));
      const label = make('label', 'action-line');
      label.append(box, ' Also once before lap 1');
      row.append(label);
    }
    return row;
  }

  // Add, remove or reorder: the box is drawn again (by the editor's onChange).
  change(mutate) {
    this.editor.changeActions(mutate);
  }

  // A value typed into a field: the box stays as it is, so the next field keeps the focus.
  edit(i, patch) {
    this.typing = true;
    this.editor.changeActions((list) => { list[i] = { ...list[i], ...patch }; });
    this.typing = false;
  }

  // The plan changed (also by undo, or by dragging in another tool).
  refresh() {
    if (!this.typing) this.render();
  }

  // Beside the point, inside the field, where it covers the fewest other points (they're next to click).
  place() {
    const found = this.editor.actionPoint();
    if (!found || this.el.hidden) return;
    const at = this.editor.view.toScreen(found.waypoint.x, found.waypoint.y);
    const room = this.el.parentElement;
    const [w, h] = [this.el.offsetWidth, this.el.offsetHeight];
    const gap = 24;
    const clamp = (v, most) => Math.max(4, Math.min(most - 4, v));
    const points = this.editor.plan.paths.flatMap((p) => p.waypoints).map((p) => this.editor.view.toScreen(p.x, p.y));
    const spots = [[at.x + gap, at.y - h / 2], [at.x - gap - w, at.y - h / 2], [at.x + gap, at.y - h], [at.x - gap - w, at.y - h],
      [at.x + gap, at.y], [at.x - gap - w, at.y], [at.x - w / 2, at.y - gap - h], [at.x - w / 2, at.y + gap]]
      .map(([x, y]) => {
        const [left, top] = [clamp(x, room.clientWidth - w), clamp(y, room.clientHeight - h)];
        const covers = (p) => p.x > left - 12 && p.x < left + w + 12 && p.y > top - 12 && p.y < top + h + 12;
        return { left, top, covered: points.filter(covers).length + (covers(at) ? 100 : 0) };
      });
    const best = spots.reduce((a, b) => (b.covered < a.covered ? b : a));
    this.el.style.left = `${best.left}px`;
    this.el.style.top = `${best.top}px`;
  }
}

function make(tag, className = '', content = null) {
  const el = document.createElement(tag);
  if (className) el.className = className;
  if (content != null) el.append(content);
  return el;
}

// A number box that only reports valid values. A bad one goes back to the last good value, and says why.
export function numberField(name, unit, value, { min, max, step }, onValue, unitAfterName = false) {
  const label = make('label', 'action-number');
  const input = Object.assign(document.createElement('input'), { type: 'number', min, max, step: step === 1 && name !== 'Points' ? 1 : 'any', value });
  input.setAttribute('aria-label', name);
  const error = make('span', 'action-error');
  let good = value;
  input.addEventListener('change', () => {
    const v = input.valueAsNumber;
    const ok = Number.isFinite(v) && v >= min && v <= max && (name !== 'How many' || Number.isInteger(v));
    error.textContent = ok ? '' : `${name === 'How many' ? 'Whole number, ' : ''}${min} to ${max}`;
    if (!ok) input.value = good;
    else if (v !== good) onValue((good = v));
  });
  label.append(input, ` ${unit}`, error);
  if (unitAfterName) label.title = name;
  return label;
}
