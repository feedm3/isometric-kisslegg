import { readFileSync } from "node:fs";
import { expect, test, vi } from "vitest";
import { occupancy } from "../src/data/atlas-residents.json";
import ducks from "../src/data/ducks.json";
import encounters from "../src/data/encounter-loops.json";
import gardens from "../src/data/neighbourhood-loops.json";
import party from "../src/data/party.json";
import residentArt from "../src/data/resident-art.json";
import gardenVisit from "../src/data/resident-drives/besuch-beim-gartenfest.json";
import errand from "../src/data/resident-drives/einkauf-im-viertel.json";
import schoolyard from "../src/data/schoolyard.json";
import shoppingTrip from "../src/data/venues/einkaufsfahrt.json";
import walks from "../src/data/walks.json";
import {
  altitude,
  beatSeconds,
  flightHeading,
  flightPoint,
  flights,
  flockView,
  lift,
  skeinFrame,
} from "../src/lib/bird-flight";
import { groundMetres, shadowReach } from "../src/lib/cast-shadow";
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
import { containsPoint, terrainCoverage } from "../src/lib/map-footprint";
import { cueAt, nextCue, parseCues } from "../src/lib/resident-cues";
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
  expect(car.pointAt(25)).toEqual([2189.75, 2458]);
  // The driver is hidden at the hotel until the destination walk starts at
  // pose 623. Interpolating the two disjoint anchors would move hundreds of pixels.
  expect(shopper.pointAt(622.25 / 8)).toBeNull();
  expect(shopper.pointAt(622.75 / 8)).toEqual([2555.75, 2224.5]);
  expect(car.pointAt(82)).toEqual([2553, 2221.75]);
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
    const frame = walking.frame(mix < 0.5 ? from : to);
    const stride = frame < walks.firstCut ? frame : walks.cuts[frame - walks.firstCut];
    if (!walkerFrames.readInt16LE(stride * 2)) continue;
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

test("geese enter and leave beyond the terrain and hold a goose's pace across the seam", () => {
  expect(Number.isInteger(WORLD_LOOP_SECONDS / beatSeconds)).toBe(true);
  let overSeam = 0;
  for (const flight of flights) {
    const frame = skeinFrame(flightHeading(flight));
    // Neither the geese nor their shadow may pop up over painted land.
    for (const seconds of [flight.phase, flight.phase + flight.duration - 1e-6]) {
      const point = flightPoint(flight, seconds);
      if (!point) throw Error("The skein is missing at the end of its flight");
      const left = point[0] - frame.left;
      const top = point[1] - frame.top;
      expect(terrainCoverage(left, top, left + frame.width, top + frame.height)).toBe("outside");
    }
    expect(flightPoint(flight, flight.phase + flight.duration + 1)).toBeUndefined();
    expect(flight.duration).toBeLessThan(WORLD_LOOP_SECONDS);
    // Greylag geese commute at 13 to 17 m/s.
    const pace = (from: number, to: number) => {
      const a = flightPoint(flight, from);
      const b = flightPoint(flight, to);
      if (!a || !b) return;
      const [east, north] = groundMetres(b[0] - a[0], b[1] - a[1]);
      return Math.hypot(east, north) / ((to - from + WORLD_LOOP_SECONDS) % WORLD_LOOP_SECONDS);
    };
    const cruising = pace(flight.phase + 1, flight.phase + 2);
    expect(cruising).toBeGreaterThan(13);
    expect(cruising).toBeLessThan(17);
    const seam = pace(before, after);
    if (seam === undefined) continue;
    overSeam++;
    expect(seam).toBeCloseTo(cruising ?? 0, 6);
  }
  // One skein is always in the air when the loop restarts.
  expect(overSeam).toBeGreaterThan(0);
});

test("the camera stays with one skein until it has left the map", () => {
  const step = 0.25;
  let followed = 0;
  let changes = 0;
  for (let seconds = 0; seconds < WORLD_LOOP_SECONDS; seconds += step) {
    const from = flockView(seconds);
    const to = flockView(seconds + step);
    if (!from || !to) continue;
    followed += step;
    // 15 m/s is about 11 native pixels in a quarter second.
    if (Math.hypot(to[0] - from[0], to[1] - from[1]) < 20) continue;
    changes++;
    // Had the camera kept its course, the leader would now be beyond the map edge.
    const earlier = flockView(seconds - step) ?? [0, 0];
    const [dx, dy] = shadowReach(altitude);
    const x = 2 * from[0] - earlier[0] - dx / 2;
    const y = 2 * from[1] - earlier[1] - (dy - lift * altitude) / 2;
    expect(containsPoint(x, y), `at ${seconds} s`).toBe(false);
  }
  expect(changes).toBe(flights.length);
  // A link to the geese almost never opens on an empty sky.
  expect(followed).toBeGreaterThan(WORLD_LOOP_SECONDS * 0.95);
});

