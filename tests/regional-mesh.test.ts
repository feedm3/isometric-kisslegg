import { readFileSync } from "node:fs";
import { gunzipSync } from "node:zlib";
import { expect, test } from "vitest";
import geometry from "../src/data/geometry.json";
import { surveyGutter } from "../src/lib/map-tile-source";
import {
  cellMesh,
  decodeSurveyGrid,
  meshIndex,
  tileLighting,
  touchesTile,
} from "../src/lib/regional-geometry";

test("every published cell that skips the tree download really has no instances", () => {
  for (const cell of geometry.treeless) {
    const bytes = readFileSync(`public/map/regional-geometry/${cell}.pack`);
    const crowns = JSON.parse(gunzipSync(bytes).toString())[4];
    expect(crowns, cell).toHaveLength(0);
  }
});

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

function lightGrid(key: string) {
  const file = readFileSync(`public/map/regional-geometry/${key}.pack`);
  const [, , light, , , , units] = JSON.parse(gunzipSync(file).toString());
  return decodeSurveyGrid(light, units !== undefined);
}

test("the painter can skip one or both black passes on real regional tiles", () => {
  expect(tileLighting(lightGrid("18/9"), 0, 0, 64)).toEqual({ light: true, dark: false });
  expect(tileLighting(lightGrid("-12/12"), 352, 0, 32)).toEqual({ light: false, dark: true });
  expect(tileLighting(lightGrid("9/13"), 320, 0, 32)).toEqual({ light: false, dark: false });
  // Near the roastery a negative sample just outside the tile can still be filtered in.
  expect(tileLighting(lightGrid("16/9"), 128, 256, 128)).toEqual({ light: true, dark: true });
});

test.each([32, 64, 128])("omitted lighting is black across each %ipx tile's filter", (span) => {
  const grid = lightGrid("16/9");
  for (const dpr of [1, 1.33, 2]) {
    const side = Math.ceil(256 * dpr);
    // Map device pixel centres back to the grid. A cubic filter can use
    // four samples on each axis, even at the edge of the two-pixel gutter.
    const windows = Array.from({ length: geometry.span / span }, (_, i) => {
      const start = i * span;
      const sample = (pixel: number) =>
        Math.floor(((start + ((pixel + 0.5) * span) / side) * 33) / geometry.span - 0.5);
      return { start, low: sample(0) - 1, high: sample(side + surveyGutter - 1) + 2 };
    });
    for (const x of windows) {
      for (const y of windows) {
        const { light, dark } = tileLighting(grid, x.start, y.start, span);
        if (light && dark) continue;
        const samples = grid.filter((_, i) => {
          const col = i % 33;
          const row = Math.floor(i / 33);
          return col >= x.low && col <= x.high && row >= y.low && row <= y.high;
        });
        if (!light) expect(Math.max(...samples)).toBeLessThanOrEqual(128);
        if (!dark) expect(Math.min(...samples)).toBeGreaterThanOrEqual(128);
      }
    }
  }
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

test("the measured crowns fit the shared template envelope used at block edges", () => {
  const file = readFileSync("public/map/regional-geometry/trees.pack");
  const models: Parameters<typeof cellMesh>[2] = JSON.parse(gunzipSync(file).toString());
  for (const model of models) {
    let extent = 0;
    for (const [points] of model) {
      for (let i = 0; i < points.length; i += 3) {
        extent = Math.max(
          extent,
          Math.abs(points[i]),
          Math.abs(points[i + 1]),
          points[i + 2],
          1 - points[i + 2],
        );
      }
    }
    expect(extent).toBeLessThanOrEqual(1);
  }
});

test("a straddling roof keeps its decals and a neighbouring crown in all four blocks", () => {
  type Face = Parameters<typeof cellMesh>[0][number];
  const face = (x: number, height: number): Face => [
    [x, 84, height, 0, x + 120, 84, height, 0, x + 60, 184, height, 0],
    [0, 1, 2],
    [185, 140, 120],
    0,
    0,
    0,
  ];
  // The roof spans the four blocks without a single vertex in the four
  // centre tiles. A large but distant settlement should stay off the GPU.
  const town = Array.from({ length: 800 }, (_, i) => face(300, i % 8));
  const lookup = cellMesh(
    [face(68, 7.25), ...town, face(68, 7.26)],
    [[136, 141, 2, 8, 6, 6, 0]],
    [
      [
        [
          [-1, 0, 0, 1, 0, 0, 0, 1, 1],
          [0, 1, 2],
          [34, 128, 62],
        ],
      ],
    ],
  );
  for (const x of [96, 128])
    for (const y of [96, 128]) {
      const tile = lookup(x, y, 32);
      if (!tile?.faces || !tile.trees) throw Error(`Missing roof or tree at ${x},${y}`);
      const { first, count } = tile.faces;
      expect(count).toBe(6);
      expect(tile.vertices[first * 8 + 2]).toBe(7.25);
      expect(tile.vertices[(first + 3) * 8 + 2]).toBeCloseTo(7.26);
      expect(tile.vertices[tile.trees.first * 4 + 2]).toBe(2);
      expect(tile.vertices.byteLength).toBeLessThan(1024);
    }
  const distant = lookup(256, 0, 128);
  expect(distant?.faces?.count).toBeGreaterThan(2000);
  expect(distant?.trees).toBeUndefined();
  expect(lookup(0, 384, 128)).toBeUndefined();
});
