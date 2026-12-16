import { expect, test } from "vitest";
import settlements from "../src/data/settlements.json";
import { containsPoint } from "../src/lib/map-footprint";
import { roadBounds } from "../src/lib/road-assets";
import { readRoadAssets } from "./road-assets";

test("the incoming and departing packs encode the same pose across a road seam", () => {
  const { sections } = readRoadAssets();
  const groups = new Map<string, typeof sections>();
  for (const lane of sections) {
    const route = groups.get(lane.course);
    if (route) route.push(lane);
    else groups.set(lane.course, [lane]);
  }
  let seamCount = 0;
  for (const lanes of groups.values()) {
    const ordered = lanes.sort((left, right) => left.first - right.first);
    for (let i = 1; i < ordered.length; i++) {
      const previous = ordered[i - 1];
      const next = ordered[i];
      if (previous.patch === next.patch || previous.first + previous.length - 1 !== next.first)
        continue;
      const a = previous.sample(next.first);
      const b = next.sample(next.first);
      expect([a.x, a.y]).toEqual([b.x, b.y]);
      seamCount++;
    }
  }
  expect(seamCount).toBeGreaterThan(10);
});

test("the preload envelope covers the entire driven route but skips empty meadows", () => {
  const bounds = roadBounds();
  const { sections } = readRoadAssets();
  // A car mostly stays in the box of its previous step. Trying that one first
  // keeps this exhaustive check fast enough for a slow runner.
  let last = bounds[0];
  for (const lane of sections) {
    for (let i = 0; i < lane.length - 1; i++) {
      const a = lane.sample(lane.first + i);
      const b = lane.sample(lane.first + i + 1);
      const covers = ([l, t, r, bottom]: number[]) =>
        l <= Math.min(a.x, b.x) - 19 &&
        t <= Math.min(a.y, b.y) - 19 &&
        r >= Math.max(a.x, b.x) + 19 &&
        bottom >= Math.max(a.y, b.y) + 19;
      if (covers(last)) continue;
      const box = bounds.find(covers);
      if (box) last = box;
      else if (containsPoint(a.x, a.y) || containsPoint(b.x, b.y))
        throw Error(`Exposed lane at ${a.x},${a.y}`);
    }
  }
  // An old road pack covered this area around the Eggen marker.
  const eggen = settlements.find((place) => place.name === "Eggen");
  if (!eggen) throw Error("Missing Eggen");
  const [x, y] = eggen.point;
  expect(
    bounds.some(([l, t, r, b]) => l <= x + 300 && t <= y + 200 && r >= x - 300 && b >= y - 200),
  ).toBe(false);
  // A 1400 × 900 desktop around ?view=3200,2600,4.75 fits in the
  // gap between two patches. A shared box there costs a full cold timetable.
  const scale = 2 ** 1.75;
  const dx = 732 / scale + 16;
  const dy = 482 / scale + 16;
  expect(
    bounds.filter(
      ([l, t, r, b]) => l <= 3200 + dx && t <= 2600 + dy && r >= 3200 - dx && b >= 2600 - dy,
    ),
  ).toEqual([]);
});
