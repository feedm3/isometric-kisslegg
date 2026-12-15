import { readFileSync } from "node:fs";
import { expect, test } from "vitest";
import works from "../src/data/concrete-works.json";
import drive from "../src/data/resident-drives/grosse-landpartie.json";
import errand from "../src/data/venues/besorgung-aldi.json";
import pizza from "../src/data/venues/pizza-express.json";
import parking from "../src/data/venues/venue-parking.json";
import {
  castShadow,
  clippedShadow,
  coachShadow,
  groundMetres,
  groundPixels,
  type SheetCasts,
  shadowReach,
  sheetCasts,
  solids,
  sun,
  vehicleShadow,
} from "../src/lib/cast-shadow";
import { keptBits, maskOwners } from "../src/lib/shadowed-sprites";
import { frameCodes, loopRoute } from "./loop-poses";

const bounds = (points: number[][]) => ({
  left: Math.min(...points.map(([x]) => x)),
  right: Math.max(...points.map(([x]) => x)),
  top: Math.min(...points.map(([, y]) => y)),
  bottom: Math.max(...points.map(([, y]) => y)),
});

test("vehicles use the sun and the camera of the baked scenery", () => {
  // The bakers share one sun: scripts/map/sun.py feeds the terrain, the painters and the figures.
  const baked = /^EAST, NORTH = ([\d.]+), ([\d.]+)/m.exec(
    readFileSync("scripts/map/sun.py", "utf8"),
  );
  expect(baked?.slice(1).map(Number)).toEqual([sun.east, sun.north]);

  const raster = readFileSync("scripts/map/raster.py", "utf8");
  const scale = Number(/SCALE = \d+, \d+, ([\d.]+)/.exec(raster)?.[1]);
  const [azimuth, elevation] = (/math\.radians, \((\d+), (\d+)\)/.exec(raster)?.slice(1) ?? []).map(
    (degrees) => (Number(degrees) * Math.PI) / 180,
  );
  const [x, y] = groundPixels(3, 2);
  expect(x).toBeCloseTo(scale * (Math.cos(azimuth) * 3 - Math.sin(azimuth) * 2), 9);
  expect(y).toBeCloseTo(
    -scale * Math.sin(elevation) * (Math.sin(azimuth) * 3 + Math.cos(azimuth) * 2),
    9,
  );
  const [east, north] = groundMetres(x, y);
  expect(east).toBeCloseTo(3, 9);
  expect(north).toBeCloseTo(2, 9);
});

test("every heading throws its shadow up and to the right and never towards the sun", () => {
  for (const kind of ["car", "wagon", "punto", "truck"] as const) {
    const height = Math.max(...solids[kind].map(([, , z]) => z));
    const [reachX, reachY] = shadowReach(height);
    expect(reachX).toBeGreaterThan(0);
    expect(reachY).toBeLessThan(0);
    for (let heading = 0; heading < 32; heading++) {
      const angle = (heading * 2 * Math.PI) / 32;
      const ground = bounds(
        castShadow(
          solids[kind].map(([along, side]) => [along, side, 0] as const),
          angle,
        ).outline,
      );
      const cast = bounds(vehicleShadow(kind, heading, 32).outline);
      // The lit sides stay on the wheels.
      expect(cast.left).toBeCloseTo(ground.left, 9);
      expect(cast.bottom).toBeCloseTo(ground.bottom, 9);
      // The far sides grow, but never by more than the tallest point reaches.
      expect(cast.right - ground.right).toBeGreaterThan(0.5);
      expect(cast.right - ground.right).toBeLessThanOrEqual(reachX + 1e-9);
      expect(ground.top - cast.top).toBeGreaterThan(0.5);
      expect(ground.top - cast.top).toBeLessThanOrEqual(-reachY + 1e-9);
    }
  }
});

function contains(outline: number[][], [x, y]: number[]) {
  // The outline is convex, so the point lies on one side of every edge.
  let sign = 0;
  for (let i = 0; i < outline.length; i++) {
    const [ax, ay] = outline[i];
    const [bx, by] = outline[(i + 1) % outline.length];
    const cross = (bx - ax) * (y - ay) - (by - ay) * (x - ax);
    if (Math.abs(cross) < 1e-9) continue;
    if (sign && Math.sign(cross) !== sign) return false;
    sign = Math.sign(cross);
  }
  return true;
}

