import { expect, test } from "@playwright/test";

test("the three formations call at separate platforms and respect the map motion switch", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  const downloads: string[] = [];
  page.on("request", (r) => {
    if (r.url().includes("/map/station/")) downloads.push(r.url());
  });
  await page.goto("/");
  await page.waitForLoadState("networkidle");
  expect(downloads).toEqual([]);
  await page.evaluate(() => {
    location.hash = "bahnhof";
  });
  const carriages = page.locator("canvas.train-car");
  await expect(carriages).toHaveCount(9);
  const positions = () =>
    carriages.evaluateAll((nodes) => nodes.map((n) => (n as HTMLElement).style.transform));
  const initially = await positions();
  await page.waitForTimeout(150);
  expect(await positions()).toEqual(initially);
  const motion = page.getByRole("switch", { name: "Leben auf der Karte" });
  await page.clock.install();
  await motion.click();
  await page.clock.runFor(9500);
  const stopped = await positions();
  expect(stopped.slice(0, 4)).toEqual(initially.slice(0, 4));
  expect(stopped.slice(4, 6)).not.toEqual(initially.slice(4, 6));
  expect(stopped.slice(6)).not.toEqual(initially.slice(6));
  await page.clock.runFor(900);
  expect(await positions()).toEqual(stopped);
  // The mapped stop nodes projected independently with the surveyed platform height.
  const stops = { ice: [1034, -80], bodo: [1027, -90], arverio: [1007, -116] };
  for (const [id, stop] of Object.entries(stops)) {
    const cars = page.locator(`canvas.train-car[data-route="${id}"]`);
    await expect(cars.first()).toBeInViewport();
    const centre = await cars.evaluateAll((nodes) => {
      const centre = [0, 0];
      for (const n of nodes) {
        const c = n as HTMLCanvasElement;
        const transform = new DOMMatrix(getComputedStyle(c).transform);
        centre[0] += (transform.e + c.offsetWidth / 2) / nodes.length;
        centre[1] += (transform.f + c.offsetHeight / 2) / nodes.length;
      }
      return centre;
    });
    expect(Math.hypot(centre[0] - stop[0], centre[1] - stop[1])).toBeLessThan(2);
    expect(
      await cars.evaluateAll((nodes) =>
        nodes.every((n) => {
          const c = n as HTMLCanvasElement;
          return c
            .getContext("2d")
            ?.getImageData(0, 0, c.width, c.height)
            .data.some((v, i) => i % 4 === 3 && v > 0);
        }),
      ),
    ).toBe(true);
  }
  // This part of the second intermediate ICE coach is behind the station
  // roof. Its windows remain visible on either side of the foreground edge.
  const behindRoof = await carriages.nth(2).evaluate((n) => {
    const c = n as HTMLCanvasElement;
    const pose = new DOMMatrix(getComputedStyle(c).transform);
    const ctx = c.getContext("2d");
    if (!ctx) throw Error("Missing train canvas");
    const alpha = ctx.getImageData(0, 0, c.width, c.height).data;
    const x = Math.floor(((1046.5 - pose.e) * c.width) / c.offsetWidth);
    const y = Math.floor(((-89.25 - pose.f) * c.height) / c.offsetHeight);
    return {
      roof: alpha[(y * c.width + x) * 4 + 3],
      painted: alpha.filter((a, i) => i % 4 === 3 && a > 0).length,
    };
  });
  expect(behindRoof.roof).toBe(0);
  expect(behindRoof.painted).toBeGreaterThan(300);
  expect(behindRoof.painted).toBeLessThan(1600);
  await page.locator(".map-canvas").screenshot({ path: ".cache/station-platforms.png" });
  // The near train starts moving while the middle formation is still at rest.
  // At this instant their silhouettes overlap and centre-y sorting is wrong.
  await page.clock.runFor(4700);
  const overlap = await page.evaluate(() => {
    const cars = (id: string) =>
      Array.from(
        document.querySelectorAll<HTMLCanvasElement>(`.train-car[data-route="${id}"]`),
      ).map((car) => {
        car.style.pointerEvents = "auto";
        const rect = car.getBoundingClientRect();
        const pixels = car.getContext("2d")?.getImageData(0, 0, car.width, car.height).data;
        return {
          car,
          rect,
          opaque(x: number, y: number) {
            if (!pixels) return false;
            const col = Math.floor(((x - rect.left) * car.width) / rect.width);
            const row = Math.floor(((y - rect.top) * car.height) / rect.height);
            return (pixels[4 * (row * car.width + col) + 3] ?? 0) > 0;
          },
        };
      });
    let overlaps = 0,
      wrong = 0;
    for (const near of cars("ice"))
      for (const far of cars("bodo")) {
        const l = Math.ceil(Math.max(near.rect.left, far.rect.left)),
          r = Math.min(near.rect.right, far.rect.right);
        const t = Math.ceil(Math.max(near.rect.top, far.rect.top)),
          b = Math.min(near.rect.bottom, far.rect.bottom);
        for (let y = t; y < b; y += 2)
          for (let x = l; x < r; x += 2)
            if (near.opaque(x, y) && far.opaque(x, y)) {
              overlaps++;
              const stack = document.elementsFromPoint(x, y);
              if (stack.indexOf(near.car) < 0 || stack.indexOf(near.car) > stack.indexOf(far.car))
                wrong++;
            }
      }
    for (const canvas of document.querySelectorAll<HTMLCanvasElement>(".train-car"))
      canvas.style.removeProperty("pointer-events");
    return { overlaps, wrong };
  });
  expect(overlap.overlaps).toBeGreaterThan(0);
  expect(overlap.wrong).toBe(0);
  await page.clock.runFor(9300);
  const departing = await positions();
  for (const i of [1, 5, 8]) expect(departing[i]).not.toBe(stopped[i]);
  await motion.click();
  const paused = await positions();
  await page.clock.runFor(1000);
  expect(await positions()).toEqual(paused);
  await page.getByRole("button", { name: "Ganze Region zeigen" }).click();
  await expect(carriages.first()).toBeHidden();
});

