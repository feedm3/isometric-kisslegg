import { readFileSync } from "node:fs";
import { afterEach, expect, test, vi } from "vitest";
import roads from "../public/map/road-life/index.json";
import { extraVenueSheets, offlineTraffic } from "../scripts/legacy-map-assets.mjs";
import { mapActivities } from "../src/lib/map-activities";
import { WORLD_LOOP_SECONDS } from "../src/lib/map-clock";
import type { modelPainter } from "../src/lib/model-art";
import { sceneBounds } from "../src/lib/scene-bounds";

// Keep the renderer's real patch, route, mask and heading selection. Stop
// at the painter so each visible pose records its detail URL without a GPU.
const chosen = new Set<string>();
const streets = new Set<string>();
vi.mock("../src/lib/model-art", () => ({
  modelPainter(...[canvas, , , , model]: Parameters<typeof modelPainter>) {
    return Object.assign(
      (frame: number) => {
        const detail = model(frame, 0);
        if (detail) chosen.add(detail.path);
        if (canvas.dataset.road) streets.add(canvas.dataset.road);
      },
      { release() {} },
    );
  },
}));

afterEach(() => {
  vi.unstubAllGlobals();
});

test("a clipped venue pose can be the only user of the last close-up sheet", () => {
  const files = ["0.rgba.webp", "1.rgba.webp", "2.rgba.webp", "frames.bin", "3.webp"];
  // Eight columns. Model 8 fills the first sheet and clipped model 9 opens the next.
  const frames = Buffer.from([8, 0, 0xf7, 0xff, 0, 0]);
  expect(extraVenueSheets(frames, 8, files)).toEqual(["2.rgba.webp"]);
  expect(extraVenueSheets(frames.subarray(0, 2), 8, files)).toEqual(["1.rgba.webp", "2.rgba.webp"]);
  expect(() => extraVenueSheets(frames.subarray(0, 3), 8, files)).toThrow();
});

test("the junction and Zaisenhofen use the complete road fleet without the offline survey", async () => {
  const offline = offlineTraffic();
  const requested = new Set<string>();
  function asset(url: string) {
    const path = url.split("/map/")[1];
    requested.add(path);
    if (offline.has(path)) throw Error(`Offline asset requested: ${path}`);
    return readFileSync(`public/map/${path}`);
  }
  vi.stubGlobal("fetch", async (url: string) => new Response(asset(url)));
  vi.stubGlobal(
    "Image",
    class extends EventTarget {
      src = "";
      async decode() {
        asset(this.src);
      }
    },
  );
  vi.stubGlobal("window", new EventTarget());
  vi.stubGlobal("document", {
    createElement: () => ({
      dataset: {},
      style: {},
      append() {},
      remove() {},
      setAttribute() {},
      removeAttribute() {},
      getContext: () => ({}),
    }),
  });
  const activities = mapActivities(sceneBounds);
  const junction = activities.find(({ id }) => id === "kreuzung");
  if (!junction) throw Error("Missing Herrenstraße junction");
  expect(activities.find(({ id }) => id === "zaisenhofen-verkehr")?.layer).toBe(junction.layer);

  const ready = Promise.withResolvers<void>();
  let loaded = 0;
  const controller = new AbortController();
  const render = await junction.layer.load(
    document.createElement("div"),
    controller.signal,
    () => {
      if (++loaded === roads.patches.length) ready.resolve();
    },
    () => ready.reject(Error("Road patch failed")),
  );
  const view = { left: -1e6, top: -1e6, right: 1e6, bottom: 1e6, scale: 8, density: 16 };
  render(0, view);
  await ready.promise;
  for (let second = 0; second <= WORLD_LOOP_SECONDS; second++) render(second, view);
  controller.abort();

  expect(streets).toContain("Herrenstraße");
  expect(streets).toContain("Wangener Straße");
  expect(requested).toContain("road-life/vehicles.webp");
  const fleet = Array.from(roads.maskBytes, (_, i) => `vehicle-art/road-${i}.webp`);
  expect(chosen).toEqual(new Set(fleet));
  for (const path of chosen) asset(`/map/${path}`);
  expect(offline).toContain("cars.webp");
  expect(offline).toContain("traffic.bin");
  expect(offline).toContain("traffic-models.bin");
  expect(offline).toContain("vehicle-art/town-1.webp");
});
