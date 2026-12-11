// Color modes: Light / Dark, and the "5924 colors" toggle (team red highlights instead of gold).
// theme_boot.js applies the saved choice before the page draws; this module changes it.
// Colors live in CSS variables (app.css); canvas and three.js code read them with cssColor().

const STORAGE_KEY = '5924sim.theme.v1';
const listeners = [];

export function theme() {
  const root = document.documentElement;
  return { mode: root.dataset.theme === 'light' ? 'light' : 'dark', team: root.dataset.team === 'on' };
}

export function setTheme(patch) {
  const next = { ...theme(), ...patch };
  const root = document.documentElement;
  root.dataset.theme = next.mode;
  root.dataset.team = next.team ? 'on' : 'off';
  try { localStorage.setItem(STORAGE_KEY, JSON.stringify(next)); } catch { /* private window: not remembered */ }
  for (const fn of listeners) fn(next);
}

export function onThemeChange(fn) {
  listeners.push(fn);
}

// The current value of a CSS color variable, e.g. cssColor('--muted') -> "#9aa4b2".
export function cssColor(name) {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim();
}
