import { readdirSync } from "node:fs";
import { afterEach, expect, test, vi } from "vitest";
import stationArt from "../public/map/station/index.json";
import { sharedModels } from "../scripts/map-bundles.mjs";
import { unusedRailArt } from "../scripts/rail-art-delivery.mjs";
import timetable from "../src/data/railway-turnbacks.json";
import { WORLD_LOOP_SECONDS } from "../src/lib/map-clock";
import { modelImage } from "../src/lib/model-art";
import { regionalTrains } from "../src/lib/regional-trains";

vi.mock("../src/lib/map-footprint", () => ({ tileCoverage: () => "inside" }));
vi.mock("../src/lib/model-art", () => ({
  modelImage: vi.fn(() => ({ pixels: 1 })),
  vehicleArtDensity: 16,
}));

afterEach(() => {
  vi.unstubAllGlobals();
  vi.doUnmock("../src/data/railway.json");
  vi.doUnmock("../src/data/railway-turnbacks.json");
  vi.doUnmock("../public/map/station/index.json");
});

test("every heading requested over the entire 720 s loop survives export", async () => {
  // Keep the real renderer and timetable, including station handoff. Replace
  // the image loader and remove camera and cloud culling to see all requests.
  vi.stubGlobal("document", {
    createElement: () => ({
      dataset: {},
      style: {},
      setAttribute() {},
      removeAttribute() {},
      getContext: () => ({}),
    }),
  });
  const pane = { append() {} } as HTMLElement;
  for (const density of [1, 16]) {
    const render = await regionalTrains(pane, new AbortController().signal, vi.fn(), {});
    const view = { left: -1e6, top: -1e6, right: 1e6, bottom: 1e6, density, scale: density / 16 };
    for (let tick = -1; tick <= WORLD_LOOP_SECONDS * 60; tick++) render(tick / 60, view);
  }
  const models = sharedModels();
  const paths = [
    ...vi.mocked(modelImage).mock.calls.map(([path]) => path),
    ...stationArt.models.map((key) => `vehicle-art/${key}.webp`),
  ];
  const requested = new Set(
    paths.map((path) => {
      const alias = models.aliases.find(([from]) => path.startsWith(from));
      return alias ? alias[1] + path.slice(alias[0].length) : path;
    }),
  );
  const omitted = unusedRailArt(models);
  const published = new Set(
    ["railway-art", "vehicle-art"].flatMap((folder) =>
      readdirSync(`public/map/${folder}`)
        .filter((name) => /^(ice|arverio|bodo)-/.test(name))
        .map((name) => `${folder}/${name}`)
        .filter((path) => !models.omitted.has(path) && !omitted.has(path)),
    ),
  );
  expect(published).toEqual(requested);
  expect(omitted.intersection(models.omitted).size).toBe(0);
  expect(omitted).toContain("railway-art/bodo-1-100.webp");
  expect(omitted).toContain("vehicle-art/arverio-0-218.webp");
});

test("a longer run restores a bend, retaining both sides of ties and shared station art", async () => {
  const schedule = structuredClone(timetable);
  schedule.camera = { azimuth: 0, foreshortening: 1 };
  const points = [[0, 0, 0]];
  // The first direction falls on the rounding boundary between 90 and 92.
  // The bend at 2635 lies within 128 m of the outer cab, beyond the centre.
  for (const [end, heading] of [
    [2635, 91],
    [2648, 94],
    [3200, 100],
  ]) {
    const [start, x, y] = points[points.length - 1];
    const angle = (heading * Math.PI) / 128;
    points.push([end, x + (end - start) * Math.cos(angle), y - (end - start) * Math.sin(angle)]);
  }
  vi.resetModules();
  vi.doMock("../src/data/railway-turnbacks.json", () => ({ default: schedule }));
  vi.doMock("../src/data/railway.json", () => ({
    default: {
      bodo: points,
      ice: [
        [-6000, 0, 0],
        [0, 6000, 0],
        [2000, 4000, 0],
      ],
    },
  }));
  vi.doMock("../public/map/station/index.json", () => ({ default: { models: ["bodo-1-110"] } }));
  const { unusedRailArt } = await import("../scripts/rail-art-delivery.mjs");
  const models = sharedModels();
  const omitted = unusedRailArt(models);
  for (const angle of [90, 92, 94, 218, 220, 222]) {
    expect(omitted).not.toContain(`railway-art/bodo-1-${angle}.webp`);
  }
  expect(omitted).not.toContain("vehicle-art/bodo-1-110.webp"); // station only
  expect(omitted).not.toContain("vehicle-art/bodo-1-168.webp"); // target of bodo-0-168
  expect(omitted).toContain("railway-art/bodo-1-100.webp");
  schedule.services.bodo.excursions[0].terminal = 2800;
  expect(unusedRailArt(models)).not.toContain("railway-art/bodo-1-100.webp");
  // Unknown Arverio track, opposing ICE segments and an unsurveyed terminal.
  schedule.services.bodo.excursions[0].terminal = 4000;
  expect(unusedRailArt(models).size).toBe(0);
});
