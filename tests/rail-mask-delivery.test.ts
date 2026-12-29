import { readdirSync } from "node:fs";
import { afterEach, expect, test, vi } from "vitest";
import { unusedRailMasks } from "../scripts/rail-mask-delivery.mjs";
import { fetchMapAsset } from "../src/lib/map-asset";
import { WORLD_LOOP_SECONDS } from "../src/lib/map-clock";
import { railMasks } from "../src/lib/rail-masks";
import { trains } from "../src/lib/train-routes";

vi.mock("../src/lib/map-asset", () => ({
  fetchMapAsset: vi.fn(async () => new Response(null, { status: 404 })),
}));

afterEach(() => {
  vi.unstubAllGlobals();
  vi.doUnmock("../src/data/station.json");
  vi.doUnmock("../src/data/rail-masks.json");
  vi.doUnmock("../src/data/railway-turnbacks.json");
});

test("the exported pages cover every coach through both reversals and the UTC wrap", () => {
  vi.stubGlobal("document", { createElement: () => ({}) });
  const controller = new AbortController();
  const masks = railMasks(controller.signal, vi.fn());
  // Use the real loader without viewport or cloud culling. Even a camera that
  // starts at a remote terminal can request any coach passing through it.
  for (const train of trains) {
    for (let tick = -1; tick <= WORLD_LOOP_SECONDS * 60; tick++) {
      const center = train.position(tick / 60);
      for (const [i, { shift }] of train.coaches.entries()) {
        const distance = center + shift;
        if (distance >= 0 && distance <= train.length) continue;
        const part = i === 0 ? "rear" : i === train.coaches.length - 1 ? "front" : "coach";
        masks.at(train.id, part, distance);
      }
    }
  }
  controller.abort();
  const requests = new Set(vi.mocked(fetchMapAsset).mock.calls.map(([path]) => path));
  const offline = readdirSync("public/map/rail-masks")
    .filter((name) => name.endsWith(".pack"))
    .map((name) => `rail-masks/${name}`);
  const omitted = unusedRailMasks();
  expect(new Set(offline.filter((path) => !omitted.has(path)))).toEqual(requests);
  expect(requests).toContain("rail-masks/ice--41.pack");
  expect(requests).toContain("rail-masks/ice-13.pack");
  expect(requests).toContain("rail-masks/bodo-19.pack");
  expect(omitted).toContain("rail-masks/arverio-13.pack");
});

test("a rounding error at either signed page edge keeps both pages and unplanned routes", async () => {
  // The outer coaches stop within a fraction of a sample of -128.125 and
  // 127.875 metres, where rounding to the nearest quarter metre changes page.
  const service = {
    id: "local",
    stop: 119.875 - 1e-10,
    coaches: [{ shift: -8 }, { shift: 8 }],
  };
  vi.resetModules();
  vi.doMock("../src/data/station.json", () => ({
    default: { services: [service, { ...service, id: "unscheduled" }] },
  }));
  vi.doMock("../src/data/railway-turnbacks.json", () => ({
    default: { services: { local: { excursions: [{ terminal: -120.125 + 1e-10 }] } } },
  }));
  vi.doMock("../src/data/rail-masks.json", () => ({
    default: { local: [-3, -2, -1, 0, 1, 2], unscheduled: [-9], future: [12] },
  }));
  const delivery = await import("../scripts/rail-mask-delivery.mjs");
  expect(delivery.unusedRailMasks()).toEqual(
    new Set(["rail-masks/local--3.pack", "rail-masks/local-2.pack"]),
  );
});
