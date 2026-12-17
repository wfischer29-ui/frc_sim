// Play bar: moves the robot along a path using the server's motion profile (time and speed at
// every 2 cm sample). Real time or slow motion; the timeline slider scrubs through time.

import * as THREE from 'three';
import { restPose } from './ground.js';
import { units } from './units.js';
import { ACTIONS } from './actions.js';
import { cssColor, onThemeChange } from './theme.js';

const IN = 0.0254;
// Drawing only (no physics uses these): where the bumpers sit and the wheel size.
// ESTIMATE: bumpers 2.5-7.5 in above the floor; check the year's BUMPER ZONE rule at kickoff.
const BUMPER_BOTTOM = 2.5 * IN;
const BUMPER_TOP = 7.5 * IN;
const WHEEL_DIAMETER = 4 * IN; // ESTIMATE, unless Robot settings has a wheel size
const WHEEL_WIDTH = 1.5 * IN;
const UP = new THREE.Vector3(0, 0, 1);
const ALLIANCE = { red: 0xd94141, blue: 0x3b74d9 }; // as in field_view.js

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
    this.group.renderOrder = 40; // three.js sorts by a group's order first: after the editor's handles (10-17)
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
      this.buildRobot(); // bumper color follows where this path starts
      this.seek(0);
    });
    window.addEventListener('keydown', (e) => {
      if (e.code === 'KeyK' && !e.metaKey && !e.ctrlKey && !e.target.closest?.('input, select, textarea')) {
        this.playing ? this.pause() : this.play();
      }
    });
    onThemeChange(() => this.buildRobot()); // the frame uses the highlight color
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

  // How long to play: the whole path, or in auto until time runs out.
  duration() {
    const s = this.samples();
    return s.length ? Math.min(s.at(-1).t, this.auto()?.length_s ?? Infinity) : 0;
  }

  auto() {
    return this.editor.analysis[this.pathIndex]?.auto ?? null;
  }

  // What the robot is doing while it stands still: "scoring, 1.2 s to go".
  waiting(sample) {
    const pause = this.editor.analysis[this.pathIndex]?.motion?.pauses?.[sample.pause];
    if (!pause) return 'waiting';
    const left = Math.max(0, pause.t_end - this.time);
    return `${WAIT_TEXT[pause.kind] ?? ACTIONS[pause.action?.kind]?.doing ?? 'waiting'}, ${left.toFixed(1)} s to go`;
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
    // A tipping CHARGE STATION keeps swaying after the robot stops: stay on its surface.
    if (this.pose && this.view.tilters?.length) this.settle();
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
      this.pose = null;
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
    this.pose = { x, y, heading: (heading * Math.PI) / 180 };
    this.settle();
    const u = units();
    const speed = u.speed.unit === 'm/s' ? `${v.toFixed(2)} m/s` : `${(v * 3.28084).toFixed(1)} ft/s`;
    const what = a.phase === 'pause' ? this.waiting(a) : a.limit === 'start' ? 'starting' : { accel: 'speeding up', brake: 'braking', cruise: `held back by ${LIMIT_TEXT[a.limit] ?? a.limit}` }[a.phase] ?? '';
    // Auto counts down like the field timer; otherwise time so far / total.
    const auto = this.auto();
    const timeUp = auto?.fits === false && this.time >= total - 1e-6;
    this.el.time.textContent = auto?.length_s ? `⏱ ${Math.max(0, auto.length_s - this.time).toFixed(2)} s left` : `${this.time.toFixed(2)} / ${total.toFixed(2)} s`;
    // Loops: "lap 2 of 3", then "after the loop" on the exit (lap = repeat there).
    const repeat = this.editor.analysis[this.pathIndex]?.cycle?.repeat;
    const lap = repeat == null || a.lap == null ? '' : a.lap < repeat ? `lap ${a.lap + 1} of ${repeat} · ` : 'after the loop · ';
    this.el.readout.textContent = timeUp ? 'Time is up: auto ends here' : `${lap}${speed} · ${what}`;
    this.el.readout.title = this.el.readout.textContent; // the full text if it's cut off
  }

  // Rest the robot's wheels on the carpet, or on the BUMP or CHARGE STATION under them.
  settle() {
    const { x, y, heading } = this.pose;
    const { half, radius } = this.wheelbase();
    const rest = restPose(this.view.ground ?? [], { x, y, heading, half, radius });
    this.group.position.set(x, y, rest.z + 0.005); // a hair up, so it never flickers with the carpet
    const normal = new THREE.Vector3(-rest.front, -rest.left, 1).normalize();
    this.group.quaternion.setFromAxisAngle(UP, heading).multiply(new THREE.Quaternion().setFromUnitVectors(UP, normal));
    this.view.setRobotPose?.({ x, y, wheels: rest.wheels }); // tilting field parts react to it
  }

  settings() {
    return this.editor.robot ?? { frame_length_in: 27, frame_width_in: 27, bumper_thickness_in: 3.25, robot_height_in: 22 };
  }

  // From the robot's center to its wheels, and the wheel radius (meters).
  wheelbase() {
    const r = this.settings();
    const inset = r.wheel_inset_in ?? 2.75;
    const halfOf = (size) => Math.max(0.05, (size / 2 - inset) * IN);
    return { half: { l: halfOf(r.frame_length_in), w: halfOf(r.frame_width_in) }, radius: r.wheel_diameter_in ? (r.wheel_diameter_in * IN) / 2 : WHEEL_DIAMETER / 2 };
  }

  // The robot as a 3D box sized from Robot settings: the frame (L x W x robot height) in the
  // highlight color, and the bumpers as a thicker ring around its bottom, in the alliance color of
  // the side the path starts on. A dark arrow on the roof shows which way it faces.
  buildRobot() {
    for (const child of this.group.children) child.traverse((o) => { o.geometry?.dispose(); o.material?.dispose(); });
    this.group.clear();
    const r = this.settings();
    const frameL = r.frame_length_in * IN;
    const frameW = r.frame_width_in * IN;
    const bumper = r.bumper_thickness_in * IN;
    const height = Math.max(r.robot_height_in * IN, BUMPER_TOP + 0.02);
    // transparent (opacity 1) + renderOrder 40: drawn after the path overlay, so it covers the path
    // lines; still depth-tested, so field elements in front of it hide it in 3D.
    const solid = (color) => new THREE.MeshStandardMaterial({ color, roughness: 0.7, metalness: 0.05, transparent: true, opacity: 1 });
    const box = (l, w, h, x, y, z, material) => {
      const mesh = new THREE.Mesh(new THREE.BoxGeometry(l, w, h), material);
      mesh.position.set(x, y, z + h / 2);
      mesh.renderOrder = 40;
      return mesh;
    };
    // Frame, from the bottom of the bumpers to the robot's height; under it, the four wheels.
    const frame = box(frameL, frameW, height - BUMPER_BOTTOM, 0, 0, BUMPER_BOTTOM, solid(new THREE.Color(cssColor('--robot') || '#f2b632')));
    // Bumpers: four bars around the frame (the long sides run the full outer length).
    const start = this.editor.plan?.paths?.[this.pathIndex]?.waypoints?.[0];
    const fieldLength = this.view.field?.size?.length ?? 16.5;
    const color = start && start.x > fieldLength / 2 ? ALLIANCE.red : ALLIANCE.blue;
    const bumperMaterial = solid(color);
    const bh = BUMPER_TOP - BUMPER_BOTTOM;
    const outerL = frameL + 2 * bumper;
    const bars = [
      box(outerL, bumper, bh, 0, frameW / 2 + bumper / 2, BUMPER_BOTTOM, bumperMaterial),
      box(outerL, bumper, bh, 0, -(frameW / 2 + bumper / 2), BUMPER_BOTTOM, bumperMaterial),
      box(bumper, frameW, bh, frameL / 2 + bumper / 2, 0, BUMPER_BOTTOM, bumperMaterial),
      box(bumper, frameW, bh, -(frameL / 2 + bumper / 2), 0, BUMPER_BOTTOM, bumperMaterial),
    ];
    const { half, radius } = this.wheelbase();
    const wheels = [[1, 1], [1, -1], [-1, -1], [-1, 1]].map(([f, l]) => {
      const wheel = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius, WHEEL_WIDTH, 24), solid(0x22262d));
      wheel.position.set(f * half.l, l * half.w, radius);
      wheel.renderOrder = 40;
      return wheel;
    });
    // Facing arrow on the roof (+x of the robot is its front).
    const arrow = new THREE.Mesh(
      new THREE.ShapeGeometry(new THREE.Shape([
        new THREE.Vector2(frameL * 0.42, 0), new THREE.Vector2(frameL * 0.05, frameW * 0.25), new THREE.Vector2(frameL * 0.05, -frameW * 0.25),
      ])),
      new THREE.MeshBasicMaterial({ color: 0x1a1a1a, side: THREE.DoubleSide, transparent: true, opacity: 1 }),
    );
    arrow.renderOrder = 41;
    arrow.position.z = height + 0.002;
    this.group.add(frame, ...bars, ...wheels, arrow);
  }
}

// Standing still: a pause in the timeline (sim/profile.py insert_pauses).
const WAIT_TEXT = { turning: 'turning in place', defense: 'held up by defense' };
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
