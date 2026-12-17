// Field window: draws the field with three.js and switches between the 2D and 3D views.
//
// Coordinates follow the field file (WPILib convention): x along the field's long side,
// y across it, z up, all in meters. The 2D view is the same scene seen straight down
// through a flat (orthographic) camera, so anything drawn lines up in both views.

import * as THREE from 'three';
import { climbables } from './ground.js';
import { cssColor } from './theme.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

const ALLIANCE_COLORS = { red: 0xd94141, blue: 0x3b74d9 };

// How each kind of field element is drawn. "flat" kinds are painted on the carpet.
const ELEMENT_STYLE = {
  obstacle: { color: 0x6b7685, opacity: 1 },
  wall: { color: 0x8a94a3, opacity: 1 },
  bump: { color: 0xc9a227, opacity: 1 },
  passage: { color: 0x7f8ea3, opacity: 0.9 },
  climb: { color: 0x8e5cc9, opacity: 1 },
  zone: { flat: true, opacity: 0.18 },
  line: { flat: true, opacity: 0.9 },
};

const VIEW_MARGIN_M = 1.0;        // empty space around the field in the 2D view
const TILT_3D_RAD = THREE.MathUtils.degToRad(55);
const TRANSITION_MS = 700;
const OVERHEAD_EPSILON = 1e-3;    // a perfectly vertical camera has no defined "up"

export class FieldView {
  constructor(container, { onHover, onPointer, onDoubleClick } = {}) {
    this.container = container;
    this.onHover = onHover ?? (() => {});
    // Drawing tools: onPointer({type: 'down'|'move'|'up', point, event}) in field meters (2D only).
    this.onPointer = onPointer ?? (() => false);
    this.onDoubleClick = onDoubleClick ?? (() => false);
    this.mode = '2d';
    this.field = null;
    this.transition = null;

    this.renderer = new THREE.WebGLRenderer({ antialias: true, stencil: true }); // stencil: gray areas shade once
    this.renderer.setPixelRatio(window.devicePixelRatio);
    container.appendChild(this.renderer.domElement);

    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(cssColor('--bg') || '#12151b');
    this.scene.add(new THREE.HemisphereLight(0xffffff, 0x404040, 2.2));
    const sun = new THREE.DirectionalLight(0xffffff, 1.6);
    sun.position.set(4, -6, 10);
    this.scene.add(sun);

    // 3D: perspective camera with z up, orbited with the mouse.
    this.perspCamera = new THREE.PerspectiveCamera(45, 1, 0.05, 300);
    this.perspCamera.up.set(0, 0, 1);
    this.controls3d = new OrbitControls(this.perspCamera, this.renderer.domElement);
    this.controls3d.enableDamping = true;
    this.controls3d.maxPolarAngle = THREE.MathUtils.degToRad(85);

    // 2D: flat camera looking straight down; screen up = +y.
    this.orthoCamera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.1, 300);
    this.orthoCamera.up.set(0, 1, 0);
    this.controls2d = new OrbitControls(this.orthoCamera, this.renderer.domElement);
    this.controls2d.enableRotate = false;
    this.controls2d.screenSpacePanning = true;
    // The left button belongs to the drawing tools; right-drag pans, scroll zooms.
    this.controls2d.mouseButtons = { LEFT: -1, MIDDLE: THREE.MOUSE.DOLLY, RIGHT: THREE.MOUSE.PAN };
    // Until the user pans or zooms, the 2D view keeps the whole field in view when the
    // window is resized. Double-click resets it.
    this.autoFit2d = true;
    this.controls2d.addEventListener('start', () => { this.autoFit2d = false; });
    this.renderer.domElement.addEventListener('dblclick', (e) => {
      if (this.mode !== '2d' || this.transition) return;
      if (!this.onDoubleClick({ point: this.floorPoint(e), event: e })) this.fit2d();
    });

    this.fieldGroup = new THREE.Group();
    this.scene.add(this.fieldGroup);
    // Plans (paths, zones, gray areas) are drawn here, on top of the field.
    this.overlay = new THREE.Group();
    this.scene.add(this.overlay);

