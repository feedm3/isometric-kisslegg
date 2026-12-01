import { devices, expect, test } from "@playwright/test";
import atlas from "../../src/data/atlas.json";

test("a moving car disappears behind a building and emerges underneath a tree crown", async ({
  page,
}, info) => {
  const epoch = new Date("2026-01-01T10:00:00Z");
  await page.clock.install({ time: epoch });
  await page.clock.pauseAt(new Date(epoch.getTime() + 1000));
  await page.goto("/#ochsen");
  await expect(page.locator("canvas.vehicle").first()).toBeAttached();
  const examples = atlas.traffic.examples;
  const cases = ["building-hidden", "building-partial", "tree-partial"] as const;
  const found = new Set<string>();
  // Follow the first car using real timer ticks, matched by its map-pixel position.
  // Read only the sprite canvas, so the test is independent of page fonts and DPR.
  for (let tick = 0; tick < 650 && found.size < cases.length; tick++) {
    await page.clock.runFor(41);
    const actual = await page
      .locator("canvas.vehicle")
      .first()
      .evaluate((node, [jx, jy]) => {
        const canvas = node as HTMLCanvasElement;
        const view = document.querySelector(".map-canvas")?.getBoundingClientRect();
        if (!view) throw Error("Map missing");
        const r = canvas.getBoundingClientRect();
        const data = canvas.getContext("2d")?.getImageData(0, 0, canvas.width, canvas.height).data;
        if (!data) throw Error("No car sprite");
        let opaque = 0;
        let left = canvas.width,
          top = canvas.height,
          right = 0,
          bottom = 0;
        for (let i = 0; i < data.length / 4; i++) {
          if (!data[i * 4 + 3]) continue;
          opaque++;
          const x = i % canvas.width,
            y = Math.floor(i / canvas.width);
          left = Math.min(left, x);
          top = Math.min(top, y);
          right = Math.max(right, x + 1);
          bottom = Math.max(bottom, y + 1);
        }
        return {
          x: r.x + r.width / 2 - view.x - view.width / 2 + jx,
          y: r.y + r.height / 2 - view.y - view.height / 2 + jy,
          opaque,
          box: [left, top, right, bottom],
        };
      }, atlas.points.ochsen);
    for (const key of cases) {
      const [, , x, y, expected] = examples[key];
      if (
        !found.has(key) &&
        Math.abs(actual.x - x) < 1.1 &&
        Math.abs(actual.y - y) < 1.1 &&
        actual.opaque === expected
      ) {
        // Native sample extents of the surveyed witnesses within the uncropped cell.
        if (key === "building-partial") expect(actual.box).toEqual([20, 5, 34, 16]);
        if (key === "tree-partial") expect(actual.box).toEqual([1, 6, 35, 24]);
        found.add(key);
        await page.screenshot({ path: info.outputPath(`${key}.png`) });
      }
    }
  }
  expect([...found].sort()).toEqual([...cases].sort());
});

