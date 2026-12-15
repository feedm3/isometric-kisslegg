import { readFileSync } from "node:fs";
import { expect, test, vi } from "vitest";
import ducks from "../src/data/ducks.json";
import encounters from "../src/data/encounter-loops.json";
import gardens from "../src/data/neighbourhood-loops.json";
import party from "../src/data/party.json";
import gardenVisit from "../src/data/resident-drives/besuch-beim-gartenfest.json";
import errand from "../src/data/resident-drives/einkauf-im-viertel.json";
import schoolyard from "../src/data/schoolyard.json";
import shoppingTrip from "../src/data/venues/einkaufsfahrt.json";
import walks from "../src/data/walks.json";
import {
  cloudDrift,
  cloudLapSeconds,
  cloudPeriod,
  cloudRaster,
  cloudTexturePoint,
  cloudTile,
} from "../src/lib/cloud-field";
import { loopPosition, loopTrack } from "../src/lib/looping-scene";
import { fitWorldPeriod, mapClock, WORLD_LOOP_SECONDS, worldPhase } from "../src/lib/map-clock";
import { spritePoses } from "../src/lib/sprite-poses";
import { walkerTrack } from "../src/lib/walkers";

const before = WORLD_LOOP_SECONDS - 1 / 240;
const after = 1 / 240;

test("encounters and gardens advance at their normal rate across midnight UTC", () => {
  const midnight = Date.parse("2026-01-02T00:00:00Z");
  for (const scene of [...Object.values(encounters), ...Object.values(gardens)]) {
    for (const route of scene.routes) {
      // Fixed artwork uses the route's own anchor and needs no pose stream.
      const track = loopTrack(new DataView(new ArrayBuffer(0)), scene.positionScale, route);
      function frameAt(ms: number) {
        const { from, mix } = track.at(worldPhase(midnight + ms));
        return from + mix;
      }
      const step = (ms: number) => (frameAt(ms + 20) - frameAt(ms) + route.length) % route.length;
      const normal = step(1000);
      expect(normal, route.id).toBeGreaterThan(0);
      expect(step(-10), route.id).toBeCloseTo(normal, 7);
    }
  }
});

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

test("the shopper leaves the car at Feneberg without a camera sweep from the hotel", async () => {
  const url = new URL("../public/map/einkaufsfahrt/actors.bin", import.meta.url);
  const poses = new DataView(await spritePoses(new Response(new Uint8Array(readFileSync(url)))));
  const [car, shopper] = shoppingTrip.routes.map((route) =>
    loopTrack(poses, shoppingTrip.positionScale, route),
  );
  expect(shopper.pointAt(0)).toEqual([2251, 2650]);
  expect(shopper.pointAt(25)).toBeNull();
  expect(car.pointAt(25)).toEqual([2199.5, 2368.5]);
  // The driver is hidden at the hotel until the destination walk starts at
  // pose 460. Interpolating the two disjoint anchors would move hundreds of pixels.
  expect(shopper.pointAt(459.25 / 8)).toBeNull();
  expect(shopper.pointAt(459.75 / 8)).toEqual([2555.5, 2224.75]);
  expect(car.pointAt(62)).toEqual([2553, 2221.75]);
  expect(car.pointAt(719.99)).toEqual([2237, 2644]);
});

test("the walk to the garden party stays continuous through a foreground tree", async () => {
  const url = new URL(
    "../public/map/resident-drive-besuch-beim-gartenfest/actors.bin",
    import.meta.url,
  );
  const poses = new DataView(await spritePoses(new Response(new Uint8Array(readFileSync(url)))));
  const visitor = loopTrack(poses, gardenVisit.positionScale, gardenVisit.routes[1]);
  expect(visitor.at(9).hidden).toBe(true);
  expect(visitor.pointAt(9)).toEqual([722, 943.25]);
  expect(visitor.pointAt(9.5)).toEqual([723.25, 944.5]);
  expect(visitor.pointAt(68)).toBeNull();
});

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

