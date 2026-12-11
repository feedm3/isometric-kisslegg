import { expect, test } from "vitest";
import { mapActivities } from "../src/lib/map-activities";
import { sceneBounds } from "../src/lib/scene-bounds";
import { surprisePicker } from "../src/lib/surprise";

test.each([
  ["kreuzung", 510, 3],
  ["zaisenhofen-verkehr", 135, 17],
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
