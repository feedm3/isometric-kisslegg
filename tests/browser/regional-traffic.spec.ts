import { expect, test } from "@playwright/test";

test("Zaisenhofen side streets and the classified road in Kißlegg have moving traffic", async ({
  page,
}, info) => {
  const downloaded = new Set<string>();
  page.on("response", (response) => {
    if (response.url().endsWith(".pack")) downloaded.add(response.url());
  });
  await page.emulateMedia({ reducedMotion: "reduce" });
  const indexResponse = page.waitForResponse("**/map/road-life/index.json");
  await page.goto("/#zaisenhofen-verkehr");
  const vehicles = page.locator(".road-vehicle");
  const onScreen = () =>
    vehicles.evaluateAll((elements) => {
      const map = document.querySelector(".map-canvas")?.getBoundingClientRect();
      if (!map) throw new Error("Missing viewport");
      return elements.flatMap((element) => {
        const canvas = element as HTMLCanvasElement;
        const rect = canvas.getBoundingClientRect();
        if (
          canvas.hidden ||
          rect.right <= map.left ||
          rect.left >= map.right ||
          rect.bottom <= map.top ||
          rect.top >= map.bottom
        )
          return [];
        const drawn = canvas
          .getContext("2d")
          ?.getImageData(0, 0, canvas.width, canvas.height)
          .data.some((v, i) => i % 4 === 3 && v > 0);
        return drawn
          ? [
              {
                road: canvas.dataset.road,
                ref: canvas.dataset.ref,
                kind: canvas.dataset.kind,
                transform: canvas.style.transform,
              },
            ]
          : [];
      });
    });
  await expect
    .poll(async () => (await onScreen()).filter((actor) => !actor.ref).map((actor) => actor.road))
    .toEqual(expect.arrayContaining(["Siemensstraße", "Steinbeisstraße"]));
  await expect(page).toHaveURL(/#zaisenhofen-verkehr$/);
  const initial = await onScreen();
  await page.waitForTimeout(140);
  expect(await onScreen()).toEqual(initial);
  await page.screenshot({ path: info.outputPath("zaisenhofen-road-traffic.png") });
  await page.getByRole("switch", { name: "Leben auf der Karte" }).click();
  await expect.poll(onScreen).not.toEqual(initial);
  const metadata = (await (await indexResponse).json()).patches.length;
  expect(downloaded.size).toBeGreaterThan(0);
  expect(downloaded.size).toBeLessThan(metadata / 4);
  await page.getByRole("button", { name: "Ganze Region zeigen" }).click();
  await expect(vehicles).toHaveCount(0);
  await page.evaluate(() => {
    location.hash = "ochsen";
  });
  await expect
    .poll(async () =>
      (await onScreen()).some(
        (actor) =>
          actor.road === "Emmelhofer Straße" && actor.ref === "K 7902" && actor.kind === "truck",
      ),
    )
    .toBe(true);
  expect(await vehicles.count()).toBeLessThan(110);
});

test("returning after a network interruption reloads failed street scenes and route patches", async ({
  page,
}) => {
  const block = async (route: import("@playwright/test").Route) => route.abort();
  const pattern = "**/map/road-life/*.pack";
  await page.route(pattern, block);
  await page.route("**/map/walkers.png", block);
  await page.goto("/#ochsen");
  const walkersError = page.getByText("Die Fußgänger konnten nicht geladen werden.");
  const regionError = page.getByText("Ein Teil des Regionalverkehrs konnte nicht geladen werden.");
  await expect(walkersError).toBeVisible();
  await expect(regionError).toBeVisible();
  await page.unroute(pattern, block);
  await page.unroute("**/map/walkers.png", block);
  await page.getByRole("button", { name: "Ganze Region zeigen" }).click();
  await expect(page.locator(".rail-symbol:visible").first()).toBeInViewport();
  await expect(page.locator("canvas.road-vehicle")).toHaveCount(0);
  await page.evaluate(() => {
    location.hash = "ochsen";
  });
  await expect(page.locator("canvas.walker")).toHaveCount(15);
  await expect(page.locator("canvas.road-vehicle").first()).toBeAttached();
  await expect(walkersError).toHaveCount(0);
  await expect(regionError).toHaveCount(0);
});

test("the town overview animates regional traffic within the frame budget", async ({
  page,
}, info) => {
  const session = await page.context().newCDPSession(page);
  await session.send("Emulation.setCPUThrottlingRate", { rate: 4 });
  await page.goto("/");
  await page.getByRole("button", { name: "Kißlegg – zur Kartenübersicht" }).click();
  const town = page.locator('img[src$="/map/overview.webp"]');
  await expect
    .poll(() => town.evaluate((image) => image.getBoundingClientRect().width))
    .toBeLessThan(4096);
  await expect(page.locator("canvas.road-vehicle:not([hidden])").first()).toBeVisible();
  await page.waitForLoadState("networkidle");
  await session.send("Performance.enable");
  const taskMs = async () =>
    1000 *
    ((await session.send("Performance.getMetrics")).metrics.find(
      (metric) => metric.name === "TaskDuration",
    )?.value ?? 0);
  const start = await taskMs();
  const result = await page.evaluate(async () => {
    const visible = [
      ...document.querySelectorAll<HTMLCanvasElement>("canvas.road-vehicle:not([hidden])"),
    ];
    const intervals: number[] = [];
    const positions = visible.map((c) => c.style.transform);
    const begin = await new Promise<number>(requestAnimationFrame);
    let time = begin;
    let movingFrames = 0;
    while (time - begin < 5000) {
      const t = await new Promise<number>(requestAnimationFrame);
      intervals.push(t - time);
      let moving = false;
      for (const [i, c] of visible.entries()) {
        if (c.style.transform !== positions[i]) {
          positions[i] = c.style.transform;
          moving = true;
        }
      }
      movingFrames += Number(moving);
      time = t;
    }
    intervals.sort((a, b) => a - b);
    const assets = performance
      .getEntriesByType("resource")
      .filter(
        (r): r is PerformanceResourceTiming =>
          r instanceof PerformanceResourceTiming && new URL(r.name).pathname.endsWith(".pack"),
      );
    return {
      duration: time - begin,
      visible: visible.length,
      movingFrames,
      frameP95: intervals[Math.floor(intervals.length * 0.95)],
      patches: assets.length,
      packedBytes: assets.reduce((n, r) => n + r.encodedBodySize, 0),
    };
  });
  const metrics = { ...result, mainThreadMs: (await taskMs()) - start };
  console.log("Town overview performance", JSON.stringify(metrics));
  await info.attach("overview performance", {
    body: JSON.stringify(metrics),
    contentType: "application/json",
  });
  expect(metrics.movingFrames).toBeGreaterThan(70);
  expect(metrics.frameP95).toBeLessThan(42);
  expect(metrics.mainThreadMs / metrics.duration).toBeLessThan(0.45);
});
