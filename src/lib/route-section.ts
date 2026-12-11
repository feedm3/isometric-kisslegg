import { WORLD_LOOP_SECONDS } from "./map-clock";
import type { FollowPoint } from "./map-follow";
import { containsPoint } from "./map-footprint";

// Trace each direction independently so that a gap behind the clouds or the
// end of a walk never draws a line to the next trip's starting point.
export function routeSection(at: FollowPoint, seconds: number, direction: 1 | -1) {
  const points: number[][] = [];
  for (let i = 0; i <= 120; i++) {
    const time = (seconds + WORLD_LOOP_SECONDS + (direction * i) / 4) % WORLD_LOOP_SECONDS;
    const point = at(time);
    if (!point || !containsPoint(point[0], point[1])) break;
    const last = points.at(-1);
    if (last) {
      const distance = Math.hypot(point[0] - last[0], point[1] - last[1]);
      if (distance > 100) break;
      if (distance < 0.1) continue;
    }
    points.push(point);
  }
  return points;
}