for (const profile of ["desktop", "phone", "phone opening drag"]) {
  const mobile = profile !== "desktop";
  const opening = profile === "phone opening drag";
  test.describe(profile, () => {
    const { viewport, deviceScaleFactor, isMobile, hasTouch, userAgent } = devices["Pixel 7"];
    test.use(mobile ? { viewport, deviceScaleFactor, isMobile, hasTouch, userAgent } : {});
    test("profile cars and pedestrians under fourfold CPU throttling", async ({ page }, info) => {
      const session = await page.context().newCDPSession(page);
      await session.send("Emulation.setCPUThrottlingRate", { rate: 4 });
      await page.goto(opening ? "/" : "/#schlossgarten-ochsen");
      if (mobile && !opening)
        await page.getByRole("button", { name: "Ortsverzeichnis schließen" }).click();
      await expect(page.locator("canvas.walker")).toHaveCount(15);
      await expect(page.locator("canvas.vehicle")).toHaveCount(45);
      await page.waitForLoadState("networkidle");
      await session.send("Performance.enable");
      const metric = async () =>
        Object.fromEntries(
          (await session.send("Performance.getMetrics")).metrics.map((m) => [m.name, m.value]),
        );
      const before = await metric();
      const measuring = page.evaluate(async (dragging) => {
        const deltas: number[] = [];
        const nodes = [...document.querySelectorAll<HTMLCanvasElement>(".vehicle,.walker")];
        const positions = nodes.map((node) => node.style.transform);
        let carUpdates = 0,
          walkerUpdates = 0;
        let released = false;
        if (dragging) {
          await new Promise<Event>((resolve) =>
            window.addEventListener("touchstart", resolve, { once: true, capture: true }),
          );
          window.addEventListener(
            "touchend",
            () => {
              released = true;
            },
            { once: true, capture: true },
          );
        }
        const start = performance.now();
        let last = start;
        await new Promise<void>((resolve) => {
          function frame(t: number) {
            if (t > last) deltas.push(t - last);
            let carMoved = false,
              walkerMoved = false;
            for (const [i, node] of nodes.entries()) {
              if (node.hidden || node.style.transform === positions[i]) continue;
              positions[i] = node.style.transform;
              if (node.classList.contains("walker")) walkerMoved = true;
              else carMoved = true;
            }
            carUpdates += Number(carMoved);
            walkerUpdates += Number(walkerMoved);
            last = t;
            if (dragging ? released : t - start >= 5000) resolve();
            else requestAnimationFrame(frame);
          }
          requestAnimationFrame(frame);
        });
        deltas.sort((a, b) => a - b);
        return {
          durationMs: last - start,
          p95FrameMs: deltas[Math.floor(deltas.length * 0.95)],
          frames: deltas.length,
          carUpdates,
          walkerUpdates,
          width: innerWidth,
          height: innerHeight,
          dpr: devicePixelRatio,
        };
      }, opening);
      if (opening) {
        const town = page.locator('img[src="/map/overview.webp"]');
        const left = () => town.evaluate((image) => image.getBoundingClientRect().left);
        const start = await left();
        await session.send("Input.dispatchTouchEvent", {
          type: "touchStart",
          touchPoints: [{ x: 70, y: 380 }],
        });
        try {
          for (let x = 76; x <= 340; x += 6) {
            await session.send("Input.dispatchTouchEvent", {
              type: "touchMove",
              touchPoints: [{ x, y: 380 }],
            });
            await page.evaluate(() => new Promise(requestAnimationFrame));
          }
          await expect.poll(left).toBeGreaterThan(start + 240);
        } finally {
          await session.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });
        }
      }
      const measurement = await measuring;
      const after = await metric();
      const result = {
        ...measurement,
        cpuThrottle: 4,
        mainThreadMs: (after.TaskDuration - before.TaskDuration) * 1000,
        jsMs: (after.ScriptDuration - before.ScriptDuration) * 1000,
        heapMiB: after.JSHeapUsedSize / (1024 * 1024),
      };
      await info.attach("performance", {
        body: JSON.stringify(result, null, 2),
        contentType: "application/json",
      });
      console.log("Street life performance", JSON.stringify(result));
      const seconds = result.durationMs / 1000;
      expect(result.carUpdates / seconds).toBeGreaterThan(15);
      expect(result.walkerUpdates / seconds).toBeGreaterThan(6);
      expect(result.p95FrameMs).toBeLessThan(42);
      expect(result.mainThreadMs / result.durationMs).toBeLessThan(0.45);
    });
  });
}

test("cars stay registered to the map throughout animated zooms", async ({ page }) => {
  await page.goto("/#palace");
  const cars = page.locator("canvas.vehicle");
  await expect(cars.first()).toBeAttached();
  await page.getByRole("switch", { name: "Leben auf der Karte" }).click();
  const samples = await page.evaluate(async () => {
    const overview = document.querySelector<HTMLImageElement>('img[src="/map/overview.webp"]');
    const car = document.querySelector<HTMLCanvasElement>("canvas.vehicle");
    const button = document.querySelector<HTMLButtonElement>('[aria-label="Verkleinern"]');
    if (!overview || !car || !button) throw Error("Map missing");
    const outside = [...document.querySelectorAll<HTMLCanvasElement>("canvas.vehicle[hidden]")];
    const frames: { x: number; y: number; visible: boolean; width: number; revealed: boolean }[] =
      [];
    function capture() {
      if (!overview || !car) throw Error("Missing layer");
      const tile = overview.getBoundingClientRect(),
        r = car.getBoundingClientRect();
      frames.push({
        x: (r.x + r.width / 2 - tile.x) / tile.width,
        y: (r.y + r.height / 2 - tile.y) / tile.height,
        visible: !car.hidden && getComputedStyle(car).visibility === "visible",
        revealed: outside.some((node) => !node.hidden),
        width: tile.width,
      });
    }
    capture();
    button.click();
    const start = performance.now();
    while (performance.now() - start < 420) {
      await new Promise(requestAnimationFrame);
      capture();
    }
    return frames;
  });
  const first = samples[0],
    last = samples[samples.length - 1];
  expect(last.width).toBeLessThan(first.width * 0.8);
  expect(
    samples.some((f) => f.width < first.width - 3 && f.width > last.width + 3 && f.revealed),
  ).toBe(true);
  for (const f of samples) {
    expect(f.visible).toBe(true);
    expect(Math.abs(f.x - first.x)).toBeLessThan(0.002);
    expect(Math.abs(f.y - first.y)).toBeLessThan(0.002);
  }
  await page.getByRole("button", { name: "Ganze Region zeigen" }).click();
  await expect(page.locator(".leaflet-traffic-pane")).toHaveCSS("visibility", "hidden");
});

