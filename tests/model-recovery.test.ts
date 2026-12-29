import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { fetchMapAsset } from "../src/lib/map-asset";
import { loadMapTexture } from "../src/lib/map-texture";
import { detailCodes, modelPainter } from "../src/lib/model-art";

vi.mock("../src/lib/map-asset", () => ({ fetchMapAsset: vi.fn() }));
vi.mock("../src/lib/map-texture", () => ({ loadMapTexture: vi.fn() }));

const image = { width: 256, height: 128 } as HTMLCanvasElement;
const unavailable = new Error("Offline");

beforeEach(() => {
  vi.useFakeTimers();
  vi.stubGlobal("window", new EventTarget());
  vi.stubGlobal("document", Object.assign(new EventTarget(), { hidden: false }));
  vi.stubGlobal("navigator", { onLine: true });
  vi.mocked(loadMapTexture).mockResolvedValue(image);
  vi.mocked(fetchMapAsset).mockImplementation(async () => new Response(new Uint8Array([255, 255])));
});

afterEach(() => {
  vi.resetAllMocks();
  vi.unstubAllGlobals();
  vi.useRealTimers();
});

function actor(path: string) {
  const drawImage = vi.fn();
  const context = { drawImage, clearRect: vi.fn() };
  const canvas = {
    getContext: () => context,
    isConnected: true,
    hidden: false,
    style: {},
  } as unknown as HTMLCanvasElement;
  const base = vi.fn();
  const paint = modelPainter(canvas, 64, 2, base, (frame) => ({ path, columns: 4, column: frame }));
  return { canvas, base, drawImage, paint };
}

test("a missed index retries once on a paused view and retains the foreground cut", async () => {
  vi.mocked(fetchMapAsset).mockResolvedValueOnce(new Response(null, { status: 503 }));
  const controller = new AbortController();
  const received: number[] = [];
  const code = detailCodes("models/frames.bin", controller.signal, () => {
    const value = code(0);
    if (value) received.push(value);
  });
  expect(code(0)).toBe(0);
  await vi.advanceTimersByTimeAsync(29_999);
  expect(fetchMapAsset).toHaveBeenCalledOnce();
  await vi.advanceTimersByTimeAsync(1);
  expect(received).toEqual([-1]);
  expect(fetchMapAsset).toHaveBeenCalledTimes(2);
});

test("sharing a failed page survives an early pan without polling the two canvases", async () => {
  vi.mocked(loadMapTexture).mockRejectedValueOnce(unavailable);
  const left = actor("terrace.webp");
  const right = actor("terrace.webp");
  left.paint(2, 8);
  await vi.advanceTimersByTimeAsync(5_000);
  left.paint(2, 8);
  right.paint(3, 8);
  await vi.advanceTimersByTimeAsync(24_999);
  expect(loadMapTexture).toHaveBeenCalledOnce();
  expect(left.base).toHaveBeenCalledOnce();
  expect(right.base).toHaveBeenCalledOnce();
  await vi.advanceTimersByTimeAsync(1);
  expect(loadMapTexture).toHaveBeenCalledTimes(2);
  for (let tick = 0; tick < 100; tick++) {
    left.paint(2, 8);
    right.paint(3, 8);
  }
  expect(left.drawImage).toHaveBeenCalledOnce();
  expect(right.drawImage).toHaveBeenCalledOnce();
  expect(left.base).toHaveBeenCalledOnce();
  expect(right.base).toHaveBeenCalledOnce();
});

test("an offline tab waits for both connectivity and visibility before recovering", async () => {
  vi.mocked(loadMapTexture).mockRejectedValueOnce(unavailable);
  const { paint, drawImage } = actor("courtyard.webp");
  paint(1, 8);
  Object.assign(navigator, { onLine: false });
  await vi.advanceTimersByTimeAsync(31_000);
  expect(loadMapTexture).toHaveBeenCalledOnce();
  Object.assign(document, { hidden: true });
  Object.assign(navigator, { onLine: true });
  window.dispatchEvent(new Event("online"));
  await vi.advanceTimersByTimeAsync(0);
  expect(loadMapTexture).toHaveBeenCalledOnce();
  Object.assign(document, { hidden: false });
  document.dispatchEvent(new Event("visibilitychange"));
  await vi.advanceTimersByTimeAsync(0);
  expect(drawImage).toHaveBeenCalledOnce();
  expect(loadMapTexture).toHaveBeenCalledTimes(2);
});