    this.raycaster = new THREE.Raycaster();
    this.pointer = new THREE.Vector2();
    const canvas = this.renderer.domElement;
    canvas.addEventListener('pointermove', (e) => {
      this.handlePointerMove(e);
      if (this.canDraw()) this.onPointer({ type: 'move', point: this.floorPoint(e), event: e });
    });
    canvas.addEventListener('pointerdown', (e) => {
      if (e.button !== 0 || !this.canDraw()) return;
      canvas.setPointerCapture(e.pointerId);
      this.onPointer({ type: 'down', point: this.floorPoint(e), event: e });
    });
    canvas.addEventListener('pointerup', (e) => {
      if (e.button !== 0 || !this.canDraw()) return;
      this.onPointer({ type: 'up', point: this.floorPoint(e), event: e });
    });
    canvas.addEventListener('contextmenu', (e) => e.preventDefault()); // right-drag pans
    this.setupTrackpadAndSpacePan(canvas);
    this.renderer.domElement.addEventListener('pointerleave', () => this.onHover(null));

    new ResizeObserver(() => this.resize()).observe(container);
    this.resize();
    this.setActiveControls();
    this.renderer.setAnimationLoop((t) => this.tick(t));
  }

  get activeCamera() {
    return this.mode === '2d' && !this.transition ? this.orthoCamera : this.perspCamera;
  }

  // ---------- Field drawing ----------

  setField(field) {
    this.field = field;
    this.fieldGroup.clear();
    const { length, width } = field.size;

    const carpet = new THREE.Mesh(
      new THREE.PlaneGeometry(length, width),
      new THREE.MeshStandardMaterial({ color: 0x3a3f47 }),
    );
    carpet.position.set(length / 2, width / 2, 0);
    this.fieldGroup.add(carpet);
    this.fieldGroup.add(makeGrid(length, width, 1.0));
    this.addPerimeter(field);

    this.tilters = [];
    for (const element of displayElements(field.elements ?? [])) {
      let object = makeElement(element);
      if (object && element.tilt) object = this.makeTilter(element, object);
      if (object) this.fieldGroup.add(object);
    }
    this.ground = climbables(field.elements ?? [], this.tilters); // what the Play robot climbs (ground.js)

    this.fit2d();
    if (this.mode === '3d') this.placePerspective(this.default3dState());
  }

  addPerimeter(field) {
    const perimeter = field.perimeter ?? {};
    const points = perimeter.boundary ?? rectangle(0, 0, field.size.length, field.size.width);
    const height = perimeter.wall_height ?? 0.5;
    const thickness = perimeter.wall_thickness ?? 0.1;
    const material = new THREE.MeshStandardMaterial({ color: 0x9aa4b2, transparent: true, opacity: 0.85 });
    const ccw = signedArea(points) > 0;

    for (let i = 0; i < points.length; i++) {
      const [ax, ay] = points[i];
      const [bx, by] = points[(i + 1) % points.length];
      const edgeLength = Math.hypot(bx - ax, by - ay);
      if (edgeLength === 0) continue;
      // Outward normal: to the right of the edge for a counter-clockwise boundary.
      let nx = (by - ay) / edgeLength;
      let ny = -(bx - ax) / edgeLength;
      if (!ccw) { nx = -nx; ny = -ny; }
      const wall = new THREE.Mesh(new THREE.BoxGeometry(edgeLength + thickness * 2, thickness, height), material);
      wall.position.set((ax + bx) / 2 + nx * thickness / 2, (ay + by) / 2 + ny * thickness / 2, height / 2);
      wall.rotation.z = Math.atan2(by - ay, bx - ax);
      wall.userData.element = { name: 'Field perimeter', type: 'wall' };
      this.fieldGroup.add(wall);
    }
  }

  // ---------- Views and the 2D ⇄ 3D transition ----------

  setMode(mode, { instant = false } = {}) {
    if (mode === this.mode || !this.field) return;
    const from = this.currentPerspectiveState();
    this.mode = mode;
    const to = mode === '3d' ? this.default3dState() : this.overheadState(this.fieldCenter(), this.fit2dHeight());
    if (instant) this.jumpTo(to);
    else this.startTransition(from, to);
  }

  // Place the camera immediately, without animating.
  jumpTo(state) {
    this.transition = null;
    this.placePerspective(state);
    if (this.mode === '2d') this.fit2d();
    this.setActiveControls();
  }

  // A perspective camera pose described as target + distance + angles (z-up spherical).
  currentPerspectiveState() {
    if (this.mode === '2d') {
      // Start from exactly what the 2D view shows: same center, same visible height.
      const visibleHeight = (this.orthoCamera.top - this.orthoCamera.bottom) / this.orthoCamera.zoom;
      return this.overheadState(this.controls2d.target.clone(), visibleHeight);
    }
    const offset = this.perspCamera.position.clone().sub(this.controls3d.target);
    const radius = offset.length();
    return {
      target: this.controls3d.target.clone(),
      radius,
      polar: Math.acos(THREE.MathUtils.clamp(offset.z / radius, -1, 1)),
      azimuth: Math.atan2(offset.y, offset.x),
    };
  }

  overheadState(target, visibleHeight) {
    const fov = THREE.MathUtils.degToRad(this.perspCamera.fov);
    return {
      target,
      radius: visibleHeight / 2 / Math.tan(fov / 2),
      polar: OVERHEAD_EPSILON,
      azimuth: -Math.PI / 2, // camera on the -y side, so screen up is +y like the 2D view
    };
  }

  default3dState() {
    const fov = THREE.MathUtils.degToRad(this.perspCamera.fov);
    const { length, width } = this.field.size;
    const fitWidth = (length + VIEW_MARGIN_M) / this.perspCamera.aspect;
    const visible = Math.max(width + VIEW_MARGIN_M, fitWidth);
    return {
      target: this.fieldCenter(),
      radius: (visible / 2 / Math.tan(fov / 2)) * 1.35, // extra room: the tilted near edge looks wider
      polar: TILT_3D_RAD,
      azimuth: -Math.PI / 2,
    };
  }

  // 3D only: fly the camera to look at a spot on the field (meters), from `distance` away.
  focusOn(x, y, distance, azimuthDeg = -90, tiltDeg = 55, { instant = false } = {}) {
    if (this.mode !== '3d') return;
    const to = {
      target: new THREE.Vector3(x, y, 0),
      radius: distance,
      polar: THREE.MathUtils.degToRad(tiltDeg),
      azimuth: THREE.MathUtils.degToRad(azimuthDeg),
    };
    if (instant) this.jumpTo(to);
    else this.startTransition(this.currentPerspectiveState(), to);
  }

  startTransition(from, to) {
    // Turn the shortest way around.
    let dAz = to.azimuth - from.azimuth;
    dAz = Math.atan2(Math.sin(dAz), Math.cos(dAz));
    this.transition = { from, to: { ...to, azimuth: from.azimuth + dAz }, start: performance.now() };
    this.setActiveControls();
  }

  // ---------- Tilting elements (2023 CHARGE STATION) ----------
  // Drawing only: the platform tips toward a robot on it and sways back like a damped spring.
  // The motion profile still treats the element as a fixed bump.

  makeTilter(element, object) {
    const xs = element.shape.polygon.map((p) => p[0]);
    const ys = element.shape.polygon.map((p) => p[1]);
    const center = new THREE.Vector3((Math.min(...xs) + Math.max(...xs)) / 2, (Math.min(...ys) + Math.max(...ys)) / 2, element.tilt.pivot_z ?? 0);
    const pivot = new THREE.Group();
    pivot.position.copy(center);
    object.position.sub(center);
    pivot.add(object);
    const along = element.tilt.axis === 'y' ? xs : ys; // the robot's position across the hinge axis
    this.tilters.push({
      element, pivot, center,
      half: (Math.max(...along) - Math.min(...along)) / 4, // tips fully once the robot is a quarter-depth off center
      max: THREE.MathUtils.degToRad(element.tilt.max_deg), angle: 0, speed: 0,
    });
    return pivot;
  }

  // Robot position from the Play bar ({x, y, wheels: [{x, y}]} in meters), or null when no robot is shown.
  setRobotPose(pose) {
    this.robotPose = pose;
  }

  updateTilters(dt) {
    let moved = false;
    for (const t of this.tilters ?? []) {
      // The weight sits where the wheels on the platform are, so it tips as the first ones roll on.
      const on = (this.robotPose?.wheels ?? []).filter((w) => insidePolygon(w, t.element.shape.polygon));
      let target = 0;
      if (on.length) {
        const p = { x: on.reduce((a, w) => a + w.x, 0) / on.length, y: on.reduce((a, w) => a + w.y, 0) / on.length };
        const offset = t.element.tilt.axis === 'y' ? p.x - t.center.x : p.y - t.center.y;
        target = t.max * Math.max(-1, Math.min(1, offset / t.half));
      }
      // Damped spring toward the target: a little overshoot, then it settles (about 1 s).
      const stiffness = 40;
      const damping = 4;
      t.speed += (stiffness * (target - t.angle) - damping * t.speed) * dt;
      t.angle += t.speed * dt;
      // Rotating about +y lowers the +x side, so a robot past the center tips that side down.
      if (t.element.tilt.axis === 'y') t.pivot.rotation.y = t.angle;
      else t.pivot.rotation.x = -t.angle;
      if (Math.abs(t.angle - (t.drawnAngle ?? 0)) > 0.002) { t.drawnAngle = t.angle; moved = true; }
    }
    if (moved) this.onGroundMove?.(); // drawings lying on a tipping platform move with it
  }

  tick(now) {
    const dt = Math.min(0.05, ((now - (this.lastTick ?? now)) / 1000) || 0);
    this.lastTick = now;
    this.updateTilters(dt);
    if (this.transition) {
      const { from, to, start } = this.transition;
      const t = Math.min(1, (now - start) / TRANSITION_MS);
      const k = t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; // ease in-out
      this.placePerspective({
        target: from.target.clone().lerp(to.target, k),
        radius: THREE.MathUtils.lerp(from.radius, to.radius, k),
        polar: THREE.MathUtils.lerp(from.polar, to.polar, k),
        azimuth: THREE.MathUtils.lerp(from.azimuth, to.azimuth, k),
      });
      if (t >= 1) {
        this.transition = null;
        if (this.mode === '2d') this.fit2d();
        this.setActiveControls();
      }
    } else if (this.mode === '3d') {
      this.controls3d.update();
    }
    this.renderer.render(this.scene, this.activeCamera);
  }

  placePerspective({ target, radius, polar, azimuth }) {
    const s = Math.sin(polar);
    this.perspCamera.position.set(
      target.x + radius * s * Math.cos(azimuth),
      target.y + radius * s * Math.sin(azimuth),
      target.z + radius * Math.cos(polar),
    );
    this.perspCamera.lookAt(target);
    this.controls3d.target.copy(target);
  }

  // Called when the color mode changes: the space around the field follows the page background.
  applyTheme() {
    this.scene.background = new THREE.Color(cssColor('--bg') || '#12151b');
  }

  setActiveControls() {
    const busy = Boolean(this.transition);
    this.controls2d.enabled = !busy && this.mode === '2d';
    this.controls3d.enabled = !busy && this.mode === '3d';
  }

  fieldCenter() {
    const { length, width } = this.field.size;
    return new THREE.Vector3(length / 2, width / 2, 0);
  }

  fit2dHeight() {
    const { length, width } = this.field.size;
    const aspect = this.aspect();
    return Math.max(width + 2 * VIEW_MARGIN_M, (length + 2 * VIEW_MARGIN_M) / aspect);
  }

  fit2d() {
    if (!this.field) return;
    this.autoFit2d = true;
    const h = this.fit2dHeight();
    const w = h * this.aspect();
    Object.assign(this.orthoCamera, { left: -w / 2, right: w / 2, top: h / 2, bottom: -h / 2, zoom: 1 });
    const c = this.fieldCenter();
    this.orthoCamera.position.set(c.x, c.y, 100);
    this.orthoCamera.lookAt(c);
    this.orthoCamera.updateProjectionMatrix();
    this.controls2d.target.copy(c);
    this.controls2d.update();
  }

  aspect() {
    const { clientWidth: w, clientHeight: h } = this.container;
    return h > 0 ? w / h : 1;
  }

  resize() {
    const { clientWidth: w, clientHeight: h } = this.container;
    if (w === 0 || h === 0) return;
    // Setting a canvas's size, even to the same size, clears it: skip it when nothing changed.
    if (w === this.size?.w && h === this.size?.h) return;
    this.size = { w, h };
    this.renderer.setSize(w, h, false);
    this.perspCamera.aspect = w / h;
    this.perspCamera.updateProjectionMatrix();
    if (this.mode === '2d' && this.autoFit2d && !this.transition && this.field) {
      this.fit2d();
      return;
    }
    // The user has zoomed: keep the same visible height, widen or narrow the sides.
    const visibleH = this.orthoCamera.top - this.orthoCamera.bottom;
    const halfW = (visibleH * (w / h)) / 2;
    this.orthoCamera.left = -halfW;
    this.orthoCamera.right = halfW;
    this.orthoCamera.updateProjectionMatrix();
  }

  // ---------- Panning on a laptop ----------

  // Trackpads: two-finger scroll pans and pinch zooms (the browser reports a pinch as a wheel
  // event with ctrlKey). A mouse wheel still zooms. Holding Space turns the left button into pan.
  // Trackpad two-finger scroll pans; a mouse wheel zooms. Chrome and Safari report wheelDeltaY,
  // which a mouse wheel sends in steps of 120 (even when macOS smooths and speeds up the wheel and
  // deltaY becomes fractional, which fooled the old check); a trackpad sends any number. Firefox
  // has no wheelDeltaY: line-based or big whole steps mean a wheel. One gesture keeps its answer.
  isTrackpadScroll(e) {
    const now = performance.now();
    if (this.wheelGesture && now - this.wheelGesture.at < 120) {
      this.wheelGesture.at = now;
      return this.wheelGesture.trackpad;
    }
    let trackpad;
    if (e.deltaX !== 0) trackpad = true; // sideways movement: only trackpads do that
    else if (e.wheelDeltaY) trackpad = Math.abs(e.wheelDeltaY) % 120 !== 0;
    else trackpad = e.deltaMode === 0 && (!Number.isInteger(e.deltaY) || Math.abs(e.deltaY) < 40);
    this.wheelGesture = { at: now, trackpad };
    return trackpad;
  }

  setupTrackpadAndSpacePan(canvas) {
    this.container.addEventListener('wheel', (e) => {
      if (this.mode !== '2d' || this.transition || e.ctrlKey) return; // pinch: OrbitControls zooms
      if (!this.isTrackpadScroll(e)) return; // a mouse wheel zooms (OrbitControls)
      e.preventDefault();
      e.stopPropagation(); // keep OrbitControls from zooming
      const mpp = this.metersPerPixel();
      const move = new THREE.Vector3(e.deltaX * mpp, -e.deltaY * mpp, 0);
      this.orthoCamera.position.add(move);
      this.controls2d.target.add(move);
      this.controls2d.update();
      this.autoFit2d = false;
      this.controls2d.dispatchEvent({ type: 'change' });
    }, { capture: true, passive: false });

    this.spacePan = false;
    const typing = (e) => e.target.closest?.('input, select, textarea, summary, button');
    window.addEventListener('keydown', (e) => {
      if (e.code !== 'Space' || typing(e) || this.mode !== '2d') return;
      e.preventDefault();
      if (this.spacePan) return;
      this.spacePan = true;
      this.controls2d.mouseButtons.LEFT = THREE.MOUSE.PAN;
      canvas.style.cursor = 'grab';
    });
    window.addEventListener('keyup', (e) => {
      if (e.code !== 'Space' || !this.spacePan) return;
      this.spacePan = false;
      this.controls2d.mouseButtons.LEFT = -1;
      canvas.style.cursor = '';
    });
  }

  // ---------- Pointer helpers for the drawing tools ----------

  canDraw() {
    return this.mode === '2d' && !this.transition && Boolean(this.field) && !this.spacePan;
  }

  // Where the pointer is on the carpet (z = 0), in field meters.
  floorPoint(event) {
    const rect = this.renderer.domElement.getBoundingClientRect();
    this.pointer.set(
      ((event.clientX - rect.left) / rect.width) * 2 - 1,
      -((event.clientY - rect.top) / rect.height) * 2 + 1,
    );
    this.raycaster.setFromCamera(this.pointer, this.activeCamera);
    const p = new THREE.Vector3();
    return this.raycaster.ray.intersectPlane(new THREE.Plane(new THREE.Vector3(0, 0, 1), 0), p) ? { x: p.x, y: p.y } : null;
  }

  // Size of one screen pixel in meters (2D view), so click targets stay the same size on screen.
  // Where a spot on the field is drawn, in css pixels from the canvas' top left corner.
  toScreen(x, y) {
    this.activeCamera.updateMatrixWorld();
    const p = new THREE.Vector3(x, y, 0).project(this.activeCamera);
    return { x: ((p.x + 1) / 2) * this.container.clientWidth, y: ((1 - p.y) / 2) * this.container.clientHeight };
  }

  metersPerPixel() {
    const visible = (this.orthoCamera.top - this.orthoCamera.bottom) / this.orthoCamera.zoom;
    return visible / Math.max(1, this.container.clientHeight);
  }

  // ---------- Hover: element name and field coordinates ----------

  handlePointerMove(event) {
    const rect = this.renderer.domElement.getBoundingClientRect();
    this.pointer.set(
      ((event.clientX - rect.left) / rect.width) * 2 - 1,
      -((event.clientY - rect.top) / rect.height) * 2 + 1,
    );
    this.raycaster.setFromCamera(this.pointer, this.activeCamera);
    const hits = this.raycaster.intersectObjects(this.fieldGroup.children, true);
    const hit = hits.find((h) => h.object.userData.element);
    const floorPoint = new THREE.Vector3();
    const onFloor = this.raycaster.ray.intersectPlane(new THREE.Plane(new THREE.Vector3(0, 0, 1), 0), floorPoint);
    this.onHover({
      element: hit?.object.userData.element ?? null,
      point: onFloor ? { x: floorPoint.x, y: floorPoint.y } : null,
    });
  }
}