test("a reaction window is found on both sides of the world seam", () => {
  // Opens 2.5 s before the seam, lasts 6 s, code 5 (startle from the right).
  const windows = [717.5, 6, 5, 100, 4, 0];
  const before = cueAt(windows, 719.99);
  const after = cueAt(windows, 0.01);
  expect(Math.floor(before)).toBe(5);
  expect(Math.floor(after)).toBe(5);
  expect(before - 5).toBeCloseTo(2.49 / 6, 9);
  expect(after - before).toBeCloseTo(0.02 / 6, 9);
  expect(cueAt(windows, 3.49)).toBeGreaterThan(5.99);
  expect(cueAt(windows, 3.51)).toBe(-1);
  expect(cueAt(windows, 717.49)).toBe(-1);
  expect(cueAt(windows, 100)).toBe(0);
  expect(cueAt(windows, 103.999)).toBeLessThan(1);
  expect(cueAt(windows, 104)).toBe(-1);
  expect(nextCue(windows, 719.99)).toEqual({ wait: expect.closeTo(100.01, 9), code: 0 });
  expect(nextCue(windows, 104)).toEqual({ wait: 613.5, code: 5 });
});

test("malformed cue windows are rejected before they reach the renderer", () => {
  expect(parseCues({ actors: { "1,2": [10, 5, 1] } }, 3).get("1,2")).toEqual([10, 5, 1]);
  for (const windows of [
    [10, 5],
    [720, 5, 1],
    [10, 0, 1],
    [10, 5, 6],
    [10, 5, 0.5],
    [-1, 5, 0],
  ])
    expect(() => parseCues({ actors: { "1,2": windows } }, 3)).toThrow();
  expect(() => parseCues({}, 3)).toThrow();
});

test("no resident is left outside the pre-load map of inhabited ground", () => {
  const data = readFileSync(
    new URL("../public/map/atlas-residents/cells.json", import.meta.url),
    "utf8",
  );
  const households: Record<string, number[][]> = JSON.parse(data);
  const rows: Record<number, number[]> = occupancy.rows;
  for (const [x, y] of Object.values(households).flat()) {
    expect(rows[Math.floor(y / occupancy.span)], `resident at ${x},${y}`).toContain(
      Math.floor(x / occupancy.span),
    );
  }
});

test("every published reaction opens and closes on the first pose of its resident's gesture", () => {
  const folder = new URL("../public/map/atlas-residents/", import.meta.url);
  const cues = parseCues(JSON.parse(readFileSync(new URL("cues.json", folder), "utf8")), 3);
  const rows = new Map<string, number[]>();
  const cells: Record<string, number[][]> = JSON.parse(
    readFileSync(new URL("cells.json", folder), "utf8"),
  );
  for (const row of Object.values(cells).flat()) rows.set(`${row[0]},${row[1]}`, row);
  const frames = residentArt.detailFrames;
  const sheets: Record<string, { codes: number[] } | undefined> = residentArt.reactions;
  let windows = 0;
  for (const [key, flat] of cues) {
    const row = rows.get(key);
    if (!row) throw Error(`A cue names no resident: ${key}`);
    const [, , style, phase] = row;
    const period = fitWorldPeriod(residentArt.periods[style] * (1 + phase / 2048));
    // The renderer's own pose index, a moment either side of an instant.
    const pose = (time: number) =>
      Math.floor((worldPhase(time * 1000) / period + phase / 256) * frames) % frames;
    for (let i = 0; i < flat.length; i += 3) {
      windows++;
      const [start, duration, code] = flat.slice(i, i + 3);
      expect(sheets[style]?.codes, key).toContain(code);
      for (const edge of [start, start + duration]) {
        expect(pose(edge - 0.02), key).toBe(frames - 1);
        expect(pose(edge + 0.02), key).toBe(0);
      }
      // Inside, the lookup agrees with the published window, also past the seam.
      expect(Math.floor(cueAt(flat, (start + 0.01) % WORLD_LOOP_SECONDS)), key).toBe(code);
      expect(Math.floor(cueAt(flat, (start + duration - 0.01) % WORLD_LOOP_SECONDS)), key).toBe(
        code,
      );
      expect(cueAt(flat, (start + duration + 0.01) % WORLD_LOOP_SECONDS), key).toBe(-1);
      expect(cueAt(flat, (start - 0.01 + WORLD_LOOP_SECONDS) % WORLD_LOOP_SECONDS), key).toBe(-1);
    }
  }
  expect(windows).toBeGreaterThan(100);
});
