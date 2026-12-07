import { readFileSync } from "node:fs";
import { join } from "node:path";
import { gunzipSync } from "node:zlib";
import { type RoadSchedules, roadPosition } from "../src/lib/traffic";

type Lane = {
  course: string;
  name: string;
  ref: string;
  kind: string;
  town: boolean;
  offset: number;
  first: number;
  length: number;
};
type Header = { origin: [number, number]; poses: number; routes: Lane[] };

const file = (name: string) => readFileSync(join("public/map/road-life", name));

export function readRoadAssets() {
  const index: { schedule: string; positionScale: number; patches: [string, ...number[]][] } =
    JSON.parse(file("index.json").toString());
  const schedules: RoadSchedules = JSON.parse(gunzipSync(file(index.schedule)).toString());
  const sections = index.patches.flatMap(([patch]) => {
    const body = gunzipSync(file(`${patch}.pack`));
    const headerSize = body.readUInt32LE(0);
    const header: Header = JSON.parse(body.toString("utf8", 4, 4 + headerSize));
    return header.routes.map((lane) => ({
      ...lane,
      patch,
      sample(indexInCourse: number) {
        const local = indexInCourse - lane.first;
        const whole = Math.floor(local);
        const first = 4 + headerSize + (lane.offset + whole) * 6;
        const mix = local - whole;
        const fromX = body.readInt16LE(first);
        const fromY = body.readInt16LE(first + 2);
        return {
          x:
            header.origin[0] +
            (fromX + (mix ? mix * (body.readInt16LE(first + 6) - fromX) : 0)) / index.positionScale,
          y:
            header.origin[1] +
            (fromY + (mix ? mix * (body.readInt16LE(first + 8) - fromY) : 0)) / index.positionScale,
          frame: body.readUInt16LE(first + (mix >= 0.5 ? 10 : 4)),
        };
      },
    }));
  });
  return { schedules, sections };
}

type RoadSection = ReturnType<typeof readRoadAssets>["sections"][number];

export function witness(
  assets: ReturnType<typeof readRoadAssets>,
  select: (lane: RoadSection) => boolean,
  x: number,
  y: number,
) {
  let nearest: { id: string; phase: number; x: number; y: number; distance: number } | undefined;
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
        id: `road-${lane.course}-${vehicle}`,
        x: start.x,
        y: start.y,
      };
    }
  }
  if (!nearest) throw new Error(`No moving road witness near ${x},${y}`);
  return nearest;
}