test("the footprint turns with the heading, counter-clockwise from east", () => {
  const nose = 2.1;
  const east = vehicleShadow("car", 0, 32).outline;
  expect(contains(east, groundPixels(nose, 0))).toBe(true);
  expect(contains(east, groundPixels(-nose, 0))).toBe(true);
  expect(contains(east, groundPixels(0, -nose))).toBe(false);
  const north = vehicleShadow("car", 8, 32).outline;
  expect(contains(north, groundPixels(0, nose))).toBe(true);
  expect(contains(north, groundPixels(0, -nose))).toBe(true);
  expect(contains(north, groundPixels(-nose, 0))).toBe(false);
});

test("the delivery hatchback is shorter than the saloon", () => {
  const saloon = vehicleShadow("car", 0, 32).outline;
  const hatchback = vehicleShadow("punto", 0, 32).outline;
  expect(contains(saloon, groundPixels(-2.1, 0))).toBe(true);
  expect(contains(hatchback, groundPixels(-2.1, 0))).toBe(false);
  expect(contains(hatchback, groundPixels(-1.9, 0))).toBe(true);
});

// Every story vehicle that drives or parks in a looping scene.
const scenes = [
  ["pizza-express", "models", pizza, "punto", "punto"],
  ["besorgung-aldi", "models", errand, "besorgung-aldi-car", "wagon"],
  ["resident-drive-grosse-landpartie", "models", drive, "grosse-landpartie", "car"],
  ["concrete-works", "models", works, "fahrmischer", "truck"],
] as const;

test("the baker lists the whole vehicle first and its clipped frames behind it", () => {
  for (const [folder, models, manifest] of [
    ...scenes,
    ["venue-parking", "models", parking] as const,
  ]) {
    const codes = frameCodes(`${folder}/${models}`);
    const casts: SheetCasts = manifest.casts;
    const { shadow, whole } = sheetCasts(casts);
    const listed = new Set<number>();
    for (const runs of Object.values(casts)) {
      expect(runs.length % 3).toBe(0);
      for (let i = 0; i < runs.length; i += 3) {
        const [first, count] = runs.slice(i, i + 2);
        // A positive code is a model that no roof or crown hides.
        expect(codes[first]).toBeGreaterThan(0);
        expect(shadow(first)?.clipped).toBeUndefined();
        for (let frame = first + 1; frame < first + count; frame++) {
          expect(codes[frame]).toBe(-codes[first]);
          expect(shadow(frame)).toBe(clippedShadow(shadow(first) as never));
        }
        for (let frame = first; frame < first + count; frame++) {
          expect(whole(frame)).toBe(first);
          listed.add(frame);
        }
        // No frame of this vehicle lies outside its run.
        expect(codes.filter((code) => Math.abs(code) === codes[first])).toHaveLength(count);
      }
    }
    expect(listed.size).toBeGreaterThan(0);
    for (let frame = 0; frame < codes.length; frame++)
      if (!listed.has(frame)) expect(shadow(frame)).toBeUndefined();
  }
});

test("the shadow of a story vehicle turns with the way it drives", () => {
  for (const [folder, , manifest, id, kind] of scenes) {
    const route = loopRoute(manifest, `${folder}/actors`, id);
    const { shadow } = sheetCasts(manifest.casts as SheetCasts);
    let driving = 0;
    let exact = 0;
    for (let i = 0; i + 4 < route.length; i++) {
      const from = route.pose(i);
      const to = route.pose(i + 4);
      const [east, north] = groundMetres(to.x - from.x, to.y - from.y);
      // Half a second at more than 10 km/h.
      if (Math.hypot(east, north) < 1.5) continue;
      driving++;
      const cast = shadow(route.pose(i + 2).frame);
      // A frame without any visible sample is shared by all hidden actors.
      if (!cast) continue;
      const course = Math.round((Math.atan2(north, east) * 32) / (2 * Math.PI));
      // Within two headings where the road bends inside that half second.
      const fits = [0, -1, 1, -2, 2].map(
        (step) => vehicleShadow(kind, (course + step + 32) % 32, 32).outline,
      );
      expect(fits).toContain(cast.outline);
      if (cast.outline === fits[0]) exact++;
    }
    expect(driving).toBeGreaterThan(100);
    expect(exact / driving).toBeGreaterThan(0.8);
  }
});

