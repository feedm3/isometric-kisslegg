import { readFileSync } from "node:fs";
import { join } from "node:path";
import { gunzipSync } from "node:zlib";
import { WORLD_LOOP_SECONDS } from "./map-clock";
import { tileCoverage } from "./map-footprint";
import { decodeRoadSchedules } from "./road-schedules";
import { roadPosition } from "./traffic";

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

export function readRoadAssets(
  include?: (left: number, top: number, right: number, bottom: number) => boolean,
) {
  const index: {
    cell: number;
    schedule: string;
    positionScale: number;
    patches: [string, number, number, number, number][];
  } = JSON.parse(file("index.json").toString());
  const schedules = decodeRoadSchedules(gunzipSync(file(index.schedule)));
  const sections = index.patches.flatMap(([patch, l, t, r, b]) => {
    if (include && !include(l, t, r, b)) return [];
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
  return { schedules, sections, cell: index.cell };
}

// Streaming patches can span a lake or an entire village even though the road
// only touches a corner. Derive a tighter preload envelope at export time.
// Both endpoints belong to the same box so interpolated poses are also covered.
export function roadBounds() {
  const { sections, cell } = readRoadAssets();
  const pad = Math.ceil(cell / 4) + 1; // half the vehicle sheet cell at 2x density
  const boxes = new Map<string, number[]>();
  for (const lane of sections) {
    let from = lane.sample(lane.first);
    for (let i = 1; i < lane.length; i++) {
      const to = lane.sample(lane.first + i);
      // Do not bridge gaps between independent road patches.
      const key = `${lane.patch}/${Math.floor(from.x / 384)},${Math.floor(from.y / 384)}`;
      const box = boxes.get(key) ?? [Infinity, Infinity, -Infinity, -Infinity];
      box[0] = Math.min(box[0], from.x, to.x);
      box[1] = Math.min(box[1], from.y, to.y);
      box[2] = Math.max(box[2], from.x, to.x);
      box[3] = Math.max(box[3], from.y, to.y);
      boxes.set(key, box);
      from = to;
    }
  }
  return Array.from(boxes.values()).flatMap(([l, t, r, b]) => {
    const rect = [
      Math.floor(l) - pad,
      Math.floor(t) - pad,
      Math.ceil(r) + pad,
      Math.ceil(b) + pad,
    ] as const;
    return tileCoverage(...rect) === "outside" ? [] : [[...rect]];
  });
}

// Bake a small timetable for static street views. Leave at least five seconds
// for a cold road layer to load, even if the tap comes late in the second.
export function trafficMoments([x, y]: number[], radius: number) {
  const { schedules, sections } = readRoadAssets(
    (left, top, right, bottom) =>
      left <= x + radius && top <= y + radius && right >= x - radius && bottom >= y - radius,
  );
  const visible = (time: number) =>
    sections.some((lane) => {
      const schedule = schedules[lane.course];
      return schedule.phases.some(([, phase]) => {
        const pose = roadPosition(schedule, time, phase);
        if (pose < lane.first || pose >= lane.first + lane.length - 1) return false;
        const car = lane.sample(pose);
        return car.frame && Math.hypot(car.x - x, car.y - y) < radius;
      });
    });
  const samples = Array.from({ length: WORLD_LOOP_SECONDS * 2 }, (_, i) => visible(i / 2));
  return Array.from({ length: WORLD_LOOP_SECONDS }, (_, i) => {
    for (let offset = 0; offset <= 12; offset++) {
      if (!samples[(2 * i + offset) % samples.length]) return "0";
    }
    return "1";
  }).join("");
}
