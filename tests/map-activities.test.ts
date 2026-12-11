import { statSync } from "node:fs";
import { expect, test } from "vitest";
import { sceneShots } from "../scripts/scene-shots.mjs";
import venues from "../src/data/venues/venue-views.json";
import { mapActivities } from "../src/lib/map-activities";
import { readMapLink } from "../src/lib/map-url";
import { places } from "../src/lib/places";
import { sceneBounds } from "../src/lib/scene-bounds";
import { hiddenChapters } from "../src/lib/scene-guide";

const activities = mapActivities(sceneBounds);

test("activity links resolve uniquely alongside places and legacy links", () => {
  const taken = new Set<string>(["region", ...places.map(({ id }) => id)]);
  for (const { id } of activities) {
    expect(taken.has(id), `Duplicate map target #${id}`).toBe(false);
    taken.add(id);
    expect(readMapLink(new URL(`https://atlas.test/#${id}`)).target).toBe(id);
  }
});

test("every baked venue has a registered activity", () => {
  const ids = activities.map(({ id }) => id);
  expect(ids).toEqual(expect.arrayContaining(Object.keys(venues)));
});

test("all scenes in the complete guide have a capture and three published thumbnail sizes", () => {
  const listed = [...new Set(activities.map(({ id, thumbnail }) => thumbnail ?? id))];
  expect(Object.keys(sceneShots).sort()).toEqual(listed.sort());
  for (const id of listed) {
    for (const density of [1, 2, 3]) {
      const path = `public/map/guide/${id}-${density}.webp`;
      expect(statSync(path).size, path).toBeGreaterThan(0);
    }
  }
});

test("the guide covers every hidden target once and ranks stories independently of paint order", () => {
  const hidden = activities.filter((a) => a.ambient);
  const chapters = hiddenChapters([...activities].reverse());
  const sorted = chapters.flatMap((chapter) => chapter.groups.flat());
  expect(sorted.map((a) => a.id).sort()).toEqual(hidden.map((a) => a.id).sort());
  expect(sorted[0].id).toBe("hochzeitsfoto");
  expect(sorted.at(-1)?.id).toBe("venue-parking");
  const animals = chapters.find((section) => section.id === "wildlife")?.groups;
  expect(animals?.length).toBe(4);
  expect(new Set(animals?.flat().map((a) => a.title)).size).toBe(4);
  expect(animals?.flat().some((a) => a.title.includes("Fuchs"))).toBe(true);
});
