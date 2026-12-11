// Play bar: moves the robot along a path using the server's motion profile (time and speed at
// every 2 cm sample). Real time or slow motion; the timeline slider scrubs through time.

import * as THREE from 'three';
import { units } from './units.js';

const SPEEDS = [0.25, 0.5, 1];

export class Playback {
  constructor(fieldView, editor, elements) {
    this.view = fieldView;
    this.editor = editor;
    this.el = elements; // {bar, play, speed, slider, time, path, readout}
    // Hooks for the charts: onPath(analysis, title) when the shown path changes, onTime(t) on every move.
    this.onPath = elements.onPath ?? (() => {});
    this.onTime = elements.onTime ?? (() => {});
    this.pathIndex = 0;
    this.time = 0;
    this.playing = false;
    this.rate = 1;
    this.last = null;

    this.group = new THREE.Group();
    this.group.visible = false;
    this.view.overlay.add(this.group);

    this.el.play.addEventListener('click', () => (this.playing ? this.pause() : this.play()));
    this.el.speed.replaceChildren(...SPEEDS.map((s) => new Option(s === 1 ? 'Real time' : `${s}× slow-mo`, String(s))));
    this.el.speed.value = '1';
    this.el.speed.addEventListener('change', () => { this.rate = Number(this.el.speed.value); });
    this.el.slider.addEventListener('input', () => {
      this.pause();
      this.seek((Number(this.el.slider.value) / 1000) * this.duration());
    });
    this.el.path.addEventListener('change', () => {
      this.pathIndex = Number(this.el.path.value);
      this.showPath();
      this.seek(0);
    });
    window.addEventListener('keydown', (e) => {
      if (e.code === 'KeyK' && !e.metaKey && !e.ctrlKey && !e.target.closest?.('input, select, textarea')) {
        this.playing ? this.pause() : this.play();
      }
    });
    requestAnimationFrame((t) => this.frame(t));
  }

  // Called after every analysis: refresh the path list and keep the robot where it was.
  update() {
    const paths = this.editor.analysis;
    const options = paths.map((a, i) => (a?.motion ? new Option(`Path ${i + 1}`, String(i)) : null)).filter(Boolean);
    this.el.path.replaceChildren(...options);
    this.el.path.hidden = options.length < 2;
    // With nothing to play the bar stays (greyed out) instead of disappearing.
    const empty = options.length === 0;
    this.el.bar.classList.toggle('empty', empty);
    for (const control of [this.el.play, this.el.slider, this.el.speed]) if (control) control.disabled = empty;
    this.el.bar.title = empty ? 'Draw a path (Point to point or Curved) to play it' : '';
    if (!paths[this.pathIndex]?.motion) this.pathIndex = Number(options[0]?.value ?? 0);
    this.el.path.value = String(this.pathIndex);
    this.showPath();
    this.buildRobot();
    // Link option ?t=1.5 puts the robot 1.5 s into the path (useful for sharing a moment).
    const linked = Number(new URLSearchParams(location.search).get('t'));
    if (!this.usedLink && Number.isFinite(linked) && linked > 0) {
      this.usedLink = true;
      this.time = linked;
    }
    this.seek(Math.min(this.time, this.duration()));
  }

  showPath() {
    const count = this.editor.analysis.filter((a) => a?.motion).length;
    this.onPath(this.editor.analysis[this.pathIndex], count > 1 ? `Path ${this.pathIndex + 1}` : '');
  }

  samples() {
    return this.editor.analysis[this.pathIndex]?.samples ?? [];
  }

  duration() {
    const s = this.samples();
    return s.length ? s.at(-1).t : 0;
  }

  play() {
    if (!this.samples().length) return;
    if (this.time >= this.duration() - 1e-6) this.time = 0;
    this.playing = true;
    this.last = null;
    this.el.play.textContent = '⏸ Pause';
  }

  pause() {
    this.playing = false;
    this.el.play.textContent = '▶ Play';
  }

