// What robot actions are called and how they read, in one place (plan format: sim/path.py).

export const ACTIONS = {
  pickup: { label: 'Pick up', doing: 'picking up', seconds: 1 },
  score: { label: 'Score', doing: 'scoring', seconds: 1 },
  climb: { label: 'Climb', doing: 'climbing', seconds: 3 },
  wait: { label: 'Wait', doing: 'waiting', seconds: 1 },
};

// The season's official ways to score or climb in auto (seasons/<year>/match_rules.json).
export function optionsFor(kind, rules) {
  return rules?.actions?.[kind] ?? [];
}

// A new action. The seconds are only a starting value: the user types their robot's own.
export function newAction(kind, rules, id) {
  const action = { id, kind, seconds: ACTIONS[kind].seconds };
  if (kind === 'score' || kind === 'climb') {
    const first = optionsFor(kind, rules)[0];
    action.option = first?.id ?? null;
    if (first) action.label = first.label; // still readable when the plan is opened in another season
    if (!action.option) action.points = 0;
  }
  if (kind === 'pickup') action.count = 1;
  if (kind === 'score') action.count = action.option ? rules.preload_max?.value ?? 1 : 1;
  return action;
}

// "Score 8 × FUEL in the HUB". short: without the "FUEL in the HUB" when the game has no other way.
export function actionName(action, rules, { short = false } = {}) {
  const options = optionsFor(action.kind, rules);
  const option = options.find((o) => o.id === action.option);
  const what = short && option && options.length === 1 ? '' : option?.label ?? (action.option ? action.label ?? action.option : '');
  // An older pick up has no count: nothing to show.
  const count = ['score', 'pickup'].includes(action.kind) && (action.count ?? 1) > 1 ? `${action.count}${what ? ' ×' : ''}` : '';
  return [ACTIONS[action.kind].label, count, what].filter(Boolean).join(' ');
}

export function seconds(value) {
  return `${Number(Number(value).toFixed(2))} s`;
}
