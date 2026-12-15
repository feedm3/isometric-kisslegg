import { expect, test } from "vitest";
import loops from "../src/data/encounter-loops.json";
import encounters from "../src/data/encounters.json";
import dressing from "../src/data/scene-dressing.json";
import { type LoopManifest, loopTrack } from "../src/lib/looping-scene";
import { mapActivities } from "../src/lib/map-activities";
import { WORLD_LOOP_SECONDS } from "../src/lib/map-clock";
import { zoomAround } from "../src/lib/map-url";
import { sceneBounds } from "../src/lib/scene-bounds";
import { dressedScene } from "../src/lib/scene-dressing";
import { hiddenChapters } from "../src/lib/scene-guide";
import type { StreetScene } from "../src/lib/street-sprites";
import { surprisePicker } from "../src/lib/surprise";

const activities = mapActivities(sceneBounds);
const cells: Record<string, Record<string, LoopManifest>> = dressing;
const stories: Record<string, LoopManifest> = loops;
const dressed = Object.keys(cells);

test("companion cells never become scenes of their own in the dice or the guide", () => {
  const names = new Set(
    dressed.flatMap((id) =>
      Object.entries(cells[id]).flatMap(([name, cell]) => [name, cell.routes[0].id]),
    ),
  );
  expect(names.size).toBeGreaterThan(0);
  expect(activities.filter(({ id }) => names.has(id))).toEqual([]);
  const guide = hiddenChapters(activities).flatMap((chapter) => chapter.groups.flat());
  expect(guide.filter(({ id }) => names.has(id))).toEqual([]);
  // Each dressed story is still drawn once, however many cells surround it.
  const draw = surprisePicker(activities, () => 0.999999);
  const drawn = new Map<string, number>();
  for (let i = 0; i < activities.length * 2; i++) {
    const pick = draw(0);
    if (pick) drawn.set(pick.id, (drawn.get(pick.id) ?? 0) + 1);
  }
  for (const id of drawn.keys()) expect(names.has(id), id).toBe(false);
  expect(activities.filter(({ id }) => dressed.includes(id)).map(({ id }) => id)).toEqual(
    encounters.filter(({ id }) => dressed.includes(id)).map(({ id }) => id),
  );
});

test("a dressed scene loads for its whole surroundings and highlights only the story", () => {
  for (const id of dressed) {
    const view = encounters.find((entry) => entry.id === id);
    const activity = activities.find((entry) => entry.id === id);
    if (!view?.sceneryBounds || !activity) throw Error(`Missing dressed scene ${id}`);
    expect(activity.layer.bounds).toEqual([view.sceneryBounds]);
    expect(activity.groupBounds).toEqual(view.bounds);
    const [left, top, right, bottom] = view.sceneryBounds;
    for (const [name, cell] of Object.entries(cells[id])) {
      const [x, y] = cell.routes[0].point ?? [];
      expect(x > left && x < right && y > top && y < bottom, `${id}/${name}`).toBe(true);
    }
  }
});

test("companion cells keep step with their story across the world loop", () => {
  const empty = new DataView(new ArrayBuffer(0));
  for (const id of dressed) {
    const [story] = stories[id].routes;
    const lead = loopTrack(empty, 8, story);
    for (const [name, cell] of Object.entries(cells[id])) {
      const [route] = cell.routes;
      if (route.length === 1) continue;
      const track = loopTrack(empty, 8, route);
      const phase = (t: ReturnType<typeof track.at>, length: number, offset: number) =>
        (t.from - offset + t.mix) / length;
      for (const seconds of [0.01, 3.7, 359.99, WORLD_LOOP_SECONDS - 0.01]) {
        expect(phase(track.at(seconds), route.length, route.offset), `${id}/${name}`).toBeCloseTo(
          phase(lead.at(seconds), story.length, story.offset),
          6,
        );
      }
      // 719.99 s to 0.01 s advances by the same fraction of a pose as any other 20 ms.
      const pose = (seconds: number) => {
        const at = track.at(seconds);
        return at.from + at.mix;
      };
      const step = (a: number, b: number) => (pose(b) - pose(a) + route.length) % route.length;
      expect(step(WORLD_LOOP_SECONDS - 0.01, 0.01)).toBeCloseTo(step(100, 100.02), 6);
    }
  }
});

test("a companion cell that fails to load leaves the story and the other cells running", async () => {
  const [id] = dressed;
  const names = Object.keys(cells[id]);
  const painted: string[] = [];
  const hidden: string[] = [];
  const scene = (name: string, active: boolean): StreetScene =>
    Object.assign(() => void painted.push(name), {
      hide: () => void hidden.push(name),
      active: () => active,
    });
  const pane = {} as HTMLElement;
  const result = await dressedScene(
    id,
    Promise.resolve(scene("story", false)),
    (_manifest, name) => async () => {
      if (name.includes(`/${names[0]}/`)) throw Error("offline");
      return scene(name, true);
    },
    pane,
    new AbortController().signal,
    () => {},
  );
  result(0, { left: 0, top: 0, right: 1, bottom: 1 });
  const others = names.slice(1).map((name) => `scene-dressing/${id}/${name}/actors`);
  expect(painted).toEqual(["story", ...others]);
  expect(result.active?.()).toBe(others.length > 0);
  result.hide?.();
  expect(hidden).toEqual(painted);
});

test("a phone steps back until the dressing fits, a wide screen keeps the close view", () => {
  for (const id of dressed) {
    const view = activities.find((entry) => entry.id === id)?.view;
    if (!view || !("point" in view) || !view.around) throw Error(`Missing view of ${id}`);
    const { point, zoom, around } = view;
    expect(zoomAround(point, zoom, around, 1600), id).toBe(zoom);
    const phone = zoomAround(point, zoom, around, 390);
    // Native pixels from the centre to either edge of the screen.
    const half = 390 / 2 / 2 ** (phone - 3);
    const fits = point[0] - half <= around[0] && point[0] + half >= around[2];
    // The widest dressings stop at half the size, where the story stays legible.
    expect(fits || phone === zoom - 1, id).toBe(true);
  }
});
