// Color mode, applied before the page draws (a plain script in <head>, so there's no flash of
// the wrong colors). Saved per computer: {mode: "dark" | "light", team: true/false}.
// First visit: follows the computer's light/dark setting. The menu that changes it: theme.js.
(function () {
  var saved = {};
  try { saved = JSON.parse(localStorage.getItem('5924sim.theme.v1') || '{}'); } catch (e) { /* private window */ }
  var light = window.matchMedia && window.matchMedia('(prefers-color-scheme: light)').matches;
  var root = document.documentElement;
  root.dataset.theme = saved.mode === 'light' || saved.mode === 'dark' ? saved.mode : (light ? 'light' : 'dark');
  root.dataset.team = saved.team ? 'on' : 'off';
})();
