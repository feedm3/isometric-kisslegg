import { readRoadAssets } from "../src/lib/road-assets";
import { roadPosition } from "../src/lib/traffic";

export { readRoadAssets };

type RoadSection = ReturnType<typeof readRoadAssets>["sections"][number];

export function witness(
  assets: ReturnType<typeof readRoadAssets>,
  select: (lane: RoadSection) => boolean,
  x: number,
  y: number,
) {
  let nearest:
    | { id: string; phase: number; lapStart: number; x: number; y: number; distance: number }
    | undefined;
  for (const lane of assets.sections.filter(select)) {
    const schedule = assets.schedules[lane.course];
    const lap = schedule.pace.at(-1)?.[0] ?? 0;
    for (let t = 0; t < lap; t += 0.5) {
      const current = roadPosition(schedule, t, 0);
      const future = roadPosition(schedule, t + 0.5, 0);
      if (current < lane.first || future >= lane.first + lane.length - 1 || future <= current)
        continue;
      const start = lane.sample(current);
      const end = lane.sample(future);
      const middle = lane.sample((current + future) / 2);
      if (
        !start.frame ||
        !middle.frame ||
        !end.frame ||
        Math.hypot(end.x - start.x, end.y - start.y) < 6
      )
        continue;
      if (Math.hypot(middle.x - (start.x + end.x) / 2, middle.y - (start.y + end.y) / 2) > 0.15)
        continue;
      const distance = Math.hypot(start.x - x, start.y - y);
      if (distance > 100 || (nearest && distance >= nearest.distance)) continue;
      const [vehicle, offset] = schedule.phases[0];
      nearest = {
        distance,
        phase: (((t - offset) % lap) + lap) % lap,
        lapStart: ((-offset % lap) + lap) % lap,
        id: `road-${lane.course}-${vehicle}`,
        x: start.x,
        y: start.y,
      };
    }
  }
  if (!nearest) throw new Error(`No moving road witness near ${x},${y}`);
  return nearest;
}
