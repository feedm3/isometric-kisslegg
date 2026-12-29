import { afterEach, expect, test, vi } from "vitest";
import solar from "../src/data/solar-field.json";
import { staticScenery } from "../src/lib/static-scenery";
import { shareStreetView } from "../src/lib/street-view";

// A close view inside one tile of the southern bank.
const view = (density: number) => ({ left: 7580, top: 1200, right: 7610, bottom: 1240, density });

function open(density: number, targetScale?: number, devicePixelRatio = 1) {
  const images: ImageStub[] = [];
  class ImageStub {
    src = "";
    style = { cssText: "", clipPath: "" };
    visibilityChanges: boolean[] = [];
    get hidden() {
      return this.visibilityChanges.at(-1) ?? false;
    }
    set hidden(value: boolean) {
      this.visibilityChanges.push(value);
    }
    gate = Promise.withResolvers<void>();
    addEventListener = vi.fn();
    after = vi.fn();
    remove = vi.fn();
    removeAttribute = vi.fn();
    replaceWith = vi.fn();
    decode() {
      images.push(this);
      return this.gate.promise;
    }
  }
  vi.stubGlobal("Image", ImageStub);
  vi.stubGlobal("window", Object.assign(new EventTarget(), { devicePixelRatio }));
  vi.stubGlobal("navigator", { onLine: true });
  const pane = { append: vi.fn() };
  const lifetime = new AbortController();
  shareStreetView({ ...view(density), targetScale, deferDetail: targetScale !== undefined });
  const ready = staticScenery(
    pane as unknown as HTMLElement,
    lifetime.signal,
    "solar-field",
    solar,
  );
  return { images, pane, lifetime, ready };
}