// ---------- Helpers ----------

function rectangle(x, y, w, h) {
  return [[x, y], [x + w, y], [x + w, y + h], [x, y + h]];
}

function signedArea(points) {
  let a = 0;
  for (let i = 0; i < points.length; i++) {
    const [x1, y1] = points[i];
    const [x2, y2] = points[(i + 1) % points.length];
    a += x1 * y2 - x2 * y1;
  }
  return a / 2;
}

function makeGrid(length, width, step) {
  const vertices = [];
  for (let x = 0; x <= length + 1e-9; x += step) vertices.push(x, 0, 0.001, x, width, 0.001);
  for (let y = 0; y <= width + 1e-9; y += step) vertices.push(0, y, 0.001, length, y, 0.001);
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(vertices, 3));
  return new THREE.LineSegments(geometry, new THREE.LineBasicMaterial({ color: 0x4a515c }));
}

function elementColor(element, style) {
  if (element.color) return new THREE.Color(element.color);
  if (element.alliance && style.flat) return new THREE.Color(ALLIANCE_COLORS[element.alliance]);
  const base = new THREE.Color(style.color ?? 0x888888);
  // Tint alliance-owned solid elements slightly toward their alliance color.
  if (element.alliance) base.lerp(new THREE.Color(ALLIANCE_COLORS[element.alliance]), 0.35);
  return base;
}

