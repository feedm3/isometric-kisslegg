import { afterEach, expect, test, vi } from "vitest";
import { mapActivities } from "../src/lib/map-activities";
import { sceneBounds } from "../src/lib/scene-bounds";

const activities = mapActivities(sceneBounds);

function visit(id: string) {
  const scene = activities.find((activity) => activity.id === id);
  if (!scene) throw Error(`Missing encounter ${id}`);
  const story = Promise.withResolvers<void>();
  const dressing = Promise.withResolvers<void>();
  const imports: string[] = [];
  const artwork: string[] = [];
  const ground: string[] = [];
  vi.doMock("../src/data/encounter-loops.json", async (original) => {
    imports.push("story");
    await story.promise;
    return original();
  });
  vi.doMock("../src/data/scene-dressing.json", async (original) => {
    imports.push("dressing");
    await dressing.promise;
    return original();
  });
  vi.doMock("../src/lib/looping-scene", () => ({
    loopingScene: (_manifest: unknown, name: string, decor?: string) => async () => {
      artwork.push(name);
      if (decor) ground.push(decor);
      return vi.fn();
    },
  }));
  const controller = new AbortController();
  const loaded = scene.layer.load({} as HTMLElement, controller.signal, vi.fn(), vi.fn());
  return { story, dressing, imports, artwork, ground, controller, loaded };
}

afterEach(() => {
  vi.doUnmock("../src/data/encounter-loops.json");
  vi.doUnmock("../src/data/scene-dressing.json");
  vi.doUnmock("../src/lib/looping-scene");
  vi.resetModules();
});

test("the market fetches both manifests together and starts its story during a slow dressing load", async () => {
  const { story, dressing, imports, artwork, ground, loaded } = visit("eisnase");
  await vi.waitFor(() => expect(imports.toSorted()).toEqual(["dressing", "story"]));
  story.resolve();
  await vi.waitFor(() => expect(artwork).toEqual(["encounters/eisnase/actors"]));
  expect(ground).toEqual(["scene-dressing/eisnase/ground"]);
  dressing.resolve();
  await loaded;
  expect(artwork.slice(1).toSorted()).toEqual([
    "scene-dressing/eisnase/tauben/actors",
    "scene-dressing/eisnase/tisch/actors",
  ]);
});

test("a failed companion import cancels the story before it can paint a stale market", async () => {
  const { story, dressing, imports, artwork, loaded } = visit("eisnase");
  await vi.waitFor(() => expect(imports).toHaveLength(2));
  const failed = expect(loaded).rejects.toThrow();
  dressing.reject(new Error("Missing companion manifest"));
  await failed;
  story.resolve();
  // Let the held import and the existing story listeners finish before checking.
  await import("../src/data/encounter-loops.json");
  await new Promise((resolve) => setTimeout(resolve, 0));
  expect(artwork).toEqual([]);
});

test("a plain encounter does not load the companion manifest", async () => {
  const { story, imports, artwork, loaded } = visit("schlossstoerche");
  story.resolve();
  await loaded;
  expect(imports).toEqual(["story"]);
  expect(artwork).toEqual(["encounters/schlossstoerche/actors"]);
});

test("leaving during the imports prevents late artwork from attaching to the pane", async () => {
  const { story, dressing, imports, artwork, controller, loaded } = visit("eisnase");
  await vi.waitFor(() => expect(imports).toHaveLength(2));
  controller.abort();
  dressing.resolve();
  story.resolve();
  await expect(loaded).rejects.toMatchObject({ name: "AbortError" });
  expect(artwork).toEqual([]);
});
