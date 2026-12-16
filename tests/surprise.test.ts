import { expect, test } from "vitest";
import { mapActivities } from "../src/lib/map-activities";
import { containsPoint } from "../src/lib/map-footprint";
import { sceneBounds } from "../src/lib/scene-bounds";
import { openingRolls, openingScenes, surprisePicker } from "../src/lib/surprise";

test.each([
  ["kreuzung", 510, 45],
  ["zaisenhofen-verkehr", 30, 580],
] as const)("skip %s while the street is empty on a phone", (id, quiet, busy) => {
  const street = mapActivities(sceneBounds).filter((a) => a.id === id);
  const next = surprisePicker(street);
  expect(next(quiet)).toBeUndefined();
  expect(next(busy)?.id).toBe(id);
  const options = Array.from({ length: 720 }, (_, second) => next(second));
  expect(options.filter(Boolean).length).toBeGreaterThan(30);
});

test("a round of surprises reaches unlisted scenes and does not flood the picker with repeat gardens", () => {
  const scenes = mapActivities(sceneBounds);
  const next = surprisePicker(scenes, () => 0.3);
  const titles = new Set<string>();
  for (let i = 0; i < scenes.length; i++) {
    const pick = next(0);
    if (!pick || titles.has(pick.title)) break;
    expect(pick.id).not.toBe("venue-parking");
    titles.add(pick.title);
  }
  expect(titles).toContain("Gartenfest mit Wimpelkette");
  expect(titles).toContain("Parkfest mit Livemusik");
  expect(titles).toContain("Zu Besuch beim Gartenfest");
  expect(titles).toContain("Noch eine Seite auf der Gartenbank");
  expect(titles.size).toBeGreaterThan(45);
});

test("surprises skip a waiting train and the current scene, including across a reshuffle", () => {
  const activities = mapActivities(sceneBounds).filter((a) =>
    ["ice", "gartenfest", "parkfest", "grundschule"].includes(a.id),
  );
  const next = surprisePicker(
    activities.map((a) => (a.id === "ice" ? { ...a, pointAt: () => undefined } : a)),
    () => 0,
  );
  const current = "Große Pause";
  const first = next(0, current);
  const second = next(0, current);
  expect(new Set([first?.id, second?.id])).toEqual(new Set(["gartenfest", "parkfest"]));
  expect(next(0, current)?.id).toBe(first?.id);
});

test("map-only scenes stay out of surprises even when no other activity is available", () => {
  const garden = mapActivities(sceneBounds).filter((entry) => entry.id === "gartenfest");
  const hidden = garden.map((entry) => ({ ...entry, excludeFromSurprise: true }));
  expect(surprisePicker(garden)(0)?.id).toBe("gartenfest");
  expect(surprisePicker(hidden)(0)).toBeUndefined();
});

test("the first rolls open crowd-pullers that are on stage, then the round widens", () => {
  const scenes = mapActivities(sceneBounds);
  const strongest = new Set<string>(openingScenes);
  for (const id of strongest) {
    const scene = scenes.find((entry) => entry.id === id);
    // An opener is a scene from the public list, never a hidden or map-only one.
    expect(scene && !scene.ambient && !scene.excludeFromSurprise, id).toBe(true);
  }
  let state = 7;
  const random = () => {
    state = (state * 16807) % 2147483647;
    return state / 2147483647;
  };
  const opened = new Set<string>();
  // Include the southern ICE turn inside the camera margin at second 560.
  for (const elapsed of [0, 90, 130, 250, 300, 480, 560, 700]) {
    for (let visit = 0; visit < 12; visit++) {
      const next = surprisePicker(scenes, random);
      const picks = Array.from({ length: openingRolls + 12 }, (_, roll) =>
        next(elapsed + roll * 20),
      );
      const first = picks.slice(0, openingRolls);
      expect(new Set(first.map((pick) => pick?.title)).size).toBe(openingRolls);
      for (const [roll, pick] of first.entries()) {
        if (!pick) throw Error("The dice found nothing to show");
        expect(strongest, `${pick.id} at ${elapsed} s`).toContain(pick.id);
        opened.add(pick.id);
        const time = elapsed + roll * 20;
        const point = pick.pointAt?.(time);
        if (!pick.pointAt) continue;
        // A followed opener is on the map and moving when the camera arrives.
        if (!point) throw Error(`${pick.id} is away at ${time} s`);
        expect(containsPoint(point[0], point[1])).toBe(true);
        const soon = pick.pointAt(time + 5);
        expect(soon && Math.hypot(soon[0] - point[0], soon[1] - point[1])).toBeGreaterThan(0.5);
      }
      // After the opening the dice return to the whole atlas.
      expect(picks.slice(openingRolls).some((pick) => pick && !strongest.has(pick.id))).toBe(true);
    }
  }
  expect(opened.size).toBeGreaterThanOrEqual(openingScenes.length - 1);
  // While the ICE turns at the southern edge it never opens a visit.
  for (let visit = 0; visit < 40; visit++) {
    const next = surprisePicker(scenes, random);
    for (let roll = 0; roll < openingRolls; roll++) expect(next(547)?.id).not.toBe("ice");
  }
});