function insidePolygon(p, poly) {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i];
    const [xj, yj] = poly[j];
    if ((yi > p.y) !== (yj > p.y) && p.x < ((xj - xi) * (p.y - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

// Fields imported from CAD describe some elements as many small grid cells (the 2025 BARGE is
// 113 passage cells with 41 different heights). That detail is right for collisions (the server
// uses every cell), but drawn cell by cell it is a wall of small gray boxes. For the picture only,
// passages with the same name and MERGE_CELLS or more cells become one see-through block: the
// cells' bounding rectangle, from their lowest clearance to their highest top.
const MERGE_CELLS = 4;

function displayElements(elements) {
  const groups = new Map();
  for (const e of elements) {
    if (e.type !== 'passage' || !e.name || !e.shape?.polygon) continue;
    if (!groups.has(e.name)) groups.set(e.name, []);
    groups.get(e.name).push(e);
  }
  const merged = new Map();
  for (const [name, cells] of groups) {
    if (cells.length < MERGE_CELLS) continue;
    const xs = cells.flatMap((c) => c.shape.polygon.map((p) => p[0]));
    const ys = cells.flatMap((c) => c.shape.polygon.map((p) => p[1]));
    const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
    merged.set(name, {
      ...cells[0],
      id: `${cells[0].id}_display`,
      open: true,
      shape: { polygon: [[x0, y0], [x1, y0], [x1, y1], [x0, y1]] },
      clearance: Math.min(...cells.map((c) => c.clearance ?? 0)),
      height: Math.max(...cells.map((c) => c.height ?? 0)),
      note: `${cells[0].note ?? ''} (drawn simplified: ${cells.length} pieces; collisions use every piece)`.trim(),
    });
  }
  const out = [];
  for (const e of elements) {
    if (e.type === 'passage' && merged.has(e.name)) {
      if (merged.get(e.name)) out.push(merged.get(e.name));
      merged.set(e.name, null); // draw the merged block once
    } else {
      out.push(e);
    }
  }
  return out;
}

function makeElement(element) {
  const style = ELEMENT_STYLE[element.type];
  const points = element.shape?.polygon;
  if (!style || !points || points.length < 3) {
    console.warn('Skipping field element I do not know how to draw:', element);
    return null;
  }
  const shape = new THREE.Shape(points.map(([x, y]) => new THREE.Vector2(x, y)));
  const color = elementColor(element, style);
  const group = new THREE.Group();

  if (style.flat) {
    const mesh = new THREE.Mesh(
      new THREE.ShapeGeometry(shape),
      new THREE.MeshBasicMaterial({ color, transparent: true, opacity: style.opacity, depthWrite: false }),
    );
    mesh.position.z = element.type === 'line' ? 0.004 : 0.003;
    mesh.userData.element = element;
    group.add(mesh);
    return group;
  }

  if (element.profile) {
    const mesh = makeProfileMesh(element, points, color, style);
    group.add(mesh);
    const edges = new THREE.LineSegments(
      new THREE.EdgesGeometry(mesh.geometry, 20),
      new THREE.LineBasicMaterial({ color: 0x111111, transparent: true, opacity: 0.6 }),
    );
    edges.matrixAutoUpdate = false;
    edges.matrix.copy(mesh.matrix);
    group.add(edges);
    return group;
  }

  // Solid elements are extruded straight up from z_base to z_base + height.
  // A passage (e.g. a trench) is drawn from its clearance height up, so robots fit under it.
  const base = element.type === 'passage' ? element.clearance ?? 0 : element.z_base ?? 0;
  const height = Math.max(0.01, (element.height ?? 0.3) - base);
  const geometry = new THREE.ExtrudeGeometry(shape, { depth: height, bevelEnabled: false });
  // An open truss (2024 STAGE) is mostly air: a faint fill with its outline, not a solid block.
  const opacity = element.open ? 0.12 : style.opacity;
  const mesh = new THREE.Mesh(
    geometry,
    new THREE.MeshStandardMaterial({ color, transparent: opacity < 1, opacity, depthWrite: !element.open }),
  );
  mesh.position.z = base;
  mesh.userData.element = element;
  group.add(mesh);

  const edges = new THREE.LineSegments(
    new THREE.EdgesGeometry(geometry),
    new THREE.LineBasicMaterial({ color: element.open ? color : 0x111111, transparent: true, opacity: element.open ? 0.9 : 0.6 }),
  );
  edges.position.z = base;
  group.add(edges);

  if (element.type === 'passage' || element.hanging) {
    // Show the footprint of things robots go under on the carpet too, so it is visible from above.
    const footprint = new THREE.Mesh(
      new THREE.ShapeGeometry(shape),
      new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.25, depthWrite: false }),
    );
    footprint.position.z = 0.002;
    footprint.userData.element = element;
    group.add(footprint);
  }
  return group;
}

// A profiled element: its cross-section (distance along one axis, height) is extruded across
// the element's rectangle in the other direction. Used for ramps (BUMP) and tapered posts.
function makeProfileMesh(element, polygon, color, style) {
  const { along, points, reversed } = element.profile;
  const xs = polygon.map((p) => p[0]);
  const ys = polygon.map((p) => p[1]);
  const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  const span = along === 'x' ? x1 - x0 : y1 - y0;
  const width = along === 'x' ? y1 - y0 : x1 - x0;

  const shape = new THREE.Shape(
    points.map(([u, z]) => new THREE.Vector2(reversed ? span - u : u, z)),
  );
  const geometry = new THREE.ExtrudeGeometry(shape, { depth: width, bevelEnabled: false });

  // The shape is drawn in its own (u, height) plane and extruded along its own z. Turn that
  // into field coordinates: u -> along-axis, height -> z (up), extrusion -> the other axis.
  const up = new THREE.Vector3(0, 0, 1);
  const matrix = new THREE.Matrix4();
  if (along === 'x') {
    matrix.makeBasis(new THREE.Vector3(1, 0, 0), up, new THREE.Vector3(0, -1, 0));
    matrix.setPosition(x0, y1, 0);
  } else {
    matrix.makeBasis(new THREE.Vector3(0, 1, 0), up, new THREE.Vector3(1, 0, 0));
    matrix.setPosition(x0, y0, 0);
  }
  const mesh = new THREE.Mesh(
    geometry,
    new THREE.MeshStandardMaterial({ color, transparent: style.opacity < 1, opacity: style.opacity }),
  );
  mesh.matrixAutoUpdate = false;
  mesh.matrix.copy(matrix);
  mesh.userData.element = element;
  return mesh;
}
