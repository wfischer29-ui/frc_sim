// Checklist pages (Kickoff, Data to collect): render a docs/*.md file (fetched from the server,
// so there's one copy) and turn every numbered step ("## 1. Download (10 min)") into a checklist
// item, with a stopwatch unless the page turns it off. Checkmarks and times are kept in
// localStorage on this computer. The <article id="runbook"> says which document to load:
// data-src (API path), data-store (localStorage key), data-stopwatch="off".

const root = document.getElementById('runbook');
const SRC = root.dataset.src ?? '/api/docs/kickoff';
const STORE_KEY = root.dataset.store ?? '5924sim.kickoff.v1';
const STOPWATCH = root.dataset.stopwatch !== 'off';
const totalEl = document.getElementById('total');

const state = load();
let ticker = null;

function load() {
  try {
    return JSON.parse(localStorage.getItem(STORE_KEY)) ?? { steps: {} };
  } catch {
    return { steps: {} };
  }
}

function save() {
  localStorage.setItem(STORE_KEY, JSON.stringify(state));
}

// ---------- A small Markdown renderer (only what KICKOFF.md uses) ----------

function escapeHtml(text) {
  return text.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
}

function inline(text) {
  return escapeHtml(text)
    .replace(/`([^`]+)`/g, '<code>$1</code>')
    .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
    .replace(/\[([^\]]+)\]\((https?:[^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>')
    .replace(/(^|[\s(])(https?:\/\/[^\s)<]+)/g, '$1<a href="$2" target="_blank" rel="noopener">$2</a>');
}

export function renderMarkdown(markdown) {
  const lines = markdown.split('\n');
  const out = [];
  let i = 0;
  while (i < lines.length) {
    const line = lines[i];
    if (/^ {4}\S/.test(line) || (line.trim() === '' && /^ {4}\S/.test(lines[i + 1] ?? '') && out.at(-1)?.startsWith('<pre'))) {
      const code = [];
      while (i < lines.length && (/^ {4}/.test(lines[i]) || (lines[i].trim() === '' && /^ {4}\S/.test(lines[i + 1] ?? '')))) {
        code.push(lines[i].slice(4));
        i++;
      }
      out.push(`<pre><code>${escapeHtml(code.join('\n'))}</code></pre>`);
      continue;
    }
    const heading = line.match(/^(#{1,3}) (.*)$/);
    if (heading) {
      out.push(`<h${heading[1].length}>${inline(heading[2])}</h${heading[1].length}>`);
      i++;
      continue;
    }
    if (line.startsWith('|')) {
      const rows = [];
      while (i < lines.length && lines[i].startsWith('|')) rows.push(lines[i++]);
      const cells = (row) => row.replace(/^\||\|$/g, '').split('|').map((c) => inline(c.trim()));
      const body = rows.slice(2).map((r) => `<tr>${cells(r).map((c) => `<td>${c}</td>`).join('')}</tr>`).join('');
      out.push(`<table><thead><tr>${cells(rows[0]).map((c) => `<th>${c}</th>`).join('')}</tr></thead><tbody>${body}</tbody></table>`);
      continue;
    }
    const item = line.match(/^(\s*)(-|\d+\.) (.*)$/);
    if (item) {
      const ordered = /\d/.test(item[2]);
      const items = [];
      while (i < lines.length) {
        const m = lines[i].match(/^(\s*)(-|\d+\.) (.*)$/);
        if (m && m[1].length === 0) items.push(m[3]);
        else if (m || /^\s{2,}\S/.test(lines[i])) items[items.length - 1] += ' ' + lines[i].trim().replace(/^- /, '· ');
        else break;
        i++;
      }
      const tag = ordered ? 'ol' : 'ul';
      out.push(`<${tag}>${items.map((t) => `<li>${inline(t)}</li>`).join('')}</${tag}>`);
      continue;
    }
    if (line.trim() === '') {
      i++;
      continue;
    }
    const para = [];
    while (i < lines.length && lines[i].trim() !== '' && !/^(#|\||\s*(-|\d+\.) |\s{4})/.test(lines[i])) para.push(lines[i++]);
    if (!para.length) para.push(lines[i++]);
    out.push(`<p>${inline(para.join(' '))}</p>`);
  }
  return out.join('\n');
}

// ---------- Checklist steps ----------

const STEP = /^\d+\.\s/; // "## 1. Download (10 min)" is a step

function formatTime(ms) {
  const s = Math.round(ms / 1000);
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
}

function elapsed(step) {
  return (step.ms ?? 0) + (step.started ? Date.now() - step.started : 0);
}

function buildSteps() {
  // Wrap each step heading and what follows it (until the next h2) in a section.
  for (const h2 of [...root.querySelectorAll('h2')]) {
    const title = h2.textContent;
    if (!STEP.test(title)) continue;
    const key = title.replace(/\s*\(.*\)\s*$/, '').trim();
    const section = document.createElement('section');
    section.className = 'step-section';
    h2.before(section);
    const header = document.createElement('div');
    header.className = 'step';
    const box = document.createElement('input');
    box.type = 'checkbox';
    box.setAttribute('aria-label', `Done: ${title}`);
    const watch = document.createElement('span');
    watch.className = 'stopwatch';
    const time = document.createElement('span');
    const toggle = document.createElement('button');
    watch.append(time, toggle);
    header.append(box, h2);
    if (STOPWATCH) header.append(watch);
    section.append(header);
    while (section.nextSibling && section.nextSibling.nodeName !== 'H2') section.append(section.nextSibling);

    const step = (state.steps[key] ??= { done: false, ms: 0, started: null });
    const refresh = () => {
      box.checked = step.done;
      section.classList.toggle('done', step.done);
      section.classList.toggle('running', Boolean(step.started));
      toggle.textContent = step.started ? '⏸ Stop' : elapsed(step) ? '▶ Resume' : '▶ Start';
      time.textContent = formatTime(elapsed(step));
    };
    box.addEventListener('change', () => {
      step.done = box.checked;
      if (step.done && step.started) {
        step.ms = elapsed(step);
        step.started = null;
      }
      save();
      refreshAll();
    });
    toggle.addEventListener('click', () => {
      if (step.started) {
        step.ms = elapsed(step);
        step.started = null;
      } else {
        step.started = Date.now();
      }
      save();
      refreshAll();
    });
    section.refresh = refresh;
  }
}

function refreshAll() {
  let total = 0;
  let done = 0;
  const sections = [...root.querySelectorAll('.step-section')];
  for (const s of sections) s.refresh();
  for (const step of Object.values(state.steps)) {
    total += elapsed(step);
    if (step.done) done++;
  }
  totalEl.textContent = `${done} / ${sections.length} done` + (STOPWATCH ? ` · ${formatTime(total)} total` : '');
  const running = Object.values(state.steps).some((s) => s.started);
  if (running && !ticker) ticker = setInterval(refreshAll, 1000);
  if (!running && ticker) {
    clearInterval(ticker);
    ticker = null;
  }
}

document.getElementById('reset').addEventListener('click', () => {
  if (!window.confirm(STOPWATCH ? 'Clear all checkmarks and times on this computer?' : 'Clear all checkmarks on this computer?')) return;
  state.steps = {};
  save();
  location.reload();
});

async function start() {
  try {
    const response = await fetch(SRC);
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    root.innerHTML = renderMarkdown(await response.text());
    buildSteps();
    refreshAll();
  } catch (err) {
    root.textContent = `Could not load the page: ${err.message}`;
  }
}

start();
