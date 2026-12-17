// The ground the Play robot drives on: the carpet plus the parts it can climb (BUMPs, the 2023
// CHARGE STATION). Drawing only: the motion profile (sim/profile.py) has its own bump speed limit.

const inBox = (b, x, y) => x >= b.x0 && x <= b.x1 && y >= b.y0 && y <= b.y1;

// The climbable elements of a field, ready for surfaceHeight(). tilters (field_view.js) are the
// parts that tip: their surface moves with their current angle.
export function climbables(elements, tilters = []) {
  return elements.filter((e) => e.type === 'bump' && e.shape?.polygon).map((element) => {
    const xs = element.shape.polygon.map((p) => p[0]);
    const ys = element.shape.polygon.map((p) => p[1]);
    return { element, x0: Math.min(...xs), x1: Math.max(...xs), y0: Math.min(...ys), y1: Math.max(...ys),
      tilter: tilters.find((t) => t.element === element) ?? null };
  });
}

// Height of the surface at a point (meters; 0 = carpet).
export function surfaceHeight(parts, x, y) {
  let top = 0;
  for (const part of parts) if (inBox(part, x, y)) top = Math.max(top, partHeight(part, x, y));
  return top;
}

function partHeight({ element, x0, x1, y0, y1, tilter }, x, y) {
  const { profile } = element;
  if (!profile) return element.height ?? 0;
  const alongX = profile.along === 'x';
  const [lo, hi, at] = alongX ? [x0, x1, x] : [y0, y1, y];
  let line = profile.points.map(([u, z]) => [profile.reversed ? hi - u : lo + u, z]);
  // Tipped: turn the cross-section about its hinge (a positive angle lowers the +x or +y side).
  if (tilter?.angle && (element.tilt.axis === 'y') === alongX) {
    const c = alongX ? tilter.center.x : tilter.center.y;
    const { z: h } = tilter.center;
    const [cos, sin] = [Math.cos(tilter.angle), Math.sin(tilter.angle)];
    line = line.map(([u, z]) => [c + (u - c) * cos + (z - h) * sin, h - (u - c) * sin + (z - h) * cos]);
  }
  let top = 0;
  for (let i = 1; i < line.length; i++) {
    const [[ua, za], [ub, zb]] = [line[i - 1], line[i]];
    if (at < Math.min(ua, ub) || at > Math.max(ua, ub)) continue;
    top = Math.max(top, ua === ub ? Math.max(za, zb) : za + ((zb - za) * (at - ua)) / (ub - ua));
  }
  return top;
}

// Height of the bottom of a wheel (radius r) resting at a point. A round wheel touches a step or a
// slope with its side first, so it rolls up onto edges instead of jumping.
const STEPS = [-1, -0.75, -0.5, -0.25, 0, 0.25, 0.5, 0.75, 1];
function wheelHeight(parts, x, y, r) {
  let z = 0;
  for (const k of STEPS) {
    const rim = r * (Math.sqrt(1 - k * k) - 1);
    z = Math.max(z, surfaceHeight(parts, x + k * r, y) + rim, surfaceHeight(parts, x, y + k * r) + rim);
  }
  return z;
}

// How a robot rests on the ground. half: {l, w} from its center to its wheels, heading in radians.
// Returns the height under its center, the slopes toward its front and its left (rise / run), and
// where the wheels are. A rigid robot can't touch with all four wheels on twisted ground (one wheel
// on a BUMP's edge): then two opposite wheels carry it, so no wheel ever sinks in.
export function restPose(parts, { x, y, heading, half, radius }) {
  const [cos, sin] = [Math.cos(heading), Math.sin(heading)];
  const wheels = [[1, 1], [1, -1], [-1, -1], [-1, 1]].map(([f, l]) => ({
    x: x + f * half.l * cos - l * half.w * sin, y: y + f * half.l * sin + l * half.w * cos,
  }));
  const [fl, fr, br, bl] = wheels.map((w) => wheelHeight(parts, w.x, w.y, radius));
  return {
    z: (fl + fr + br + bl) / 4 + Math.abs(fl - fr + br - bl) / 4,
    front: (fl + fr - br - bl) / (4 * half.l),
    left: (fl + bl - fr - br) / (4 * half.w),
    wheels,
  };
}
