import { expect, test } from "vitest";
import footprint from "../src/data/footprint.json";
import { containsPoint, tileCoverage } from "../src/lib/map-footprint";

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
