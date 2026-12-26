// Native map pixels. The camera foreshortens only the north-south water axis.
export const tilt = Math.sin((38 * Math.PI) / 180);
const circle = 2 * Math.PI;

// Each encounter has 48 frames starting at phase zero. The surface contact
// is local to the illustrated scene, not its camera or the airborne figure.
export const shoals = [
  {
    x: 1399,
    y: 2353,
    period: 24,
    start: 0,
    // waterside_scenes.angling: t=20, the free fish lands past the float.
    splash: { x: 1401.725, y: 2337.37, period: 6, frame: 4, reach: 3.2 },
  },
  {
    x: -577,
    y: -655,
    period: 30,
    start: 8,
    // lakeside_scene.draw: t=16, at(-5.5, -0.72) off the diving board.
    splash: { x: -589.82, y: -668.9, period: 10, frame: 1, reach: 4.1 },
  },
  {
    x: 901,
    y: 5825,
    period: 36,
    start: 11,
    // tall_tales.lautersee: the dragon sinks and the paper hull floats again.
    splash: { x: 905.083, y: 5810.333, period: 6, frame: 44, reach: 2.4 },
  },
];

type School = (typeof shoals)[number];

export function swimPhase(school: School, time: number) {
  return ((time + school.start) / school.period) * circle;
}

// Decide at contact. Testing against the moving school would cut a retreat
// short or startle fish that only swam into range after the splash.
export function closeSplash(school: School, time: number, x: number, y: number) {
  const phase = swimPhase(school, time);
  const dx = school.x + 12 * Math.sin(phase) - x;
  const dy = (school.y - y) / tilt + 8 * Math.cos(phase);
  if (dx * dx + dy * dy <= 18 * 18) return { dx, dy };
}

export function wake(school: School, time: number, heading: number) {
  const { x, y, period, frame, reach } = school.splash;
  const age = (time + period - (frame * period) / 48) % period;
  if (age >= 2.12) return;
  const contact = closeSplash(school, time - age, x, y);
  if (!contact) return;
  const away = Math.atan2(contact.dy, contact.dx) - heading;
  const phase = swimPhase(school, time);
  const speed = (circle / school.period) * Math.hypot(12 * Math.cos(phase), 8 * Math.sin(phase));
  return { age, reach, contact, speed, x: Math.cos(away), y: Math.sin(away) };
}

export type Wake = NonNullable<ReturnType<typeof wake>>;

export const crestSeconds = 0.72;
export const wakeSeconds = crestSeconds + 0.18;

// Begin outside the existing splash and fade at the near edge of the
// school. The weaker crest trails the first and runs out sooner.
export function crest(wave: Wake, trailing: boolean) {
  const phase = (wave.age - (trailing ? 0.18 : 0)) / crestSeconds;
  if (phase <= 0 || phase >= 1) return;
  const gap = Math.hypot(wave.contact.dx, wave.contact.dy);
  const travel = gap - (trailing ? 9.5 : 7);
  const radius = 3 + travel * (1 - (1 - phase) ** 3);
  const alpha = Math.min(1, 6 * phase) * (1 - phase ** 3) * (trailing ? 0.45 : 0.75);
  return { radius, alpha };
}

// In the school's rotating frame, the near side turns first. The flanks
// separate on the way out and turn back in on the slower return.
export function dart(wave: Wake, x: number, y: number) {
  const along = x * wave.x + y * wave.y;
  const age = wave.age - (0.24 + 0.016 * along);
  if (age <= 0 || age >= 1.8) return;
  const across = y * wave.x - x * wave.y;
  const fan = 0.11 * across;
  const c = Math.cos(fan),
    s = Math.sin(fan);
  const dx = wave.x * c - wave.y * s;
  const dy = wave.x * s + wave.y * c;
  const progress = age < 0.4 ? age / 0.4 : (1.8 - age) / 1.4;
  const distance = wave.reach * progress ** 2 * (3 - 2 * progress);
  // Carry the turn through the peak, then steer back towards the moving
  // school. Use the return speed along the offset and keep a little headway.
  const recovery = (age - 0.5) / 1.3;
  const speed = (6 * wave.reach * recovery * (1 - recovery)) / 1.3;
  const turn =
    age < 0.5
      ? Math.atan2(dy, dx) * 0.82 * Math.sin((Math.PI * age) / 0.5)
      : Math.atan2(-dy * speed, Math.max(0.5, wave.speed - dx * speed));
  const shine = age < 0.55 ? Math.sin((Math.PI * age) / 0.55) ** 2 : 0;
  return { x: distance * dx, y: distance * dy, turn, shine };
}