  frame(now) {
    if (this.playing) {
      if (this.last != null) this.seek(this.time + ((now - this.last) / 1000) * this.rate);
      this.last = now;
      if (this.time >= this.duration()) this.pause();
    }
    requestAnimationFrame((t) => this.frame(t));
  }

  // Put the robot where it is at time t (linear between samples).
  seek(t) {
    const samples = this.samples();
    this.time = Math.max(0, Math.min(t, this.duration()));
    const total = this.duration();
    this.el.slider.value = total ? String(Math.round((this.time / total) * 1000)) : '0';
    this.onTime(this.time);
    if (!samples.length) {
      this.group.visible = false;
      this.view.setRobotPose?.(null);
      this.el.time.textContent = '';
      this.el.readout.textContent = 'Draw a path to play it';
      return;
    }
    let lo = 0;
    let hi = samples.length - 1;
    while (hi - lo > 1) {
      const mid = (lo + hi) >> 1;
      if (samples[mid].t <= this.time) lo = mid;
      else hi = mid;
    }
    const a = samples[lo];
    const b = samples[hi];
    const f = b.t > a.t ? (this.time - a.t) / (b.t - a.t) : 0;
    const x = a.x + (b.x - a.x) * f;
    const y = a.y + (b.y - a.y) * f;
    let dh = b.heading_deg - a.heading_deg;
    dh = ((dh + 540) % 360) - 180;
    const heading = a.heading_deg + dh * f;
    const v = a.v + (b.v - a.v) * f;
    this.group.visible = true;
    this.group.position.set(x, y, 0.03);
    this.view.setRobotPose?.({ x, y }); // tilting field parts (2023 CHARGE STATION) react to it
    this.group.rotation.z = (heading * Math.PI) / 180;
    const u = units();
    const speed = u.speed.unit === 'm/s' ? `${v.toFixed(2)} m/s` : `${(v * 3.28084).toFixed(1)} ft/s`;
    const what = a.limit === 'start' ? 'starting' : { accel: 'speeding up', brake: 'braking', cruise: `held back by ${LIMIT_TEXT[a.limit] ?? a.limit}` }[a.phase] ?? '';
    this.el.time.textContent = `${this.time.toFixed(2)} / ${total.toFixed(2)} s`;
    // Loops: "lap 2 of 3", then "after the loop" on the exit (lap = repeat there).
    const repeat = this.editor.analysis[this.pathIndex]?.cycle?.repeat;
    const lap = repeat == null || a.lap == null ? '' : a.lap < repeat ? `lap ${a.lap + 1} of ${repeat} · ` : 'after the loop · ';
    this.el.readout.textContent = `${lap}${speed} · ${what}`;
    this.el.readout.title = this.el.readout.textContent; // the full text if it's cut off
  }

  buildRobot() {
    for (const child of this.group.children) child.traverse((o) => { o.geometry?.dispose(); o.material?.dispose(); });
    this.group.clear();
    const { length, width } = this.editor.robotSize();
    const material = (color, opacity) => new THREE.MeshBasicMaterial({ color, transparent: true, opacity, depthTest: false, depthWrite: false });
    const body = new THREE.Mesh(new THREE.PlaneGeometry(length, width), material(0xf2b632, 0.85));
    const front = new THREE.Mesh(
      new THREE.ShapeGeometry(new THREE.Shape([
        new THREE.Vector2(length * 0.45, 0), new THREE.Vector2(length * 0.1, width * 0.22), new THREE.Vector2(length * 0.1, -width * 0.22),
      ])),
      material(0x1a1a1a, 1),
    );
    body.renderOrder = 30;
    front.renderOrder = 31;
    this.group.add(body, front);
  }
}

const LIMIT_TEXT = {
  'speed mode': 'the speed mode',
  'top speed': 'top speed',
  curve: 'the curve',
  'sharp corner': 'a sharp corner',
  turning: 'turning',
  spinning: 'spinning',
  bump: 'the BUMP',
  'defense zone': 'defense',
  stop: 'a stop',
  start: 'the start',
};