test("the editor can cross the seam at speed and return to the original paused or live clock", () => {
  const date = vi.spyOn(Date, "now").mockReturnValue(24000);
  const timer = vi.spyOn(performance, "now").mockReturnValue(0);
  try {
    const clock = mapClock();
    clock.inspect(718, 4);
    timer.mockReturnValue(1500);
    expect(clock.seconds()).toBe(4);
    clock.inspect(720, 0);
    timer.mockReturnValue(2500);
    date.mockReturnValue(35000);
    expect(clock.seconds()).toBe(0);
    clock.release();
    expect(clock.seconds()).toBe(24);
    clock.play(true);
    clock.inspect(60, 0);
    date.mockReturnValue(40000);
    clock.release();
    expect(clock.seconds()).toBe(40);
  } finally {
    date.mockRestore();
    timer.mockRestore();
  }
});

test("cloud shadows drift east at one pace, also across the seam", () => {
  expect(Number.isInteger(WORLD_LOOP_SECONDS / cloudLapSeconds)).toBe(true);
  const pace = (cloudDrift(100.5) - cloudDrift(100)) / 0.5;
  // About 3 m/s at 3.8 native pixels per metre along the screen's x axis.
  expect(pace / 3.8).toBeGreaterThan(2);
  expect(pace / 3.8).toBeLessThan(4);
  const seam = (cloudDrift(after) - cloudDrift(before) + cloudPeriod) % cloudPeriod;
  expect(seam).toBeCloseTo(pace * (after + WORLD_LOOP_SECONDS - before), 6);
  expect(cloudDrift(-1)).toBeCloseTo(cloudDrift(WORLD_LOOP_SECONDS - 1), 9);
});

test("every cloud raster covers its view for a whole lap and shades a field from the same texture point", () => {
  const lawn = [1800, 900];
  const screens = [
    { width: 390, height: 780, x: 1838, y: 1016, zoom: 3.75 },
    { width: 1440, height: 900, x: 1790, y: 905, zoom: 6 },
    { width: 1920, height: 1080, x: 1700, y: 1000, zoom: 8 },
    { width: 1440, height: 900, x: 2900, y: 3700, zoom: -1 },
    { width: 390, height: 780, x: 2900, y: 3700, zoom: -2.25 },
  ];
  for (const { width, height, x, y, zoom } of screens) {
    const scale = 2 ** (zoom - 3);
    const view = {
      left: x - width / 2 / scale,
      top: y - height / 2 / scale,
      right: x + width / 2 / scale,
      bottom: y + height / 2 / scale,
    };
    const raster = cloudRaster(view, cloudTile(scale));
    // Small enough for an old phone, large enough for a GPU texture in Chromium.
    expect(raster.width * raster.height, String(zoom)).toBeLessThanOrEqual(400_000);
    expect(raster.width * raster.height, String(zoom)).toBeGreaterThanOrEqual(257 * 256);
    expect(Number.isInteger(raster.tile)).toBe(true);
    expect(raster.top).toBeLessThanOrEqual(view.top);
    expect(raster.top + raster.height * raster.step).toBeGreaterThanOrEqual(view.bottom);
    for (const seconds of [0, 100, 360, before]) {
      const shown = raster.left + cloudDrift(seconds);
      expect(shown).toBeLessThanOrEqual(view.left);
      expect(shown + raster.width * raster.step).toBeGreaterThanOrEqual(view.right);
      // The texture is anchored to the atlas origin and moves east with the drift.
      const wrap = (value: number) => ((value % 1) + 1) % 1;
      const [u, v] = cloudTexturePoint(raster, lawn[0], lawn[1], seconds);
      expect(u).toBeCloseTo(wrap((lawn[0] - cloudDrift(seconds)) / cloudPeriod), 9);
      expect(v).toBeCloseTo(wrap(lawn[1] / cloudPeriod), 9);
    }
  }
});