test("a moving actor waits once per page and resumes with its latest pose", async () => {
  vi.mocked(loadMapTexture).mockRejectedValueOnce(unavailable);
  const transitions = vi.spyOn(window, "addEventListener");
  const { paint, drawImage } = actor("heading.webp");
  for (let frame = 0; frame < 100; frame++) {
    paint(frame % 4, 8);
    await vi.advanceTimersByTimeAsync(50);
  }
  expect(transitions.mock.calls.filter(([name]) => name === "online")).toHaveLength(1);
  await vi.advanceTimersByTimeAsync(25_000);
  expect(loadMapTexture).toHaveBeenCalledTimes(2);
  expect(drawImage).toHaveBeenCalledOnce();
  expect(drawImage.mock.calls[0][1]).toBe(192);
});

test("a failure arriving after a scene leaves waits for the next visit", async () => {
  const lost = Promise.withResolvers<Response>();
  vi.mocked(fetchMapAsset).mockReturnValueOnce(lost.promise);
  const refresh = vi.fn();
  const code = detailCodes("models/frames.bin", new AbortController().signal, refresh);
  code(0);
  code.hide();
  lost.reject(unavailable);
  await vi.advanceTimersByTimeAsync(60_000);
  expect(refresh).not.toHaveBeenCalled();
  expect(vi.getTimerCount()).toBe(0);
  code(0);
  await vi.advanceTimersByTimeAsync(0);
  expect(refresh).toHaveBeenCalledOnce();
  expect(code(0)).toBe(-1);
});

test("a late retry paints only the new pose and skips the released actor", async () => {
  const page = Promise.withResolvers<HTMLCanvasElement>();
  vi.mocked(loadMapTexture).mockRejectedValueOnce(unavailable).mockReturnValueOnce(page.promise);
  const parked = actor("late.webp");
  const moving = actor("late.webp");
  parked.paint(1, 8);
  moving.paint(2, 8);
  await vi.advanceTimersByTimeAsync(30_000);
  parked.paint.release();
  moving.paint(3, 8);
  page.resolve(image);
  await vi.advanceTimersByTimeAsync(0);
  expect(loadMapTexture).toHaveBeenCalledTimes(2);
  expect(parked.drawImage).not.toHaveBeenCalled();
  expect(moving.drawImage).toHaveBeenCalledOnce();
  expect(moving.drawImage.mock.calls[0][1]).toBe(192);
});

test("a reconnect advances both retries without leaving a second request scheduled", async () => {
  vi.mocked(fetchMapAsset).mockRejectedValueOnce(unavailable);
  vi.mocked(loadMapTexture).mockRejectedValueOnce(unavailable);
  const { paint, drawImage } = actor("parking.webp");
  const code = detailCodes("models/frames.bin", new AbortController().signal, () => {
    code(0);
  });
  code(0);
  paint(0, 8);
  await vi.advanceTimersByTimeAsync(3_000);
  window.dispatchEvent(new Event("online"));
  await vi.advanceTimersByTimeAsync(0);
  expect(drawImage).toHaveBeenCalledOnce();
  expect(code(0)).toBe(-1);
  await vi.advanceTimersByTimeAsync(90_000);
  expect(loadMapTexture).toHaveBeenCalledTimes(2);
  expect(fetchMapAsset).toHaveBeenCalledTimes(2);
});

