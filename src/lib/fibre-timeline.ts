import { fitWorldPeriod } from "./map-clock";

const period = fitWorldPeriod(24);

function ramp(t: number, start: number, end: number) {
  const u = Math.min(1, Math.max(0, (t - start) / (end - start)));
  return u * u * (3 - 2 * u);
}

export function worksPose(seconds: number) {
  const t = seconds % period;
  const visit = (a: number, b: number, c: number, d: number) => ramp(t, a, b) - ramp(t, c, d);
  // One last pass, a brief celebration, then back to square one.
  const roller = 25.1 - 2.65 * visit(0, 3, 18.5, 23) - 3.55 * visit(6, 8.5, 17, 19);
  const excavator = 30.2 - 1.65 * visit(8, 11.5, 15, 18);
  const drop = visit(13.45, 14.05, 20.5, 21.5);
  return {
    t,
    roller,
    excavator,
    wipe: visit(3.1, 3.55, 3.95, 4.35),
    clap: visit(4.5, 4.95, 5.25, 5.85),
    turn: visit(2.8, 3.2, 5.85, 6.35) + visit(14.2, 15.7, 23, 24),
    dig: visit(11.9, 13, 13.4, 14.65),
    cut: visit(12.85, 13.65, 23, 24),
    load: visit(13, 13.65, 16.3, 17.2),
    pickup: visit(20, 20.5, 22, 23),
    drop: drop - 0.075 * visit(14.05, 14.18, 14.18, 14.35),
    bend: visit(20, 20.5, 20.6, 21.6),
  };
}
