// Window layout: drag the splitter to resize the side windows, collapse windows,
// and remember both between visits.

const STORAGE_KEY = '5924sim.layout';
const MIN_SIDE = 220;
const MAX_SIDE_FRACTION = 0.6;

export function setupLayout() {
  const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? '{}');
  const root = document.documentElement;
  if (saved.sideWidth) root.style.setProperty('--side-width', `${saved.sideWidth}px`);

  const save = (patch) => {
    Object.assign(saved, patch);
    localStorage.setItem(STORAGE_KEY, JSON.stringify(saved));
  };

  // Splitter between the field and the side windows.
  const splitter = document.getElementById('splitter');
  splitter.addEventListener('pointerdown', (down) => {
    down.preventDefault();
    splitter.setPointerCapture(down.pointerId);
    splitter.classList.add('dragging');
    const move = (e) => {
      const max = window.innerWidth * MAX_SIDE_FRACTION;
      const width = Math.round(Math.min(max, Math.max(MIN_SIDE, window.innerWidth - e.clientX)));
      root.style.setProperty('--side-width', `${width}px`);
      save({ sideWidth: width });
    };
    const up = () => {
      splitter.classList.remove('dragging');
      splitter.removeEventListener('pointermove', move);
      splitter.removeEventListener('pointerup', up);
    };
    splitter.addEventListener('pointermove', move);
    splitter.addEventListener('pointerup', up);
  });

  // Collapse buttons on each side window. A first visit starts with Robot settings collapsed,
  // so the charts fit on a laptop screen; after that, the user's own choice is remembered.
  const collapsed = new Set(saved.collapsed ?? ['specs-window']);
  for (const win of document.querySelectorAll('.window')) {
    const button = win.querySelector('.collapse');
    const apply = () => {
      const isCollapsed = collapsed.has(win.id);
      win.classList.toggle('collapsed', isCollapsed);
      button.textContent = isCollapsed ? '+' : '–';
      button.title = isCollapsed ? 'Expand' : 'Collapse';
      button.setAttribute('aria-expanded', String(!isCollapsed));
    };
    button.addEventListener('click', () => {
      if (collapsed.has(win.id)) collapsed.delete(win.id);
      else collapsed.add(win.id);
      save({ collapsed: [...collapsed] });
      apply();
    });
    apply();
  }
}
