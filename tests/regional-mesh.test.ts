import { expect, test } from "vitest";
import { meshIndex } from "../src/lib/regional-geometry";

function mesh(...points: [number, number][]) {
  // Position.xy followed by elevation, wall and colour attributes.
  const vertices = new Float32Array(points.length * 10);
  for (const [i, point] of points.entries()) vertices.set(point, 10 * i);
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
