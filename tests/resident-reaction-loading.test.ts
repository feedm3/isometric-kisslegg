import { afterEach, expect, test, vi } from "vitest";
import { atlasResidents } from "../src/lib/atlas-residents";
import type { MapTexture } from "../src/lib/map-texture";

const { load } = vi.hoisted(() => ({
  load: vi.fn<(path: string, signal: AbortSignal) => Promise<MapTexture>>(),
}));
vi.mock("../src/lib/map-texture", () => ({ loadMapTexture: load }));
vi.mock("../src/lib/map-asset", () => ({
  fetchMapAsset: async (path: string) =>
    Response.json(
      path.endsWith("cells.json")
        ? {
            "0_0": [
              [30, 50, 2, 0],
              [100, 50, 8, 0],
            ],
          }
        : { actors: { "30,50": [718, 6, 3], "100,50": [90, 6, 1] } },
    ),
}));

class Canvas {
  dataset: Record<string, string> = {};
  style = {};
  setAttribute = vi.fn();
  removeAttribute = vi.fn();
  remove = vi.fn();
  getContext = () => ({ clearRect: vi.fn(), drawImage: vi.fn() });
}
const texture = () => new Canvas() as unknown as MapTexture;
const requests = () => load.mock.calls.filter(([name]) => /\d+r-/.test(name));

async function garden(pending?: Promise<MapTexture>) {
  vi.useFakeTimers();
  vi.stubGlobal("document", { createElement: () => new Canvas() });
  vi.stubGlobal("HTMLCanvasElement", Canvas);
  load.mockImplementation(async (path) =>
    pending && path.endsWith("/2r-6.rgba.webp") ? pending : texture(),
  );
  const view = { left: 0, right: 125, top: 0, bottom: 100, scale: 4, density: 4 };
  const residents: Canvas[] = [];
  const pane = { append: (canvas: Canvas) => residents.push(canvas) };
  let time = 0;
  const paint = await atlasResidents(
    pane as unknown as HTMLElement,
    new AbortController().signal,
    () => paint(time, view),
    vi.fn(),
  );
  return {
    residents,
    async at(seconds: number) {
      time = seconds;
      paint(time, view);
      await vi.advanceTimersByTimeAsync(0);
    },
  };
}

afterEach(() => {
  load.mockReset();
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

test("a stationary view warms just the next strip and keeps its pose across the seam", async () => {
  const { residents, at } = await garden();
  await at(700);
  expect(residents.map((actor) => actor.dataset.density)).toEqual(["6", "6"]);
  expect(requests()).toHaveLength(0);
  await vi.advanceTimersByTimeAsync(25_000); // A paused map has no wall-clock prefetch.
  await at(713.9);
  expect(requests()).toHaveLength(0);
  await at(714);
  expect(requests().map(([path]) => path)).toEqual(["atlas-residents/art/2r-6.rgba.webp"]);
  expect(residents[0].dataset.cue).toBeUndefined();
  for (const phase of [719.99, 0.01]) {
    await at(phase);
    expect(residents[0].dataset.cue).toBe("lookup");
  }
  await at(4);
  expect(residents[0].dataset.cue).toBeUndefined();
  await at(92); // Resume in a different resident's window.
  expect(residents[1].dataset.cue).toBe("wave");
  await at(719); // A rewind can reuse the decoded strip.
  expect(residents[0].dataset.cue).toBe("lookup");
  expect(residents[1].dataset.cue).toBeUndefined();
  expect(requests()).toHaveLength(2);
});

test("a strip arriving during a pause paints the held moment without a new tick", async () => {
  const pending = Promise.withResolvers<MapTexture>();
  const { residents, at } = await garden(pending.promise);
  await at(715);
  await at(719);
  expect(residents[0].dataset.cue).toBeUndefined();
  await vi.advanceTimersByTimeAsync(12_000);
  pending.resolve(texture());
  await vi.advanceTimersByTimeAsync(0);
  expect(residents[0].dataset.cue).toBe("lookup");
  await at(20);
  expect(residents[0].dataset.cue).toBeUndefined();
});

test("a late reaction sheet cannot replace a gesture after its window", async () => {
  const pending = Promise.withResolvers<MapTexture>();
  const { residents, at } = await garden(pending.promise);
  await at(719);
  const [, signal] = requests()[0];
  expect(signal.aborted).toBe(false);
  expect(residents[0].dataset.cue).toBeUndefined();
  await at(5);
  expect(signal.aborted).toBe(true);
  const late = texture();
  pending.resolve(late);
  await vi.advanceTimersByTimeAsync(0);
  expect(late.width).toBe(0);
  expect(residents[0].dataset.cue).toBeUndefined();
});
