import { WORLD_LOOP_SECONDS } from "./map-clock";
import type { FollowPoint } from "./map-follow";
import { containsPoint } from "./map-footprint";

export function routeTime(seconds: number) {
  const part = (n: number) => String(Math.floor(n)).padStart(2, "0");
  return `${part(seconds / 60)}:${part(seconds % 60)}`;
}

export function visiblePoint(at: FollowPoint, seconds: number) {
  const point = at(seconds % WORLD_LOOP_SECONDS);
  if (point && containsPoint(point[0], point[1])) return point;
}

type Visit = { point: number[]; start: number; end: number };
export type Interval = { start: number; end: number; kind: "stop" | "away" };

// Sample once per selection. Keep the two ends of the world loop separate
// even when the same vehicle passes through town several times.
export function traceRoute(at: FollowPoint) {
  const paths: Visit[][] = [];
  const intervals: Interval[] = [];
  const stops: Visit[] = [];
  let previous: Visit | undefined;
  let away: number | undefined;
  function finishStop() {
    if (previous && previous.end - previous.start >= 2) {
      stops.push(previous);
      intervals.push({ kind: "stop", start: previous.start, end: previous.end });
    }
  }
  for (let time = 0; time <= WORLD_LOOP_SECONDS; time += 0.25) {
    const point = visiblePoint(at, time);
    if (!point) {
      finishStop();
      previous = undefined;
      away ??= time;
      continue;
    }
    if (away !== undefined) {
      intervals.push({ kind: "away", start: away, end: time });
      away = undefined;
    }
    const distance = previous
      ? Math.hypot(point[0] - previous.point[0], point[1] - previous.point[1])
      : Infinity;
    if (previous && distance < 0.01) {
      previous.end = time;
      continue;
    }
    finishStop();
    if (distance > 100) paths.push([]);
    previous = { point, start: time, end: time };
    paths[paths.length - 1].push(previous);
  }
  finishStop();
  if (away !== undefined && away < WORLD_LOOP_SECONDS)
    intervals.push({ kind: "away", start: away, end: WORLD_LOOP_SECONDS });
  return { paths, intervals, stops };
}
