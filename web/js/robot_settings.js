// Robot settings window: builds the rows from the parts library, keeps the settings in the
// browser between visits, and calls onChange(settings) whenever something changes.
// Units in this window are inches and pounds, as teams use them; the server converts to SI.

const STORAGE_KEY = '5924sim.robot';

export class RobotSettings {
  constructor(container, parts, { onChange }) {
    this.container = container;
    this.parts = parts;
    this.defaults = parts.defaults.robot;
    this.onChange = onChange;
    this.settings = { ...this.defaults, ...JSON.parse(localStorage.getItem(STORAGE_KEY) ?? '{}') };
    if (!parts.modules[this.settings.module]) this.settings.module = this.defaults.module;
    this.render();
  }

  get module() {
    return this.parts.modules[this.settings.module];
  }

  update(patch, { rerender = false } = {}) {
    Object.assign(this.settings, patch);
    localStorage.setItem(STORAGE_KEY, JSON.stringify(this.settings));
    if (rerender) this.render();
    this.onChange({ ...this.settings });
  }

  reset() {
    localStorage.removeItem(STORAGE_KEY);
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
    this.container.replaceChildren();

    this.row('Swerve module', select(
      Object.values(this.parts.modules).map((m) => [m.id, m.name]), s.module,
      (v) => this.update({ module: v, drive_ratio: null, steer_motor: null }, { rerender: true }),
    ), unverifiedBadge(module));

    if (module.drive_ratios.length && !module.custom_ratio) {
      const ratio = s.drive_ratio ?? module.default_drive_ratio;
      this.row('Drive ratio', select(
        module.drive_ratios.map((r) => [String(r.ratio), r.name + (r.verified ? '' : ' ⚠')]), String(ratio),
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

    this.row('Robot weight (lb)', number(s.robot_weight_lb, 0.5, (v) => this.update({ robot_weight_lb: v })),
      null, 'Without bumpers and battery (how the rules measure it)');

    const frame = document.createElement('div');
    frame.className = 'pair';
    frame.append(
      number(s.frame_length_in, 0.25, (v) => this.update({ frame_length_in: v })),
      Object.assign(document.createElement('span'), { textContent: '×' }),
      number(s.frame_width_in, 0.25, (v) => this.update({ frame_width_in: v })),
    );
    this.row('Frame L × W (in)', frame);

    this.row('Robot height profile', select(
      Object.entries(profiles).map(([id, p]) => [id, p.label]), s.height_profile,
      (v) => this.update({ height_profile: v, cg_height_in: null }, { rerender: true }),
    ));
    const cg = number(s.cg_height_in ?? profiles[s.height_profile].cg_height_in, 0.25,
      (v) => this.update({ cg_height_in: v }));
    this.row('Center of gravity height (in)', cg, null,
      s.cg_height_in == null ? 'Estimate from the profile; type a CAD value to override' : 'Your value');

    // Advanced settings, folded away by default.
    const advanced = document.createElement('details');
    advanced.className = 'advanced';
    advanced.open = localStorage.getItem('5924sim.advancedOpen') === '1';
    advanced.addEventListener('toggle', () => localStorage.setItem('5924sim.advancedOpen', advanced.open ? '1' : '0'));
    advanced.append(Object.assign(document.createElement('summary'), { textContent: 'Advanced' }));
    const adv = (label, key, step, extra) =>
      this.row(label, number(s[key], step, (v) => this.update({ [key]: v })), null, extra ?? why[key], advanced);
    if (module.custom_wheel) adv('Wheel diameter (in)', 'wheel_diameter_in', 0.125, 'Custom module');
    adv('Bumper thickness (in)', 'bumper_thickness_in', 0.125);
    adv('Bumper weight (lb)', 'bumper_weight_lb', 0.5);
    adv('Battery weight (lb)', 'battery_weight_lb', 0.5);
    adv('Drive current limit (A)', 'stator_current_limit_a', 5);
    adv('Wheel grip (μ)', 'wheel_cof', 0.05);
    adv('Drivetrain efficiency', 'drivetrain_efficiency', 0.01);
    adv('Top speed efficiency', 'speed_efficiency', 0.01);
    adv('Wheel inset from frame (in)', 'wheel_inset_in', 0.125);
    const resetButton = Object.assign(document.createElement('button'), { textContent: 'Reset all to defaults' });
    resetButton.className = 'reset';
    resetButton.addEventListener('click', () => this.reset());
    advanced.append(resetButton);
    this.container.append(advanced);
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
  const unverified = Object.values(module.verified ?? {}).some((ok) => !ok);
  if (!unverified) return null;
  const badge = document.createElement('span');
  badge.className = 'badge warn';
  badge.textContent = 'unverified';
  badge.title = (module.notes ?? []).join('\n');
  return badge;
}