test("leaving or zooming out cancels recovery without replacing the base art", async () => {
  vi.mocked(fetchMapAsset).mockRejectedValue(unavailable);
  vi.mocked(loadMapTexture).mockRejectedValue(unavailable);
  const controller = new AbortController();
  const refresh = vi.fn();
  const code = detailCodes("models/frames.bin", controller.signal, refresh);
  const parked = actor("garden.webp");
  const moving = actor("garden.webp");
  code(0);
  parked.paint(1, 8);
  moving.paint(2, 8);
  await vi.advanceTimersByTimeAsync(500);
  parked.paint.release();
  moving.paint(2, 2);
  controller.abort();
  expect(vi.getTimerCount()).toBe(0);
  window.dispatchEvent(new Event("online"));
  await vi.advanceTimersByTimeAsync(60_000);
  expect(loadMapTexture).toHaveBeenCalledOnce();
  expect(fetchMapAsset).toHaveBeenCalledOnce();
  expect(refresh).not.toHaveBeenCalled();
  expect(vi.getTimerCount()).toBe(0);
});

test("permanent errors leave the paused fallback in place after one attempt", async () => {
  vi.mocked(fetchMapAsset).mockRejectedValue(unavailable);
  vi.mocked(loadMapTexture).mockRejectedValue(unavailable);
  const code = detailCodes("models/frames.bin", new AbortController().signal, () => {
    code(0);
  });
  const { paint, drawImage, canvas } = actor("missing.webp");
  code(0);
  paint(1, 8);
  await vi.advanceTimersByTimeAsync(600_000);
  expect(loadMapTexture).toHaveBeenCalledTimes(2);
  expect(fetchMapAsset).toHaveBeenCalledTimes(2);
  expect(drawImage).not.toHaveBeenCalled();
  expect(canvas.width).toBe(64);
  expect(vi.getTimerCount()).toBe(0);
});

test("neighbours that missed the same page at different times reconnect together", async () => {
  vi.mocked(loadMapTexture).mockRejectedValueOnce(unavailable).mockRejectedValueOnce(unavailable);
  const first = actor("roadside.webp");
  const second = actor("roadside.webp");
  first.paint(1, 8);
  await vi.advanceTimersByTimeAsync(500);
  Object.assign(navigator, { onLine: false });
  await vi.advanceTimersByTimeAsync(30_000);
  second.paint(2, 8);
  await vi.advanceTimersByTimeAsync(0);
  expect(loadMapTexture).toHaveBeenCalledTimes(2);
  Object.assign(navigator, { onLine: true });
  window.dispatchEvent(new Event("online"));
  await vi.advanceTimersByTimeAsync(0);
  expect(loadMapTexture).toHaveBeenCalledTimes(3);
  expect(first.drawImage).toHaveBeenCalledOnce();
  expect(second.drawImage).toHaveBeenCalledOnce();
});

test("reconnection wakes a paused scene even after the timed attempt was lost", async () => {
  vi.mocked(fetchMapAsset).mockRejectedValueOnce(unavailable).mockRejectedValueOnce(unavailable);
  vi.mocked(loadMapTexture).mockRejectedValueOnce(unavailable).mockRejectedValueOnce(unavailable);
  const { paint, drawImage } = actor("waiting.webp");
  const code = detailCodes("models/frames.bin", new AbortController().signal, () => {
    code(0);
  });
  paint(1, 8);
  code(0);
  await vi.advanceTimersByTimeAsync(120_000);
  expect(vi.getTimerCount()).toBe(0);
  expect(drawImage).not.toHaveBeenCalled();
  window.dispatchEvent(new Event("online"));
  await vi.advanceTimersByTimeAsync(0);
  expect(drawImage).toHaveBeenCalledOnce();
  expect(code(0)).toBe(-1);
  expect(loadMapTexture).toHaveBeenCalledTimes(3);
  expect(fetchMapAsset).toHaveBeenCalledTimes(3);
});

test("a wide view does not spend the retry for the next close-up", async () => {
  vi.mocked(fetchMapAsset).mockRejectedValueOnce(unavailable).mockRejectedValueOnce(unavailable);
  let close = false;
  const code = detailCodes("models/frames.bin", new AbortController().signal, () => {
    if (close) code(0);
  });
  code(0);
  await vi.advanceTimersByTimeAsync(35_000);
  expect(fetchMapAsset).toHaveBeenCalledOnce();
  close = true;
  code(0);
  await vi.advanceTimersByTimeAsync(30_000);
  expect(fetchMapAsset).toHaveBeenCalledTimes(3);
  expect(code(0)).toBe(-1);
});