test("the three bike riders stay separated for a full lap", async ({ page }) => {
  const epoch = new Date("2026-01-01T10:00:00Z");
  await page.clock.install({ time: epoch });
  await page.clock.pauseAt(new Date(epoch.getTime() + 1000));
  await page.goto("/#bikepark");
  const riders = page.locator(".bike-rider");
  await expect(riders).toHaveCount(3);
  let min = Infinity;
  for (let second = 0; second < 46; second++) {
    await page.clock.runFor(1000);
    const closest = await riders.evaluateAll((nodes) => {
      const poses = nodes.map((n) => new DOMMatrix(getComputedStyle(n).transform));
      return Math.min(
        ...poses.flatMap((p, i) => poses.slice(i + 1).map((q) => Math.hypot(p.e - q.e, p.f - q.f))),
      );
    });
    min = Math.min(min, closest);
  }
  expect(min).toBeGreaterThan(16);
});

test("pedestrians stay still with reduced motion and turn back at the end of the pavement", async ({
  page,
}, info) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  const epoch = new Date("2026-01-01T10:00:00Z");
  await page.clock.install({ time: epoch });
  await page.clock.pauseAt(new Date(epoch.getTime() + 1000));
  await page.goto("/#ochsen");
  const walker = page.locator('.walker[data-route="herrenstrasse-east"]');
  await expect(walker).toBeInViewport();
  const sample = () =>
    walker.evaluate((canvas: HTMLCanvasElement) => {
      const ctx = canvas.getContext("2d");
      if (!ctx) throw Error("Missing pedestrian canvas");
      const { data } = ctx.getImageData(0, 0, canvas.width, canvas.height);
      const pixels = data.filter((a, i) => i % 4 === 3 && a === 255).length;
      return { x: new DOMMatrix(canvas.style.transform).e, pixels };
    });
  const start = await sample();
  expect(start.pixels).toBeGreaterThan(40);
  await page.clock.runFor(2500);
  expect(await sample()).toEqual(start);
  await page.getByRole("switch", { name: "Leben auf der Karte" }).click();
  const xs: number[] = [];
  const counts: number[] = [];
  for (let second = 0; second < 90; second++) {
    await page.clock.runFor(1000);
    const { x, pixels } = await sample();
    xs.push(x);
    counts.push(pixels);
  }
  expect(Math.max(...counts)).toBeGreaterThan(85);
  expect(Math.min(...counts)).toBe(0);
  expect(counts.some((pixels) => pixels > 5 && pixels < 65)).toBe(true);
  // This eastbound pavement progresses monotonically in native x. Observe a
  // continuous outward and return trip without relying on hitting the same pose twice.
  const turn = xs.indexOf(Math.max(...xs));
  expect(xs[turn] - start.x).toBeGreaterThan(80);
  expect(Math.min(...xs.slice(turn)) - xs[turn]).toBeLessThan(-80);
  expect(Math.max(...xs.slice(1).map((x, i) => Math.abs(x - xs[i])))).toBeLessThan(8);
  await page.screenshot({ path: info.outputPath("street-life.png") });
});

test("a paused walker enters view during a long drag before release", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/#ochsen");
  await page.getByRole("button", { name: "Ortsverzeichnis schließen" }).click();
  const walker = page.locator('.walker[data-route="kirchplatz-path"]');
  await expect(walker).toHaveCount(1);
  await expect(walker).toBeHidden();
  await page.mouse.move(28, 360);
  await page.mouse.down();
  try {
    await page.mouse.move(350, 360, { steps: 16 });
    await expect(walker).toBeInViewport();
    const painted = await walker.evaluate((c: HTMLCanvasElement) =>
      c
        .getContext("2d")
        ?.getImageData(0, 0, c.width, c.height)
        .data.some((v, i) => i % 4 === 3 && v === 255),
    );
    expect(painted).toBe(true);
  } finally {
    await page.mouse.up();
  }
});