test("a coupled carriage end casts no shadow along the train", () => {
  const length = 26.4;
  const half = (length - 0.3) / 2;
  for (const heading of [0, 20, 64, 150, 201]) {
    const angle = (heading * 2 * Math.PI) / 256;
    const along = (shadow: { outline: number[][] }) =>
      shadow.outline.map(([x, y]) => {
        const [east, north] = groundMetres(x, y);
        return east * Math.cos(angle) + north * Math.sin(angle);
      });
    const coupled = along(coachShadow(length, heading, true, true));
    expect(Math.max(...coupled)).toBeCloseTo(half, 6);
    expect(Math.min(...coupled)).toBeCloseTo(-half, 6);
    // A free end throws the roof's shadow past the body wherever the sun points along it.
    const sunAlong = 3.9 * (sun.east * Math.cos(angle) + sun.north * Math.sin(angle));
    const free = along(coachShadow(length, heading, false, false));
    expect(Math.max(...free)).toBeCloseTo(half + Math.max(0, sunAlong), 6);
    expect(Math.min(...free)).toBeCloseTo(-half + Math.min(0, sunAlong), 6);
  }
});

test("a shadow sample follows the clipping bit of the nearest body sample", () => {
  const size = 12;
  const alpha = new Uint8ClampedArray(size * size * 4);
  // A body two rows high. A clipping mask numbers its samples in reading order.
  for (let y = 5; y <= 6; y++) for (let x = 2; x <= 9; x++) alpha[(y * size + x) * 4 + 3] = 255;
  const owners = maskOwners(alpha, size);
  const owner = (x: number, y: number) => owners[y * size + x] - 1;
  expect(owner(2, 5)).toBe(0);
  expect(owner(9, 5)).toBe(7);
  expect(owner(2, 6)).toBe(8);
  // Ground above, below and beside the body belongs to the body next to it.
  expect(owner(3, 1)).toBe(1);
  expect(owner(3, 10)).toBe(9);
  expect(owner(0, 5)).toBe(0);
  expect(owner(11, 6)).toBe(15);
  // So a roof over the western half hides the ground there and nowhere else.
  const hidden = (x: number, y: number) => owner(x, y) % 8 < 4;
  expect(hidden(3, 9)).toBe(true);
  expect(hidden(0, 2)).toBe(true);
  expect(hidden(8, 9)).toBe(false);
  expect(hidden(11, 2)).toBe(false);
});

test("a frame clipped in the sheet hides the shadow beside its missing half", () => {
  const size = 12;
  const whole = new Uint8ClampedArray(size * size * 4);
  for (let y = 5; y <= 6; y++) for (let x = 2; x <= 9; x++) whole[(y * size + x) * 4 + 3] = 255;
  // The baker removed the samples under a roof over the western half.
  const kept = whole.slice();
  for (let y = 5; y <= 6; y++) for (let x = 2; x <= 5; x++) kept[(y * size + x) * 4 + 3] = 0;
  const bits = keptBits(whole, kept);
  expect([...bits]).toEqual([0b11110000, 0b11110000]);
  const owners = maskOwners(whole, size);
  const shown = (x: number, y: number) => {
    const owner = owners[y * size + x] - 1;
    return !!(bits[owner >> 3] & (1 << (owner & 7)));
  };
  expect(shown(3, 9)).toBe(false);
  expect(shown(0, 2)).toBe(false);
  expect(shown(8, 9)).toBe(true);
  expect(shown(11, 2)).toBe(true);
  // A frame that lost nothing keeps every sample of its shadow.
  expect([...keptBits(whole, whole)]).toEqual([255, 255]);
});
