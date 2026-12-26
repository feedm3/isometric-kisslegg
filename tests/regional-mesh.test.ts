import { readFileSync } from "node:fs";
import { gunzipSync } from "node:zlib";
import { expect, test } from "vitest";
import { decodeSurveyGrid, meshIndex, touchesTile } from "../src/lib/regional-geometry";

test("the published Zaisenhofen grid preserves hills and shadows across row boundaries", () => {
  const file = readFileSync("public/map/regional-geometry/13/6.pack");
  const [, , light, , , [low, extent, raw], units] = JSON.parse(gunzipSync(file).toString());
  const heights = decodeSurveyGrid(raw, units !== undefined);
  const illumination = decodeSurveyGrid(light, units !== undefined);
  // Measured on the earlier absolute grid. The first row ends in a hollow.
  expect(heights.length).toBe(33 * 33);
  expect(low + (extent * heights[32]) / 255).toBeCloseTo(10.749, 3);
  expect(low + (extent * heights[33]) / 255).toBeCloseTo(13.22, 3);
  expect(low + (extent * heights[1088]) / 255).toBeCloseTo(14.678, 3);
  expect([32, 33, 40, 545, 1088].map((i) => illumination[i] - 128)).toEqual([4, 1, -6, -1, -2]);
});

test("ground culling keeps every tile touched by a path at all three zooms", () => {
  // The path crosses from column 3 into 4 and covers rows 6 to 10.
  const crossing = 0xa463;
  expect(touchesTile(crossing, 96, 192, 32)).toBe(true);
  expect(touchesTile(crossing, 128, 320, 32)).toBe(true);
  expect(touchesTile(crossing, 64, 256, 64)).toBe(true);
  expect(touchesTile(crossing, 128, 128, 128)).toBe(true);
  expect(touchesTile(crossing, 0, 0, 128)).toBe(false);
  expect(touchesTile(crossing, 160, 192, 32)).toBe(false);
  expect(touchesTile(crossing, 0, 192, 64)).toBe(false);
  expect(touchesTile(crossing, 96, 352, 32)).toBe(false);
});

function mesh(...points: [number, number][]) {
  // Position.xy followed by elevation, wall and colour attributes.
  const vertices = new Float32Array(points.length * 8);
  for (const [i, point] of points.entries()) vertices.set(point, 8 * i);
  return meshIndex(vertices);
}

test("a tile inside a large face keeps overlapping faces in source order", () => {
  const tile = mesh(
    [350, 16],
    [380, 16],
    [350, 30],
    [-16, 36],
    [180, 36],
    [75, 208],
    [420, 400],
    [423, 405],
    [430, 409],
    [65, 65],
    [70, 65],
    [70, 70],
    [350, 350],
    [355, 355],
    [365, 357],
  );
  // No vertex of the large triangle lies within this 32px tile. Keep the
  // following overlapping triangle in the same contiguous draw.
  expect(tile(64, 64, 32)).toEqual({ first: 3, count: 9 });
  expect(tile(384, 384, 64)).toEqual({ first: 6, count: 3 });
  expect(tile(256, 256, 128)).toEqual({ first: 12, count: 3 });
  expect(tile(0, 384, 128)).toBeUndefined();
});

test("seam clearance includes both sides without wrapping to the next row", () => {
  const tile = mesh([508, 14], [520, 20], [510, 31.75]);
  expect(tile(480, 0, 32)).toEqual({ first: 0, count: 3 });
  expect(tile(480, 32, 32)).toEqual({ first: 0, count: 3 });
  expect(tile(0, 32, 32)).toBeUndefined();
  expect(tile(480, 64, 32)).toBeUndefined();
});

test("tree tiles address the shared buffer beyond the building vertices", () => {
  // Six 32-byte wall vertices occupy the first twelve 16-byte tree slots.
  const crowns = new Float32Array([
    0, 0, 0, 0, 16, 16, 0, 0, 1, 7, 0, 0, 100, 10, 0, 0, 101, 12, 0, 0, 101, 10, 0, 0,
  ]);
  const tile = meshIndex(crowns, 4, 12);
  expect(tile(96, 0, 32)).toEqual({ first: 15, count: 3 });
  expect(tile(32, 0, 32)).toBeUndefined();
  expect(tile(0, 0, 128)).toEqual({ first: 12, count: 6 });
});
