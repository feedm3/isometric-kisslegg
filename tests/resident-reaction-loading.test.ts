import { afterEach, expect, test, vi } from "vitest";
import { atlasResidents } from "../src/lib/atlas-residents";
import type { MapTexture } from "../src/lib/map-texture";
import type { View } from "../src/lib/street-sprites";

const { load } = vi.hoisted(() => ({
  load: vi.fn<(path: string, signal: AbortSignal) => Promise<MapTexture>>(),
}));
vi.mock("../src/lib/map-texture", () => ({ loadMapTexture: load }));
vi.mock("../src/data/atlas-residents.json", () => ({
  cellSize: 256,
  occupancy: { span: 64, rows: { 0: [0, 1], 30: [-1], 35: [1] } },
}));
vi.mock("../src/lib/map-asset", () => ({
  fetchMapAsset: async (path: string) =>
    Response.json(
      path.endsWith("cells.json")
        ? {
            "0_0": [
              [30, 50, 2, 0],
              [100, 50, 8, 0],
            ],
            "0_8": [[125.25, 2253.75, 7, 30, 332]],
            "-1_7": [[-20.5, 1954.5, 7, 130, 712]],
          }
        : {
            actors: {
              "30,50": [718, 6, 3],
              "100,50": [90, 6, 1],
              "125.25,2253.75": [307.061, 7.5, 0],
              "-20.5,1954.5": [312.756, 7.869, 0],
            },
          },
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
  let view: View = { left: 0, right: 125, top: 0, bottom: 100, scale: 4, density: 4 };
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
    async at(seconds: number, camera?: Partial<View>) {
      time = seconds;
      if (camera) view = { ...view, ...camera };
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

// A 390 × 728 phone at DPR 3, zoom 6 → 3. Both gardens share the same style.
const closeView = {
  left: 80.875,
  right: 169.625,
  top: 2188.25,
  bottom: 2319.25,
  padding: 20,
  scale: 8,
  density: 24,
};
const pinchView = {
  left: -117.75,
  right: 368.25,
  top: 1841.75,
  bottom: 2665.75,
  padding: 48,
  scale: 1,
  density: 24,
  zooming: true,
  deferDetail: true,
};

test("a shared gesture does not start a new neighbour's reaction at the old density", async () => {
  const { residents, at } = await garden();
  await at(315, closeView);
  expect(residents.map((actor) => actor.dataset.density)).toEqual(["12"]);
  expect(requests()).toHaveLength(0);
  load.mockClear();
  await at(315, pinchView);
  expect(residents.map((actor) => actor.dataset.density)).toEqual(["12", "12"]);
  expect(load).not.toHaveBeenCalled();
  await at(315, { density: 3, zooming: false, deferDetail: false });
  expect(residents.map((actor) => actor.dataset.density)).toEqual(["6", "6"]);
  expect(residents.map((actor) => actor.dataset.cue)).toEqual([undefined, "wave"]);
  expect(requests().map(([path]) => path)).toEqual(["atlas-residents/art/7r-6.rgba.webp"]);
});

test("a pinch can reuse an active reaction for a neighbour and reverse without a reload", async () => {
  const { residents, at } = await garden();
  await at(310, closeView);
  expect(residents[0].dataset.cue).toBe("wave");
  load.mockClear();
  await at(313, pinchView);
  expect(residents.map((actor) => actor.dataset.cue)).toEqual(["wave", "wave"]);
  await at(313, { ...closeView, deferDetail: false });
  expect(residents[0].dataset.cue).toBe("wave");
  expect(residents[1].remove).toHaveBeenCalledOnce();
  expect(load).not.toHaveBeenCalled();
});

test("a pinch keeps an existing resident sharp and previews new neighbours until it settles", async () => {
  const { residents, at } = await garden();
  await at(92, { right: 70, scale: 8, density: 24 });
  expect(residents.map((actor) => actor.dataset.density)).toEqual(["12"]);
  load.mockClear();
  await at(92, { right: 125, scale: 1, zooming: true, deferDetail: true });
  expect(residents.map((actor) => actor.dataset.density)).toEqual(["12", "2"]);
  expect(load).not.toHaveBeenCalled();

  // A new viewport can end deferral before zoomend, even on a paused map.
  await at(92, { density: 3, deferDetail: false });
  expect(residents.map((actor) => actor.dataset.density)).toEqual(["6", "6"]);
  expect(residents[1].dataset.cue).toBe("wave");
  expect(requests().map(([path]) => path)).toEqual(["atlas-residents/art/8r-6.rgba.webp"]);
});

test("a failed preview sheet still lets residents appear during a held pinch", async () => {
  const { residents, at } = await garden();
  load.mockImplementation(async (path) => {
    if (path.endsWith("/base.rgba.webp")) throw Error("missing preview");
    return texture();
  });
  await at(92, { scale: 1, density: 24, zooming: true, deferDetail: true });
  expect(residents.map((actor) => actor.dataset.density)).toEqual(["12", "12"]);
  expect(residents[1].dataset.cue).toBe("wave");
});

test("a settled resident keeps its preview until a failed detail download recovers", async () => {
  const { residents, at } = await garden();
  await at(92, { scale: 1, density: 24, zooming: true, deferDetail: true });
  load.mockImplementation(async (path) => {
    if (path.endsWith("/8-6.rgba.webp")) throw Error("missing detail");
    return texture();
  });
  await at(92, { density: 3, zooming: false, deferDetail: false });
  expect(residents.map((actor) => actor.dataset.density)).toEqual(["6", "2"]);
  expect(residents[1].dataset.cue).toBeUndefined();
  load.mockImplementation(async () => texture());
  await vi.advanceTimersByTimeAsync(30_000);
  expect(residents[1].dataset.density).toBe("6");
  expect(residents[1].dataset.cue).toBe("wave");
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
  await at(719, { scale: 1, zooming: true, deferDetail: true });
  expect(requests()[0][1].aborted).toBe(false);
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
