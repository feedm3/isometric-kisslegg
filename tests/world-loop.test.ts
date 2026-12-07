import { readFileSync } from "node:fs";
import { expect, test, vi } from "vitest";
import ducks from "../src/data/ducks.json";
import party from "../src/data/party.json";
import errand from "../src/data/resident-drives/einkauf-im-viertel.json";
import schoolyard from "../src/data/schoolyard.json";
import walks from "../src/data/walks.json";
import { loopPosition } from "../src/lib/looping-scene";
import { fitWorldPeriod, mapClock, WORLD_LOOP_SECONDS, worldPhase } from "../src/lib/map-clock";
import { spritePoses } from "../src/lib/sprite-poses";
import { walkerTrack } from "../src/lib/walkers";

const before = WORLD_LOOP_SECONDS - 1 / 240;
const after = 1 / 240;

test("the live phase is independent of page lifetime and local pauses", () => {
  const date = vi.spyOn(Date, "now");
  try {
    date.mockReturnValue(Date.parse("2026-01-01T10:11:59.950Z"));
    const first = mapClock();
    first.play(true);
    expect(first.seconds()).toBe(719.95);
    first.play(false);
    date.mockReturnValue(Date.parse("2026-01-01T10:12:00.050Z"));
    const reopened = mapClock();
    expect(reopened.seconds()).toBe(0.05);
    expect(first.seconds()).toBe(719.95);
    first.play(true);
    expect(first.seconds()).toBe(0.05);
    expect(worldPhase(-50)).toBe(719.95);
  } finally {
    date.mockRestore();
  }
});

async function anchors(name: string, scale: number) {
  const url = new URL(`../public/map/${name}.bin`, import.meta.url);
  const rows = new DataView(await spritePoses(new Response(new Uint8Array(readFileSync(url)))));
  const at = (from: number, to: number, mix: number) => {
    const project = (axis: number) => {
      const start = rows.getInt16(from * 6 + axis, true);
      const end = rows.getInt16(to * 6 + axis, true);
      return (start + (end - start) * mix) / scale;
    };
    return [project(0), project(2)] as const;
  };
  return Object.assign(at, { frame: (pose: number) => rows.getUint16(pose * 6 + 4, true) });
}

for (const [name, manifest, clearance] of [
  ["ducks", ducks, 0.7],
  ["party", party, 0.75],
  ["schoolyard", schoolyard, 0.75],
] as const) {
  test(`${name} actors keep clearance and cross the world seam`, async () => {
    const anchor = await anchors(name, manifest.positionScale);
    const troupe = manifest.routes.map((route) => {
      const fitted = { ...route, period: fitWorldPeriod(route.period) };
      const at = (time: number) => {
        const sample = loopPosition(fitted, time);
        const pose = Math.floor(sample);
        return anchor(
          route.offset + pose,
          route.offset + ((pose + 1) % route.length),
          sample - pose,
        );
      };
      const [x, y] = at(before);
      const [nx, ny] = at(after);
      expect(Math.hypot(nx - x, ny - y), route.id).toBeLessThan(0.4);
      return at;
    });
    expect(closestGroundApproach(troupe)).toBeGreaterThan(clearance);
  });
}

test("the fifteen public walkers keep clearance and cross the seam at walking pace", async () => {
  const anchor = await anchors("walkers", walks.positionScale);
  const people = walks.routes.map((route, index) => {
    const track = walkerTrack(route, index);
    return (time: number) => {
      const { from, to, mix } = track(time);
      return anchor(from, to, mix);
    };
  });
  for (const person of people) {
    const [x, y] = person(before);
    const [nx, ny] = person(after);
    expect(Math.hypot(nx - x, ny - y)).toBeLessThan(0.15);
  }
  expect(closestGroundApproach(people)).toBeGreaterThan(0.7);
});

test("the Kirchplatz visitor and shopper share the footpath at different times", async () => {
  const walking = await anchors("walkers", walks.positionScale);
  const walkerFrames = readFileSync(new URL("../public/map/walker-models.bin", import.meta.url));
  const routeFolder = "resident-drive-einkauf-im-viertel";
  const shopping = await anchors(`${routeFolder}/actors`, errand.positionScale);
  const shoppingFrames = readFileSync(
    new URL(`../public/map/${routeFolder}/models/frames.bin`, import.meta.url),
  );
  const driver = errand.routes.find(({ id }) => id.endsWith("-driver"));
  const walkIndex = walks.routes.findIndex(({ id }) => id === "kirchplatz-path");
  if (!driver || walkIndex < 0) throw new Error("Missing shared footpath schedule");
  const pedestrian = walkerTrack(walks.routes[walkIndex], walkIndex);
  let minimum = Infinity;
  for (let tick = 0; tick < WORLD_LOOP_SECONDS * 48; tick++) {
    const time = tick / 48;
    const { from, to, mix } = pedestrian(time);
    const sample = loopPosition(driver, time);
    const first = Math.floor(sample);
    const next = (first + 1) % driver.length;
    if (!walkerFrames.readInt16LE(walking.frame(mix < 0.5 ? from : to) * 2)) continue;
    if (!shoppingFrames.readInt16LE(shopping.frame(driver.offset + Math.round(sample)) * 2))
      continue;
    const [x, y] = walking(from, to, mix);
    const [nx, ny] = shopping(driver.offset + first, driver.offset + next, sample - first);
    minimum = Math.min(minimum, Math.hypot((nx - x) / 3.8, (ny - y) / 2.34));
  }
  expect(minimum).toBeLessThan(20);
  expect(minimum).toBeGreaterThan(0.7);
});

function closestGroundApproach(tracks: ((time: number) => readonly [number, number])[]) {
  let minimum = Infinity;
  const rate = 12;
  for (let tick = 0; tick < WORLD_LOOP_SECONDS * rate; tick++) {
    const feet = tracks.map((track) => track(tick / rate));
    for (let first = 0; first < feet.length; first++) {
      const [x, y] = feet[first];
      for (let next = first + 1; next < feet.length; next++) {
        const [nx, ny] = feet[next];
        // Invert the horizontal and foreshortened vertical scales on level ground.
        const dx = (nx - x) / 3.8;
        const dy = (ny - y) / 2.34;
        minimum = Math.min(minimum, dx * dx + dy * dy);
      }
    }
  }
  return Math.sqrt(minimum);
}
