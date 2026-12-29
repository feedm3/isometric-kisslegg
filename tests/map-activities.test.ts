import { statSync } from "node:fs";
import { expect, test } from "vitest";
import { unusedGuidePreviews } from "../scripts/legacy-map-assets.mjs";
import { sceneShots } from "../scripts/scene-shots.mjs";
import venues from "../src/data/venues/venue-views.json";
import { trails } from "../src/lib/discovery-trails";
import { mapActivities } from "../src/lib/map-activities";
import { readMapLink } from "../src/lib/map-url";
import { places } from "../src/lib/places";
import { sceneBounds } from "../src/lib/scene-bounds";
import { publicScenes, sceneThemes, tipGroups } from "../src/lib/scene-guide";
import { formerGuideEntries } from "./former-guide-entries";

const activities = mapActivities(sceneBounds);

test("the public guide keeps every story ahead of the vehicle groups regardless of paint order", () => {
  const publicIds = activities.filter((s) => !s.ambient).map((s) => s.id);
  const guide = publicScenes([...activities].reverse());
  expect(guide.map((s) => s.id).sort()).toEqual(publicIds.sort());
  expect(guide.map((s) => s.id)).toEqual(publicScenes(activities).map((s) => s.id));
  const sections = guide
    .map(({ group }) => group ?? "stories")
    .filter((name, i, names) => name !== names[i - 1]);
  expect(sections).toEqual(["stories", "rail", "flight"]);
});

test("each scene belongs to exactly one theme and every public filter has a choice", () => {
  const complete = activities.filter((activity) => !activity.minor);
  expect(sceneThemes.flatMap(({ ids }) => [...ids]).sort()).toEqual(
    complete.map((s) => s.id).sort(),
  );
  for (const { id: topic, ids } of sceneThemes) {
    const listed = new Set<string>(ids);
    const choices = complete.filter((s) => !s.ambient && listed.has(s.id));
    expect(choices.length, topic).toBeGreaterThan(1);
  }
});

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
  const omitted = unusedGuidePreviews();
  for (const id of [...listed, ...trails.map((trail) => trail.preview)]) {
    for (const density of [1, 2, 3]) {
      const path = `public/map/guide/${id}-${density}.webp`;
      expect(statSync(path).size, path).toBeGreaterThan(0);
      expect(omitted.has(`guide/${id}-${density}.webp`), path).toBe(false);
    }
  }
});

test("the guide covers every hidden story once and ranks them independently of paint order", () => {
  const hidden = activities.filter((a) => a.ambient && !a.minor);
  const sorted = tipGroups([...activities].reverse()).flatMap((group) => group.scenes);
  expect(sorted.map((a) => a.id).sort()).toEqual(hidden.map((a) => a.id).sort());
  expect(sorted.map((a) => a.id)).toEqual(
    tipGroups(activities).flatMap(({ scenes }) => scenes.map((a) => a.id)),
  );
});

test("everyday passers-by and small animals stay out of the expanded guide", () => {
  const ids = tipGroups(activities).flatMap((group) => group.scenes.map(({ id }) => id));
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
