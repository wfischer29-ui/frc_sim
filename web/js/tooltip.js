// Hover descriptions: when the pointer rests on a button for a moment, a small box drops down
// under it with the tool's name, its key and what it does. The text comes from the button's
// title attribute ("Name (K): what it does"), moved to data-tip so the browser's own tooltip
// doesn't show as well. Used for the drawing toolbar (main.js).

const DELAY_MS = 450;

export function setupTooltips(buttons) {
  const tip = Object.assign(document.createElement('div'), { className: 'tooltip', role: 'tooltip' });
  tip.hidden = true;
  document.body.append(tip);
  let timer = null;

  const hide = () => {
    clearTimeout(timer);
    tip.hidden = true;
  };
  const show = (button) => {
    const text = button.dataset.tip;
    const match = text.match(/^(.+?)\s*\(([^)]+)\):\s*(.+)$/s); // "Name (K): description"
    const name = Object.assign(document.createElement('div'), { className: 'tooltip-name' });
    name.textContent = match ? match[1] : '';
    if (match) name.append(Object.assign(document.createElement('kbd'), { textContent: match[2] }));
    const body = Object.assign(document.createElement('div'), { textContent: match ? match[3] : text });
    tip.replaceChildren(...(match ? [name, body] : [body]));
    tip.hidden = false;
    // Under the button, kept inside the window.
    const r = button.getBoundingClientRect();
    const w = tip.offsetWidth;
    tip.style.left = `${Math.max(8, Math.min(r.left + r.width / 2 - w / 2, window.innerWidth - w - 8))}px`;
    tip.style.top = `${r.bottom + 6}px`;
  };

  for (const button of buttons) {
    if (!button.title) continue;
    button.dataset.tip = button.title;
    button.setAttribute('aria-description', button.title);
    button.removeAttribute('title');
    button.addEventListener('pointerenter', () => {
      clearTimeout(timer);
      timer = setTimeout(() => show(button), tip.hidden ? DELAY_MS : 0); // moving along the bar: instant
    });
    button.addEventListener('pointerleave', () => {
      clearTimeout(timer);
      timer = setTimeout(() => { tip.hidden = true; }, 80);
    });
    button.addEventListener('pointerdown', hide);
  }
  window.addEventListener('keydown', hide);
  window.addEventListener('blur', hide);
}
