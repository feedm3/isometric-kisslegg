import { expect, test } from "vitest";
import loops from "../src/data/encounter-loops.json";
import yard from "../src/data/schoolyard.json";
import { shoals, wake } from "../src/lib/lake-motion";
import { mapActivities } from "../src/lib/map-activities";
import { WORLD_LOOP_SECONDS } from "../src/lib/map-clock";
import { containsPoint } from "../src/lib/map-footprint";
import { sceneBounds } from "../src/lib/scene-bounds";
import { openingRolls, openingScenes, surprisePicker } from "../src/lib/surprise";
import { trains } from "../src/lib/train-routes";

// Force all ordinary draws to the festival so only the live priority
// window can select the second entry. The manifests stay out of the app shell.
function prioritySeconds(id: string, samplesPerSecond = 1) {
  const all = mapActivities(sceneBounds);
  const pair = ["parkfest", id].map((name) => {
    const scene = all.find((entry) => entry.id === name);
    if (!scene) throw Error(`Missing ${name}`);
    return scene;
  });
  return Array.from(
    { length: WORLD_LOOP_SECONDS * samplesPerSecond },
    (_, i) => i / samplesPerSecond,
  ).filter((t) => surprisePicker(pair, () => 0, [])(t)?.id === id);
}

for (const [id, routes] of [
  ["grundschule", yard.routes],
  ["schlossstoerche", loops.schlossstoerche.routes],
] as const) {
  test(`a timed roll for ${id} catches the whole cast in the published flight sequence`, () => {
    const seconds = prioritySeconds(id, 4);
    const strips = routes.flatMap((route) => route.flyby ?? []);
    expect(seconds.length).toBeGreaterThanOrEqual(3);
    expect(strips.length).toBeGreaterThan(0);
    // In the middle of the offer window, the four-second lead must put
    // every responding actor on its special strip at the same instant.
    const arrival = (seconds[0] + seconds[seconds.length - 1]) / 2 + 4;
    for (const { start, duration } of strips) {
      // Even at the last offer, allow the camera and strips to arrive
      // before the teacher points or the adult stork turns its head.
      expect(seconds[seconds.length - 1] + 1.25).toBeLessThanOrEqual(start);
      expect(arrival).toBeGreaterThan(start);
      expect(arrival).toBeLessThan(start + duration);
    }
  });
}

for (const [id, school] of [
  ["knapp-am-haken-vorbei", shoals[0]],
  ["platsch-am-obersee", shoals[1]],
  ["seegespenst", shoals[2]],
] as const) {
  test(`timed rolls for ${id} lead to visible fish reactions throughout the world loop`, () => {
    const seconds = prioritySeconds(id);
    expect(seconds.length).toBeGreaterThanOrEqual((3 * WORLD_LOOP_SECONDS) / school.period);
    for (const t of seconds) {
      const { period, frame } = school.splash;
      const next = (Math.floor(t / period - frame / 48) + 1 + frame / 48) * period;
      expect(next - t).toBeGreaterThanOrEqual(2.5);
      expect(next - t).toBeLessThanOrEqual(5.5);
      expect(wake(school, next + 0.5, 0)).toBeDefined();
    }
  });
}

test("a live roll can catch a passing aircraft without repeating a title or nudging paused visitors", () => {
  const all = mapActivities(sceneBounds);
  const roll = surprisePicker(all, () => 0);
  const paused = surprisePicker(all, () => 0);
  expect(roll(677)?.id).toBe("grundschule");
  expect(roll(677.25)?.id).not.toBe("grundschule");
  expect(roll(692)?.id).toBe("schlossstoerche");
  expect(paused(677, undefined, false)?.id).not.toBe("grundschule");
});

test("the dice offer the pasture in time to see the train on both legs", () => {
  const shuttle = trains.find((s) => s.id === "bodo");
  if (!shuttle) throw Error("No train to the pasture");
  const seconds = prioritySeconds("zugweide");
  expect(seconds.length).toBeGreaterThanOrEqual(8 * 2);
  for (const second of seconds) {
    // The cab must actually cross the meadow on the current timetable.
    const now = shuttle.position(second) - 1720;
    const after = shuttle.position(second + 7) - 1720;
    expect(now * after).toBeLessThan(0);
  }
});

test.each([
  ["kreuzung", 477, 186],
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
    expect(pick.id).not.toBe("hausparty-am-achweg");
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
