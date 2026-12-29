import { fitWorldPeriod } from "./map-clock";

const period = fitWorldPeriod(90);
export const moveDistance = 3.1;
function ramp(t: number, start: number, end: number) {
  const u = Math.min(1, Math.max(0, (t - start) / (end - start)));
  return u * u * (3 - 2 * u);
}

export function visit(t: number, a: number, b: number, c: number, d: number) {
  return ramp(t, a, b) - ramp(t, c, d);
}

export function worksPose(seconds: number) {
  const t = seconds % period;
  // The audience waits until the tracks start rolling. On the way home
  // everyone takes their own chair, even when the clock jumps.
  const tracks = moveDistance * visit(t, 41, 48, 78, 86);
  const crowd = moveDistance * visit(t, 43, 50, 68, 76);
  const driver = visit(t, 23, 28, 36, 40);
  return {
    t,
    tracks,
    crowd,
    driver,
    dig:
      ((1 - Math.cos((t * Math.PI) / 3)) / 2) *
      (1 - visit(t, 19, 21, 49, 51) - visit(t, 74, 77, 87, 89)),
    spade: visit(t, 14, 18, 59, 64),
    strike: visit(t, 18, 19.5, 20, 22),
    pipe: visit(t, 19.5, 21.5, 61, 65),
    plan: visit(t, 27, 28, 35, 36),
    turn: ramp(t, 30, 32) * Math.PI,
  };
}

// Both driveways open onto the same free lane. Each end of the trip
// starts by backing out, then waiting at the portable signal.
export function trafficPose(t: number) {
  const east = t < 45;
  const s = t % 45;
  const exit = ramp(s, east ? 1 : 3, 7);
  const approach = ramp(s, 7, 11);
  const advance = ramp(s, 14, 23);
  const park = ramp(s, 23, 28);
  const left = -11.0,
    right = 9.55;
  const start = east ? left : right;
  const end = east ? right : left;
  const sign = east ? 1 : -1;
  const radius = 3.2;
  const stop = east ? -13.94 : 11.6;
  const bend = Math.PI / 2;
  const lane = -1.53;
  // Reverse away from the destination before engaging forward gear.
  const x =
    start -
    sign * radius * (1 - Math.cos(exit * bend)) +
    (stop - start + sign * radius) * approach +
    (end - stop - sign * radius) * advance +
    sign * radius * Math.sin(park * bend);
  const y =
    lane +
    sign *
      (radius * (Math.sin(exit * bend) - Math.cos(park * bend)) -
        (east ? 0 : 3.88) * (1 - ramp(s, 1, 3)) +
        (east ? 3.88 : 0) * ramp(s, 28, 31));
  const angle = (east ? 0 : Math.PI) + bend * (exit - 1 + park);
  return { x, y, angle, east, green: s >= 13 && s < 27 };
}
