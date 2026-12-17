// Robot settings window: builds the rows from the parts library, keeps the settings in the
// browser between visits, and calls onChange(settings) whenever something changes.
// Settings are stored in inches and pounds (what the server takes); the units toggle only
// changes what is shown and typed. Only settings the user changed are saved, so improved
// defaults still reach everyone.

import { onUnitsChange, tidy, units } from './units.js';

const STORAGE_KEY = '5924sim.robot.v2'; // v1 saved every setting, which froze old defaults

export class RobotSettings {
  constructor(container, parts, { onChange }) {
    this.container = container;
    this.parts = parts;
    this.defaults = parts.defaults.robot;
    this.onChange = onChange;
    localStorage.removeItem('5924sim.robot');
    this.changed = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? '{}');
    this.settings = { ...this.defaults, ...this.changed };
    if (!parts.modules[this.settings.module]) this.settings.module = this.defaults.module;
    this.render();
    onUnitsChange(() => this.render());
  }

  get module() {
    return this.parts.modules[this.settings.module];
  }

  update(patch, { rerender = false } = {}) {
    Object.assign(this.settings, patch);
    for (const [key, value] of Object.entries(patch)) {
      if (value === this.defaults[key] || value == null) delete this.changed[key];
      else this.changed[key] = value;
    }
    localStorage.setItem(STORAGE_KEY, JSON.stringify(this.changed));
    if (rerender) this.render();
    else this.updateResetButton();
    this.onChange({ ...this.settings });
  }

  reset() {
    localStorage.removeItem(STORAGE_KEY);
    this.changed = {};
    this.settings = { ...this.defaults };
    this.render();
    this.onChange({ ...this.settings });
  }

  // ---------- Building the rows ----------

  render() {
    const s = this.settings;
    const module = this.module;
    const motors = this.parts.motors;
    const profiles = this.parts.defaults.height_profiles;
    const why = this.parts.defaults.why ?? {};
    const u = units();
    // Inputs for lengths and weights, shown in the chosen units, stored in in / lb.
    const len = (key, fallback) => number(tidy(u.length.fromIn(s[key] ?? fallback)), u.length.step,
      (v) => this.update({ [key]: u.length.toIn(v) }));
    const wt = (key) => number(tidy(u.weight.fromLb(s[key])), u.weight.step,
      (v) => this.update({ [key]: u.weight.toLb(v) }));
    this.container.replaceChildren();

    this.row('Swerve module', select(
      Object.values(this.parts.modules).map((m) => [m.id, m.name]), s.module,
      (v) => this.update({ module: v, drive_ratio: null, steer_motor: null }, { rerender: true }),
    ), unverifiedBadge(module));

    if (module.drive_ratios.length && !module.custom_ratio) {
      const ratio = s.drive_ratio ?? module.default_drive_ratio;
      this.row('Drive ratio', select(
        module.drive_ratios.map((r) => [String(r.ratio), r.name + (r.verified === false ? ' ⚠' : '')]), String(ratio),
        (v) => this.update({ drive_ratio: Number(v) }),
      ));
    } else {
      const hint = (module.drive_ratio_sets ?? [])
        .map((set) => `${set.name}: ${set.free_speed_ft_s[0]}–${set.free_speed_ft_s[1]} ft/s`).join(' · ');
      this.row('Drive ratio (:1)', number(s.drive_ratio ?? module.default_drive_ratio, 0.01,
        (v) => this.update({ drive_ratio: v })), null, hint);
    }

    const steer = module.steer_motors.includes(s.steer_motor) ? s.steer_motor : module.default_steer_motor;
    this.row('Steer motor', select(
      module.steer_motors.map((id) => [id, motors[id].name]), steer, (v) => this.update({ steer_motor: v }),
    ));

    this.row('Motor control', select(
      Object.entries(motors[s.drive_motor ?? 'kraken_x60'].modes).map(([id, m]) => [id, m.label]), s.motor_mode,
      (v) => this.update({ motor_mode: v }),
    ));

    this.row(`Robot weight (${u.weight.unit})`, wt('robot_weight_lb'),
      null, 'Without bumpers and battery (how the rules measure it)');

    const frame = document.createElement('div');
    frame.className = 'pair';
    frame.append(
      len('frame_length_in'),
      Object.assign(document.createElement('span'), { textContent: '×' }),
      len('frame_width_in'),
    );
    this.row(`Frame L × W (${u.length.unit})`, frame);

    this.row('Robot height profile', select(
      Object.entries(profiles).map(([id, p]) => [id, p.label]), s.height_profile,
      (v) => this.update({ height_profile: v, cg_height_in: null }, { rerender: true }),
    ));
    const cg = len('cg_height_in', profiles[s.height_profile].cg_height_in);
    this.row(`Center of gravity height (${u.length.unit})`, cg, null,
      s.cg_height_in == null ? 'Estimate from the profile; type a CAD value to override' : 'Your value');
    this.row(`Robot height (${u.length.unit})`, len('robot_height_in'), null,
      'Decides which overhangs it can drive under (for example the 2026 TRENCH)');

    // Advanced settings, folded away by default.
    const advanced = document.createElement('details');
    advanced.className = 'advanced';
    advanced.open = localStorage.getItem('5924sim.advancedOpen') === '1';
    advanced.addEventListener('toggle', () => localStorage.setItem('5924sim.advancedOpen', advanced.open ? '1' : '0'));
    advanced.append(Object.assign(document.createElement('summary'), { textContent: 'Advanced' }));
    const adv = (label, key, control, extra) => this.row(label, control, null, extra ?? why[key], advanced);
    const plain = (key, step) => number(s[key], step, (v) => this.update({ [key]: v }));
    const L = u.length.unit;
    const W = u.weight.unit;
    if (module.custom_wheel) adv(`Wheel diameter (${L})`, 'wheel_diameter_in', len('wheel_diameter_in', module.wheel_diameter_in), 'Custom module');
    adv(`Bumper thickness (${L})`, 'bumper_thickness_in', len('bumper_thickness_in'));
    adv(`Bumper weight (${W})`, 'bumper_weight_lb', wt('bumper_weight_lb'));
    adv(`Battery weight (${W})`, 'battery_weight_lb', wt('battery_weight_lb'));
    adv('Drive current limit (A)', 'stator_current_limit_a', plain('stator_current_limit_a', 5));
    adv('Wheel grip (μ)', 'wheel_cof', plain('wheel_cof', 0.05));
    adv('Drivetrain efficiency', 'drivetrain_efficiency', plain('drivetrain_efficiency', 0.01));
    adv('Drive friction current (A)', 'drive_drag_current_a', plain('drive_drag_current_a', 1),
      'ESTIMATE. Current each drive motor spends on friction at speed; sets how far below the spec sheet the top speed is. From robot logs.');
    adv('Top speed calibration', 'speed_efficiency', plain('speed_efficiency', 0.01),
      '1.0 = trust the spec sheet (friction and battery sag are already counted). Lower only to match a measured top speed.');
    adv(`Wheel inset from frame (${L})`, 'wheel_inset_in', len('wheel_inset_in'));

    const heading = document.createElement('div');
    heading.dataset.group = 'battery';
    heading.className = 'settings-subhead';
    heading.textContent = 'Battery and current (see Data to collect)';
    advanced.append(heading);
    // Resistances are typed in milliohms, the unit the Battery Beak shows; stored in ohms.
    const milliohm = (key) => number(tidy(s[key] * 1000), 0.5, (v) => this.update({ [key]: v / 1000 }));
    adv('Battery resting voltage (V)', 'battery_voltage_v', plain('battery_voltage_v', 0.1),
      'ESTIMATE. Voltage with nothing running, mid-match.');
    adv('Battery resistance (mΩ)', 'battery_resistance_ohm', milliohm('battery_resistance_ohm'),
      'ESTIMATE. The Battery Beak reading (Rint). Old batteries read higher.');
    adv('Wiring resistance (mΩ)', 'wiring_resistance_ohm', milliohm('wiring_resistance_ohm'),
      'ESTIMATE. Breaker, PDH, main wires and connectors.');
    adv('Supply current limit (A)', 'supply_current_limit_a', plain('supply_current_limit_a', 5),
      'Battery-side limit per drive motor (Phoenix 6). 0 = none. Ask your software lead.');
    adv('Supply lower limit (A)', 'supply_lower_limit_a', plain('supply_lower_limit_a', 5),
      'Phoenix 6 default 40 A: the supply limit drops to this after limiting for the time below.');
    adv('Supply lower limit time (s)', 'supply_lower_time_s', plain('supply_lower_time_s', 0.1),
      'Phoenix 6 default 1.0 s. 0 turns the lower limit off.');
    adv('Other loads (A)', 'other_loads_a', plain('other_loads_a', 1),
      'ESTIMATE. Everything except the drive motors: electronics, steering, a spinning shooter.');
    adv('Brownout voltage (V)', 'brownout_v', plain('brownout_v', 0.05),
      'roboRIO 2 default 6.75 V. Check the 2027 control system at kickoff.');
    this.container.append(advanced);

    // Always visible (not inside Advanced): says how many settings differ from the defaults.
    this.resetButton = Object.assign(document.createElement('button'), { className: 'reset' });
    this.resetButton.addEventListener('click', () => {
      if (window.confirm('Reset every robot setting to the defaults? Values you measured (battery, current limits...) will be lost.')) this.reset();
    });
    this.container.append(this.resetButton);
    this.updateResetButton();
  }

  // Open Advanced, scroll to a group of settings (its data-group) and put the cursor in its first box.
  showGroup(group) {
    const heading = this.container.querySelector(`[data-group="${group}"]`);
    if (!heading) return;
    heading.closest('details').open = true;
    heading.scrollIntoView({ block: 'start' });
    heading.nextElementSibling?.querySelector('input')?.focus({ preventScroll: true });
  }

  updateResetButton() {
    const n = Object.keys(this.changed).length;
    this.resetButton.textContent = n ? `Reset robot settings to defaults (${n} changed)` : 'Robot settings are the defaults';
    this.resetButton.disabled = !n;
    this.resetButton.title = n ? `Changed: ${Object.keys(this.changed).join(', ')}` : '';
  }

  row(label, control, badge = null, hint = null, parent = this.container) {
    const row = document.createElement('div');
    row.className = 'settings-row';
    const text = document.createElement('div');
    text.className = 'settings-label';
    text.textContent = label;
    if (badge) text.append(' ', badge);
    if (hint) {
      const small = document.createElement('small');
      small.textContent = hint;
      text.append(small);
    }
    row.append(text, control);
    parent.append(row);
    return row;
  }
}

function select(options, value, onChange) {
  const el = document.createElement('select');
  for (const [v, label] of options) el.append(new Option(label, v));
  el.value = value;
  el.addEventListener('change', () => onChange(el.value));
  return el;
}

function number(value, step, onChange) {
  const el = document.createElement('input');
  el.type = 'number';
  el.step = String(step);
  el.value = value ?? '';
  el.addEventListener('input', () => {
    const v = el.valueAsNumber;
    el.classList.toggle('invalid', !Number.isFinite(v));
    if (Number.isFinite(v)) onChange(v);
  });
  return el;
}

function unverifiedBadge(module) {
  const unverified = Object.values(module.verified ?? {}).some((ok) => ok === false);
  if (!unverified) return null;
  const badge = document.createElement('span');
  badge.className = 'badge warn';
  badge.textContent = 'unverified';
  badge.title = (module.notes ?? []).join('\n');
  return badge;
}
