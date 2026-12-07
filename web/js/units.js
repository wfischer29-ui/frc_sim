// Imperial / metric display. The server always takes inches and pounds for settings and
// returns SI results; this module only changes what people see and type.

const STORAGE_KEY = '5924sim.units';
const IN_TO_CM = 2.54;
const LB_TO_KG = 0.45359237;
const M_TO_FT = 3.28084;
const M_TO_IN = 39.3701;

export const SYSTEMS = {
  imperial: {
    length: { unit: 'in', fromIn: (x) => x, toIn: (x) => x, step: 0.25 },
    weight: { unit: 'lb', fromLb: (x) => x, toLb: (x) => x, step: 0.5 },
    speed: { unit: 'ft/s', fromMs: (v) => v * M_TO_FT },
    accel: { unit: 'ft/s²', fromMs2: (a) => a * M_TO_FT },
    mass: { unit: 'lb', fromKg: (m) => m / LB_TO_KG },
    point: (x, y) => `x ${(x * M_TO_IN).toFixed(1)} in, y ${(y * M_TO_IN).toFixed(1)} in  (${x.toFixed(2)} m, ${y.toFixed(2)} m)`,
  },
  metric: {
    length: { unit: 'cm', fromIn: (x) => x * IN_TO_CM, toIn: (x) => x / IN_TO_CM, step: 0.5 },
    weight: { unit: 'kg', fromLb: (x) => x * LB_TO_KG, toLb: (x) => x / LB_TO_KG, step: 0.25 },
    speed: { unit: 'm/s', fromMs: (v) => v },
    accel: { unit: 'm/s²', fromMs2: (a) => a },
    mass: { unit: 'kg', fromKg: (m) => m },
    point: (x, y) => `x ${x.toFixed(2)} m, y ${y.toFixed(2)} m`,
  },
};

const listeners = new Set();
let current = localStorage.getItem(STORAGE_KEY) === 'metric' ? 'metric' : 'imperial';

export function units() {
  return SYSTEMS[current];
}

export function unitSystem() {
  return current;
}

export function setUnitSystem(name) {
  if (!SYSTEMS[name] || name === current) return;
  current = name;
  localStorage.setItem(STORAGE_KEY, name);
  for (const fn of listeners) fn(name);
}

export function onUnitsChange(fn) {
  listeners.add(fn);
}

// Round for display so 27 in shows as 68.58 cm, not 68.58000000000001.
export function tidy(x, digits = 2) {
  return Number.isFinite(x) ? Number(x.toFixed(digits)) : x;
}
