import { expect, test } from "vitest";
import footprint from "../src/data/footprint.json";
import { mapActivities } from "../src/lib/map-activities";
import { containsPoint, limitToLand, tileCoverage } from "../src/lib/map-footprint";
import { sceneBounds } from "../src/lib/scene-bounds";

const { outline } = footprint;

test("the published outline is convex and includes every point on its boundary", () => {
  for (const [x, y] of outline) expect(containsPoint(x, y)).toBe(true);
});

test("the tile queue includes land crossed between four exterior corners", () => {
  // An overview tile spans the entire atlas. A narrower band crosses just its middle.
  expect(tileCoverage(-32768, -32768, 32768, 32768)).toBe("edge");
  expect(tileCoverage(-10000, 0, 15000, 256)).toBe("edge");
  expect(tileCoverage(0, 0, 4096, 3072)).toBe("inside");
  // This signed tile is within the overview rectangle, across the sloping western edge.
  expect(tileCoverage(-7680, -4096, -7424, -3840)).toBe("outside");
});

test("the camera reaches outlying farms but stops short of the empty corners", () => {
  for (const [x, y] of [
    [-3426, 10390],
    [13720, 4910],
    [13549, 4209],
    [-7136, 1938],
  ]) {
    expect(limitToLand(x, y)).toEqual({ x, y });
  }
  for (const [x, y] of [
    [-8000, -4800],
    [13600, -4900],
    [-7800, 12000],
    [13500, 12000],
  ]) {
    const p = limitToLand(x, y);
    expect(Math.hypot(p.x - x, p.y - y)).toBeGreaterThan(1500);
    const again = limitToLand(p.x, p.y);
    expect(again.x).toBeCloseTo(p.x);
    expect(again.y).toBeCloseTo(p.y);
  }
});

test("the mist never displaces a registered scene's opening location", () => {
  for (const { id, view } of mapActivities(sceneBounds)) {
    const [x, y] =
      "point" in view
        ? view.point
        : [(view.bounds[0] + view.bounds[2]) / 2, (view.bounds[1] + view.bounds[3]) / 2];
    expect.soft(limitToLand(x, y), id).toEqual({ x, y });
  }
});
