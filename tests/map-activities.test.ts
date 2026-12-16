import { statSync } from "node:fs";
import { expect, test } from "vitest";
import { sceneShots } from "../scripts/scene-shots.mjs";
import venues from "../src/data/venues/venue-views.json";
import { mapActivities } from "../src/lib/map-activities";
import { readMapLink } from "../src/lib/map-url";
import { places } from "../src/lib/places";
import { sceneBounds } from "../src/lib/scene-bounds";
import { hiddenChapters } from "../src/lib/scene-guide";
import { formerGuideEntries } from "./former-guide-entries";

const activities = mapActivities(sceneBounds);

test("activity links resolve uniquely alongside places and legacy links", () => {
  expect(readMapLink(new URL("https://atlas.test/#papierflieger")).target).toBe("hofrennen");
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
  const listed = activities.filter(({ minor }) => !minor).map(({ id }) => id);
  // Former guide entries keep their capture settings for shared-link checks.
  const captures = [...listed, ...Object.keys(formerGuideEntries)];
  expect(Object.keys(sceneShots).sort()).toEqual(captures.sort());
  for (const id of listed) {
    for (const density of [1, 2, 3]) {
      const path = `public/map/guide/${id}-${density}.webp`;
      expect(statSync(path).size, path).toBeGreaterThan(0);
    }
  }
});

test("the guide covers every hidden story once and ranks them independently of paint order", () => {
  const hidden = activities.filter((a) => a.ambient && !a.minor);
  const sorted = hiddenChapters([...activities].reverse()).flatMap((chapter) => chapter.scenes);
  expect(sorted.map((a) => a.id).sort()).toEqual(hidden.map((a) => a.id).sort());
  expect(sorted[0].id).toBe("wald-dinos");
  expect(sorted.at(-1)?.id).toBe("graugaense");
});

test("everyday passers-by and small animals stay out of the unlocked guide", () => {
  const ids = hiddenChapters(activities).flatMap((chapter) => chapter.scenes.map(({ id }) => id));
  for (const id of ["spaziergang", "parklauf", "hofkehren", "venue-parking", "feldhase-0-1"]) {
    expect(
      activities.some((a) => a.id === id),
      id,
    ).toBe(true);
    expect(ids).not.toContain(id);
  }
  // Nothing on the public list may be marked as an everyday scene.
  expect(activities.filter((a) => a.minor && !a.ambient)).toEqual([]);
});
