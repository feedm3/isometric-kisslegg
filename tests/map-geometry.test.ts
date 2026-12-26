import { existsSync } from "node:fs";
import { expect, test } from "vitest";
import footprint from "../src/data/footprint.json";
import geometry from "../src/data/geometry.json";
import { needsClouds, terrainCoverage } from "../src/lib/map-footprint";

test("separate clearings along the southern fringe keep the mist in between", () => {
  expect(needsClouds(-480, 11040, -416, 11072)).toBe(false);
  expect(needsClouds(1900, 11040, 1964, 11072)).toBe(false);
  expect(needsClouds(-480, 11040, 1964, 11072)).toBe(true);
  // Extending south from the same orchard reaches a different bank.
  expect(needsClouds(-480, 11040, -416, 11456)).toBe(true);
});

test("every geometry cell reachable at the illustrated boundary ships with the static map", () => {
  const [west, north, east, south] = footprint.bounds;
  const span = geometry.span;
  const missing: string[] = [];
  for (let x = Math.floor(west / span); x < Math.ceil(east / span); x++) {
    for (let y = Math.floor(north / span); y < Math.ceil(south / span); y++) {
      if (terrainCoverage(x * span, y * span, (x + 1) * span, (y + 1) * span) === "outside")
        continue;
      const path = `public/map/regional-geometry/${x}/${y}.pack`;
      if (!existsSync(path)) missing.push(path);
    }
  }
  expect(missing).toEqual([]);
});
