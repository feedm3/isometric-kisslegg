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
  expect(stopped.slice(4, 7)).not.toEqual(initially.slice(4, 7));
  expect(stopped.slice(7)).not.toEqual(initially.slice(7));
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

test("the guide finds each moving train after time away and preserves a paused journey", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  const epoch = new Date("2026-01-01T10:00:00Z");
  await page.clock.install({ time: epoch });
  await page.clock.pauseAt(new Date(epoch.getTime() + 1000));
  await page.goto("/");
  await page.getByRole("button", { name: "Szenen", exact: true }).click();
  const row = page.getByRole("button", { name: /Züge am Bahnsteig/ });
  const motion = page.getByRole("switch", { name: "Leben auf der Karte" });
  const overview = page.getByRole("button", { name: "Ganze Region zeigen" });

  async function visit(id: string, title: string) {
    await row.click();
    await page.clock.runFor(32); // Apply the queued camera frame.
    await expect(row).toContainText(title);
    const coaches = page.locator(
      `.train-car[data-route="${id}"]:visible, .rural-coach[data-route="${id}"]:visible`,
    );
    await expect(coaches.first()).toBeInViewport();
    await expect
      .poll(() =>
        coaches.evaluateAll((nodes) => {
          const map = document.querySelector(".map-canvas")?.getBoundingClientRect();
          if (!map) throw new Error("Missing map canvas");
          let x = 0,
            y = 0;
          for (const n of nodes) {
            const rect = n.getBoundingClientRect();
            x += (rect.x + rect.width / 2) / nodes.length;
            y += (rect.y + rect.height / 2) / nodes.length;
          }
          return Math.hypot(x - map.x - map.width / 2, y - map.y - map.height / 2);
        }),
      )
      .toBeLessThan(12);
    return coaches.first().evaluate((n) => new DOMMatrix((n as HTMLElement).style.transform).e);
  }

  const start = await visit("ice", "ICE");
  await motion.click();
  await overview.click();
  await page.clock.runFor(32);
  await expect(page.locator(".train-car").first()).toBeHidden();
  await page.clock.fastForward(43000);
  await motion.click();
  await visit("arverio", "Arverio");
  await visit("bodo", "bodo-Regionalzug");
  const away = await visit("ice", "ICE");
  // After its dwell and acceleration, the ICE covers over 290 metres.
  expect(away - start).toBeGreaterThan(900);
  await overview.click();
  await page.clock.runFor(32);
  await page.clock.fastForward(60000);
  await visit("arverio", "Arverio");
  await visit("bodo", "bodo-Regionalzug");
  expect(await visit("ice", "ICE")).toBe(away);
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
  await expect(page.locator(".rail-symbol:visible").first()).toBeInViewport();
  await page.unroute(pack);
  await page.evaluate(() => {
    location.hash = "bahnhof";
  });
  await expect(page.locator("canvas.train-car")).toHaveCount(9);
  await expect(page.getByText("Die Züge konnten nicht geladen werden.")).toHaveCount(0);
});

for (const destination of ["train", "region", "guide"]) {
  test(`a delayed first train draw respects the current destination: ${destination}`, async ({
    page,
  }) => {
    const epoch = new Date("2026-01-01T10:00:00Z");
    await page.clock.install({ time: epoch });
    await page.clock.pauseAt(new Date(epoch.getTime() + 1000));
    const gate = Promise.withResolvers<void>();
    await page.route("**/map/station/trains.pack", async (route) => {
      await gate.promise;
      await route.continue();
    });
    await page.goto("/");
    const loading = page.waitForRequest("**/map/station/trains.pack");
    await page.getByRole("button", { name: "Szenen", exact: true }).click();
    await page.getByRole("button", { name: /Züge am Bahnsteig/ }).click();
    await page.clock.runFor(32);
    await loading;
    if (destination === "guide")
      await page.getByRole("button", { name: "Orte", exact: true }).click();
    if (destination === "region") {
      await page.getByRole("button", { name: "Ganze Region zeigen" }).click();
      await page.clock.runFor(32);
    }
    const beforeLoad = page.url();
    await page.clock.fastForward(43000);
    gate.resolve();
    const ice = page.locator('.train-car[data-route="ice"]');
    await expect(ice).toHaveCount(4);
    if (destination === "guide") {
      expect(new URL(beforeLoad).searchParams.has("view")).toBe(true);
      await expect(page).toHaveURL(beforeLoad);
      await expect(ice.first()).not.toBeInViewport();
    } else if (destination === "region") {
      await expect(page).toHaveURL(/#region$/);
      await expect(ice.first()).toBeHidden();
    } else {
      await expect(ice.first()).toBeInViewport();
      await expect(ice.last()).toBeInViewport();
      await expect(page).toHaveURL(/#bahnhof$/);
    }
  });
}

for (const incompatible of ["route", "sheet"]) {
  test(`an incompatible train ${incompatible} leaves the other scenes running`, async ({
    page,
  }) => {
    await page.route("**/map/station/index.json", async (route) => {
      const response = await route.fetch();
      const index = await response.json();
      if (incompatible === "route") index.routes[0].length -= 8;
      else index.columns += 1;
      await route.fulfill({ json: index });
    });
    await page.goto("/#bahnhof");
    await expect(page.getByText("Die Züge konnten nicht geladen werden.")).toBeVisible();
    await page.getByRole("button", { name: /Enten auf dem Teich/ }).click();
    const duck = page.locator(".pond-duck").first();
    await expect(duck).toBeInViewport();
    const position = () => duck.evaluate((n) => (n as HTMLElement).style.transform);
    const initial = await position();
    await expect.poll(position).not.toBe(initial);
  });
}