afterEach(() => {
  shareStreetView(undefined);
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

test.each([
  [0.125, "overview-4"],
  [0.25, "overview-4"],
  [0.251, "overview-2"],
  [0.5, "overview-2"],
  [0.501, "base"],
  [8, "base"],
] as const)("density %s starts with one sufficiently sampled image", async (density, name) => {
  const { images, pane, ready } = open(density);
  expect(images).toHaveLength(1);
  expect(images[0].src).toMatch(new RegExp(`/solar-field/${name}\\.webp$`));
  expect(pane.append).not.toHaveBeenCalled();
  images[0].gate.resolve();
  await ready;
  expect(pane.append).toHaveBeenCalledWith(images[0]);
});

test.each([
  [1, "overview-4"],
  [2, "overview-2"],
  [3, "base"],
] as const)(
  "a new site during zoom-out samples the destination at %s× DPR",
  async (ratio, name) => {
    const { images, ready } = open(1, 0.25, ratio);
    expect(images[0].src).toContain(`/solar-field/${name}.webp`);
    images[0].gate.resolve();
    const paint = await ready;
    paint(0, { ...view(1), targetScale: 0.25, deferDetail: true });
    paint(0, view(0.25 * ratio));
    expect(images).toHaveLength(1);
  },
);

test("a late base inherits the clip of the fully decoded panels during a pinch", async () => {
  const { images, ready } = open(0.25);
  const [small] = images;
  small.gate.resolve();
  const paint = await ready;
  paint(0, view(0.5));
  paint(0, view(4));
  const [, middle, base, tile] = images;
  expect(middle.removeAttribute).toHaveBeenCalledWith("src");
  middle.gate.resolve();
  tile.gate.resolve();
  await Promise.resolve();
  expect(small.replaceWith).not.toHaveBeenCalled();
  expect(small.hidden).toBe(true);
  paint(0, { ...view(4), right: 7700, deferDetail: true });
  const clip = small.style.clipPath;
  expect(clip).toMatch(/^polygon\(evenodd/);
  base.gate.resolve();
  await Promise.resolve();
  expect(small.replaceWith).toHaveBeenCalledWith(base);
  expect(base.style.clipPath).toBe(clip);
  expect(base.hidden).toBe(false);
  expect(tile.hidden).toBe(false);
  paint(0, view(4));
  expect(base.hidden).toBe(true);
  paint(0, view(0.25));
  expect(tile.remove).toHaveBeenCalled();
  expect(base.hidden).toBe(false);
  expect(base.style.clipPath).toBe("");
  expect(images).toHaveLength(4);
});

test("a short pan waits for the current tile, a longer one swaps equally sized sets", async () => {
  const { images, ready } = open(1);
  const [base] = images;
  base.gate.resolve();
  const paint = await ready;
  paint(0, view(4));
  const first = images[1];
  const changes = () => images.map((image) => image.visibilityChanges.length);
  const loading = changes();
  paint(0, { ...view(4), top: 1199 });
  expect(changes()).toEqual(loading);
  first.gate.resolve();
  await Promise.resolve();
  expect(base.hidden).toBe(true);
  expect(first.hidden).toBe(false);
  const visible = changes();
  paint(0, view(4));
  expect(changes()).toEqual(visible);
  paint(0, { ...view(4), left: 7620, right: 7650 });
  expect(first.remove).toHaveBeenCalledOnce();
  expect(base.hidden).toBe(false);
  expect(images).toHaveLength(3);
  images[2].gate.resolve();
  await Promise.resolve();
  expect(base.hidden).toBe(true);
  expect(images[2].hidden).toBe(false);
});

test("a broken overview falls back to the original before the first paint", async () => {
  const { images, pane, ready } = open(0.25);
  images[0].gate.reject(new Error("overview unavailable"));
  await Promise.resolve();
  expect(images[1].src).toMatch(/\/solar-field\/base\.webp$/);
  images[1].gate.resolve();
  await ready;
  expect(pane.append).toHaveBeenCalledExactlyOnceWith(images[1]);
});

test("failed upgrades keep the visible image until a new visit permits a retry", async () => {
  const { images, ready } = open(0.25);
  const [small] = images;
  small.gate.resolve();
  const paint = await ready;
  paint(0, view(0.5));
  images[1].gate.reject(new Error("bad overview"));
  await Promise.resolve();
  expect(images[2].src).toMatch(/\/solar-field\/base\.webp$/);
  images[2].gate.reject(new Error("bad base"));
  await Promise.resolve();
  paint(0, view(1));
  expect(images).toHaveLength(3);
  expect(small.replaceWith).not.toHaveBeenCalled();
  expect(small.hidden).toBe(false);
  paint.hide?.();
  paint(0, view(0.5));
  images[3].gate.resolve();
  await Promise.resolve();
  expect(small.replaceWith).toHaveBeenCalledExactlyOnceWith(images[3]);
});

async function failedBase() {
  vi.useFakeTimers();
  const { images, lifetime, ready } = open(0.25);
  images[0].gate.resolve();
  const paint = await ready;
  paint(0, view(1));
  images[1].gate.reject(new Error("base request interrupted"));
  await Promise.resolve();
  return { images, lifetime, paint };
}

test("a paused view can recover once without any camera updates", async () => {
  const { images, paint } = await failedBase();
  await vi.advanceTimersByTimeAsync(29_999);
  expect(images).toHaveLength(2);
  await vi.advanceTimersByTimeAsync(1);
  expect(images[2].src).toBe(images[1].src);
  images[2].gate.reject(new Error("still unavailable"));
  await Promise.resolve();
  window.dispatchEvent(new Event("online"));
  paint(0, view(1));
  await vi.advanceTimersByTimeAsync(60_000);
  expect(images).toHaveLength(3);
  expect(images[0].replaceWith).not.toHaveBeenCalled();
});

test.each([500, 35_000])(
  "connection restored after %s ms retries a failed base only once",
  async (delay) => {
    const { images } = await failedBase();
    vi.stubGlobal("navigator", { onLine: false });
    await vi.advanceTimersByTimeAsync(delay);
    expect(images).toHaveLength(2);
    vi.stubGlobal("navigator", { onLine: true });
    window.dispatchEvent(new Event("online"));
    images[2].gate.resolve();
    await Promise.resolve();
    expect(images[0].replaceWith).toHaveBeenCalledExactlyOnceWith(images[2]);
    window.dispatchEvent(new Event("online"));
    await vi.advanceTimersByTimeAsync(60_000);
    expect(images).toHaveLength(3);
  },
);

test.each(["hide", "abort", "zoom out"])(
  "%s cancels both ways of recovering a failed base",
  async (action) => {
    const { images, lifetime, paint } = await failedBase();
    if (action === "hide") paint.hide?.();
    if (action === "abort") lifetime.abort();
    if (action === "zoom out") paint(0, view(0.25));
    expect(vi.getTimerCount()).toBe(0);
    window.dispatchEvent(new Event("online"));
    expect(images).toHaveLength(2);
  },
);

test("hidden and aborted visits ignore late decodes and start no fallback", async () => {
  const { images, lifetime, ready } = open(0.25);
  const [small] = images;
  small.gate.resolve();
  const paint = await ready;
  paint(0, view(1));
  paint.hide?.();
  paint(0, view(0.5));
  images[1].gate.resolve();
  lifetime.abort();
  images[2].gate.reject(new Error("cancelled"));
  await Promise.resolve();
  paint(0, view(4));
  expect(images).toHaveLength(3);
  expect(small.replaceWith).not.toHaveBeenCalled();
  for (const image of images.slice(1)) expect(image.removeAttribute).toHaveBeenCalledWith("src");
});
