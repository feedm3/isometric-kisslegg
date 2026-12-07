import { expect, test } from "vitest";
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