test("station animation stays inside the frame budget with throttled CPU", async ({ page }) => {
  const cdp = await page.context().newCDPSession(page);
  await cdp.send("Emulation.setCPUThrottlingRate", { rate: 4 });
  await page.goto("/#bahnhof");
  await expect(page.locator("canvas.train-car")).toHaveCount(9);
  await page.waitForLoadState("networkidle");
  await cdp.send("Performance.enable");
  const taskMs = async () =>
    1000 *
    ((await cdp.send("Performance.getMetrics")).metrics.find((m) => m.name === "TaskDuration")
      ?.value ?? 0);
  const before = await taskMs();
  const sample = await page.evaluate(async () => {
    const car = document.querySelector<HTMLCanvasElement>('.train-car[data-route="arverio"]');
    if (!car) throw new Error("Missing regional train");
    const start = await new Promise<number>(requestAnimationFrame);
    let at = start,
      before = car.style.transform,
      changes = 0;
    const intervals: number[] = [];
    while (at - start < 3000) {
      const next = await new Promise<number>(requestAnimationFrame);
      intervals.push(next - at);
      if (before !== car.style.transform) changes++;
      before = car.style.transform;
      at = next;
    }
    intervals.sort((a, b) => a - b);
    return {
      p95: intervals[Math.floor(intervals.length * 0.95)],
      updates: changes,
      seconds: (at - start) / 1000,
    };
  });
  const mainThreadMs = (await taskMs()) - before;
  console.log("Station performance", { ...sample, mainThreadMs });
  expect(sample.p95).toBeLessThan(25);
  expect(mainThreadMs / (sample.seconds * 1000)).toBeLessThan(0.25);
  expect(sample.updates / sample.seconds).toBeGreaterThan(15);
});

test("returning to the station retries an interrupted train pack", async ({ page }) => {
  const pack = "**/map/station/trains.pack";
  await page.route(pack, (route) => route.abort());
  await page.goto("/#bahnhof");
  await expect(page.getByText("Die Züge konnten nicht geladen werden.")).toBeVisible();
  await page.getByRole("button", { name: "Ganze Region zeigen" }).click();
  await expect(page.locator(".leaflet-traffic-pane")).toHaveCSS("visibility", "hidden");
  await page.unroute(pack);
  await page.evaluate(() => {
    location.hash = "bahnhof";
  });
  await expect(page.locator("canvas.train-car")).toHaveCount(9);
  await expect(page.getByText("Die Züge konnten nicht geladen werden.")).toHaveCount(0);
});
