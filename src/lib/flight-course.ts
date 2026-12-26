import { groundMetres } from "./cast-shadow";
import { WORLD_LOOP_SECONDS } from "./map-clock";

function cubic(a: number, b: number, c: number, d: number, leg: number) {
  const x = (a + 4 * b + c) / 6;
  const v = (c - a) / 2;
  const q = (a - 2 * b + c) / 2;
  const r = (d - 3 * c + 3 * b - a) / 6;
  return {
    at: (t: number) => x + t * (v + t * (q + t * r)),
    speed: (t: number) => (v + t * (2 * q + 3 * t * r)) / leg,
    acceleration: (t: number) => (2 * q + 6 * t * r) / (leg * leg),
  };
}

// Both flights close position, velocity and acceleration at the UTC seam.
export function flightAxis(values: number[]) {
  const leg = WORLD_LOOP_SECONDS / values.length;
  const at = (i: number) => values[(i + values.length) % values.length];
  return values.map((value, i) => cubic(at(i - 1), value, at(i + 1), at(i + 2), leg));
}

// Unlike the drifting balloon, the biplane maintains a steady speed through
// the bends. Sixteen ground-plane chords per span approximate its distance.
export function flightCourse(
  course: readonly (readonly [number, number, string])[],
  offsetSeconds: number,
) {
  const steps = 16;
  const horizontal = flightAxis(course.map(([x]) => x));
  const vertical = flightAxis(course.map(([, y]) => y));
  const distance = [0];
  for (const [index, x] of horizontal.entries()) {
    const y = vertical[index];
    for (let i = 1; i <= steps; i++) {
      const from = (i - 1) / steps,
        to = i / steps;
      const [east, north] = groundMetres(x.at(to) - x.at(from), y.at(to) - y.at(from));
      distance.push(distance[distance.length - 1] + Math.hypot(east, north));
    }
  }
  const cruise = distance[distance.length - 1] / WORLD_LOOP_SECONDS;

  function segment(seconds: number) {
    const phase =
      (((seconds + offsetSeconds) % WORLD_LOOP_SECONDS) + WORLD_LOOP_SECONDS) % WORLD_LOOP_SECONDS;
    const target = phase * cruise;
    let low = 0,
      high = distance.length - 1;
    while (low + 1 < high) {
      const mid = (low + high) >>> 1;
      if (distance[mid] <= target) low = mid;
      else high = mid;
    }
    const i = Math.floor(low / steps);
    const t = ((low % steps) + (target - distance[low]) / (distance[high] - distance[low])) / steps;
    return { x: horizontal[i], y: vertical[i], t, i };
  }
  return { segment, cruise };
}
