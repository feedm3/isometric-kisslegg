import { readFileSync } from "node:fs";
import { expect, test } from "vitest";
import {
  castShadow,
  coachShadow,
  groundMetres,
  groundPixels,
  shadowReach,
  solids,
  sun,
  vehicleShadow,
} from "../src/lib/cast-shadow";
import { maskOwners } from "../src/lib/shadowed-sprites";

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
  for (const kind of ["car", "wagon", "truck"] as const) {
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
