import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { residentDrive } from "../src/lib/resident-drives";
import type { StreetScene } from "../src/lib/street-sprites";

const { load, checkMapRelease } = vi.hoisted(() => ({
  load: vi.fn<(slot: HTMLElement, signal: AbortSignal) => Promise<StreetScene>>(),
  checkMapRelease: vi.fn(),
}));
vi.mock("../src/lib/lazy-loop", () => ({ lazyLoop: () => load }));
vi.mock("../src/lib/map-release", () => ({ checkMapRelease }));

const near = { left: -1000, top: 900, right: 1000, bottom: 2000 };
const far = { left: -200, top: -200, right: -100, bottom: -100 };
const open = residentDrive("grosse-landpartie");

function fixture(carAvailable = true) {
  const car = { dataset: {}, removeAttribute: vi.fn(), setAttribute: vi.fn() };
  const slot = { dataset: {}, querySelector: () => (carAvailable ? car : null) };
  vi.stubGlobal("document", { createElement: () => slot });
  const container = { append: vi.fn() };
  const controller = new AbortController();
  const report = vi.fn();
  const refresh = vi.fn();
  const start = () => open(container as unknown as HTMLElement, controller.signal, refresh, report);
  return { start, controller, report, refresh, container };
}

describe("resident car asset loading", () => {
  beforeEach(() => {
    vi.useFakeTimers();
    load.mockReset();
    checkMapRelease.mockClear();
  });
  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });

  it("keeps the original retry deadline across rapid pans, then draws the recovered car", async () => {
    const { start, report, refresh, container } = fixture();
    const paint = vi.fn<StreetScene>();
    load.mockRejectedValueOnce(new Error("offline")).mockResolvedValueOnce(paint);
    const draw = await start();
    refresh.mockImplementation(() => draw(0, near));
    draw(0, near);
    await vi.advanceTimersByTimeAsync(10000);
    draw(0, far);
    draw(0, near);
    draw.hide?.();
    draw(0, near);
    await vi.advanceTimersByTimeAsync(19999);
    expect(load).toHaveBeenCalledTimes(1);
    expect(report.mock.calls).toEqual([[true]]);
    await vi.advanceTimersByTimeAsync(1);
    expect(load).toHaveBeenCalledTimes(2);
    expect(container.append).toHaveBeenCalledTimes(1);
    expect(paint).toHaveBeenCalledWith(0, near);
    expect(report.mock.calls).toEqual([[true], [false]]);
  });

  it("waits for the next visit when the retry deadline expires outside the viewport", async () => {
    const { start, refresh } = fixture();
    load.mockRejectedValueOnce(new Error("offline")).mockResolvedValueOnce(vi.fn<StreetScene>());
    const draw = await start();
    draw(0, near);
    await vi.advanceTimersByTimeAsync(0);
    draw(0, far);
    await vi.advanceTimersByTimeAsync(60000);
    expect(refresh).not.toHaveBeenCalled();
    expect(load).toHaveBeenCalledTimes(1);
    draw(60, near);
    expect(load).toHaveBeenCalledTimes(2);
  });

  it("disposes a mismatched sprite book and reports it once for this atlas session", async () => {
    const { start, container, report, refresh } = fixture(false);
    const dispose = vi.fn();
    load.mockImplementation(async (_slot, signal) => {
      signal.addEventListener("abort", dispose, { once: true });
      return vi.fn<StreetScene>();
    });
    const draw = await start();
    draw(0, near);
    await vi.advanceTimersByTimeAsync(0);
    expect(dispose).toHaveBeenCalledOnce();
    expect(container.append).not.toHaveBeenCalled();
    draw.hide?.();
    draw(0, near);
    await vi.advanceTimersByTimeAsync(90000);
    draw(90, near);
    expect(load).toHaveBeenCalledOnce();
    expect(report.mock.calls).toEqual([[true]]);
    expect(checkMapRelease).toHaveBeenCalledOnce();
    expect(refresh).not.toHaveBeenCalled();
  });

  it("clears a pending retry on teardown", async () => {
    const { start, controller, refresh, report } = fixture();
    load.mockRejectedValue(new Error("offline"));
    const draw = await start();
    draw(0, near);
    await vi.advanceTimersByTimeAsync(0);
    controller.abort();
    await vi.advanceTimersByTimeAsync(60000);
    draw(60, near);
    expect(load).toHaveBeenCalledOnce();
    expect(refresh).not.toHaveBeenCalled();
    expect(report.mock.calls).toEqual([[true], [false]]);
  });

  it("ignores setup and unfinished loads after the parent aborts", async () => {
    const { start, controller, refresh, container } = fixture();
    const pending = Promise.withResolvers<StreetScene>();
    load.mockReturnValue(pending.promise);
    const draw = await start();
    draw(0, near);
    controller.abort();
    expect(load.mock.calls[0][1].aborted).toBe(true);
    pending.resolve(vi.fn<StreetScene>());
    await vi.advanceTimersByTimeAsync(0);
    await expect(start()).rejects.toMatchObject({ name: "AbortError" });
    expect(load).toHaveBeenCalledOnce();
    expect(container.append).not.toHaveBeenCalled();
    expect(refresh).not.toHaveBeenCalled();
  });
});
