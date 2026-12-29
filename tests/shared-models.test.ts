import { afterEach, expect, test, vi } from "vitest";
import { sharedModels } from "../scripts/map-bundles.mjs";
import { loadMapTexture } from "../src/lib/map-texture";

vi.mock("../src/lib/map-texture", () => ({
  loadMapTexture: vi.fn(async () => ({ width: 10, height: 16 })),
}));
const { changed } = vi.hoisted(() => ({ changed: new Set<string>() }));
vi.mock("node:fs", async (importOriginal) => {
  const fs = await importOriginal<typeof import("node:fs")>();
  return {
    ...fs,
    readFileSync: (path: string) =>
      changed.has(path) ? Buffer.from("new artwork") : fs.readFileSync(path),
  };
});

afterEach(() => {
  vi.unstubAllEnvs();
  vi.resetModules();
  vi.clearAllMocks();
  changed.clear();
});

test("the exported hike and train references reuse a single pending texture per pose", async () => {
  const { aliases, omitted } = sharedModels();
  vi.stubEnv("NEXT_PUBLIC_MAP_SHARED_MODELS", JSON.stringify(aliases));
  const { modelImage } = await import("../src/lib/model-art");
  const walk = modelImage("zellersee-runde/models/51.rgba.webp");
  expect(modelImage("wiesengaenger/models/51.rgba.webp")).toBe(walk);
  expect(modelImage("burgermoos/models/51.rgba.webp")).toBe(walk);
  const train = modelImage("vehicle-art/bodo-0-126.webp");
  expect(modelImage("vehicle-art/bodo-1-126.webp")).toBe(train);
  await Promise.all([walk.ready, train.ready]);
  expect(loadMapTexture).toHaveBeenCalledTimes(2);
  for (const [file] of vi.mocked(loadMapTexture).mock.calls) expect(omitted.has(file)).toBe(false);
  expect(omitted.has("zellersee-runde/models/frames.bin")).toBe(false);
});

test("one new outfit preserves separate artwork for that hike without duplicating the other", async () => {
  changed.add("public/map/zellersee-runde/models/1.rgba.webp");
  const { aliases, omitted } = sharedModels();
  expect(omitted.has("zellersee-runde/models/51.rgba.webp")).toBe(false);
  expect(omitted.has("wiesengaenger/models/51.rgba.webp")).toBe(true);
  vi.stubEnv("NEXT_PUBLIC_MAP_SHARED_MODELS", JSON.stringify(aliases));
  const { modelImage } = await import("../src/lib/model-art");
  const view = modelImage("zellersee-runde/models/1.rgba.webp");
  expect(view).not.toBe(modelImage("burgermoos/models/1.rgba.webp"));
  await view.ready;
  expect(loadMapTexture).toHaveBeenCalledWith("zellersee-runde/models/1.rgba.webp");
});
