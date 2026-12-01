import { expect, test } from "@playwright/test";
import atlas from "../../src/data/atlas.json";

test("a moving car disappears behind a building and emerges underneath a tree crown", async ({
  page,
}, info) => {
  const epoch = new Date("2026-01-01T10:00:00Z");
  await page.clock.install({ time: epoch });
  await page.clock.pauseAt(new Date(epoch.getTime() + 1000));
  await page.goto("/");
  await expect(page.locator("canvas.vehicle")).toHaveCount(11);
  await page.getByRole("button", { name: "Neues Schloss Barockschloss" }).click();
  const examples = atlas.traffic.examples;
  const cases = ["building-hidden", "building-partial", "tree-partial"] as const;
  const found = new Set<string>();
  // Follow the first car using real timer ticks, matched by its map-pixel position.
  // Read only the 32×32 sprite, so the test is independent of page fonts and DPR.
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
        for (let i = 3; i < data.length; i += 4) if (data[i] > 0) opaque++;
        return {
          x: r.x + r.width / 2 - view.x - view.width / 2 + jx,
          y: r.y + r.height / 2 - view.y - view.height / 2 + jy,
          opaque,
        };
      }, atlas.points.palace);
    for (const key of cases) {
      const [, , x, y, expected] = examples[key];
      if (
        !found.has(key) &&
        Math.abs(actual.x - x) < 1.1 &&
        Math.abs(actual.y - y) < 1.1 &&
        actual.opaque === expected
      ) {
        found.add(key);
        await page.screenshot({ path: info.outputPath(`${key}.png`) });
      }
    }
  }
  expect([...found].sort()).toEqual([...cases].sort());
});

test("profile moving traffic under fourfold CPU throttling", async ({ page }, info) => {
  const session = await page.context().newCDPSession(page);
  await session.send("Emulation.setCPUThrottlingRate", { rate: 4 });
  await page.goto("/");
  await expect(page.locator("canvas.vehicle")).toHaveCount(11);
  await page.getByRole("button", { name: "Neues Schloss Barockschloss" }).click();
  await page.waitForLoadState("networkidle");
  await session.send("Performance.enable");
  const metric = async () =>
    Object.fromEntries(
      (await session.send("Performance.getMetrics")).metrics.map((m) => [m.name, m.value]),
    );
  const before = await metric();
  const measurement = await page.evaluate(async () => {
    const deltas: number[] = [];
    const node = document.querySelector("canvas.vehicle");
    if (!node) throw Error("No traffic to measure");
    let changes = 0;
    let previous = node.getAttribute("style");
    const start = performance.now();
    let last = start;
    await new Promise<void>((resolve) => {
      function frame(t: number) {
        if (t > last) deltas.push(t - last);
        const style = node?.getAttribute("style") ?? null;
        if (style !== previous) changes++;
        previous = style;
        last = t;
        if (t - start >= 5000) resolve();
        else requestAnimationFrame(frame);
      }
      requestAnimationFrame(frame);
    });
    deltas.sort((a, b) => a - b);
    return {
      durationMs: last - start,
      p95FrameMs: deltas[Math.floor(deltas.length * 0.95)],
      frames: deltas.length,
      carUpdates: changes,
    };
  });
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
  console.log("Browser performance", JSON.stringify(result));
  expect(result.carUpdates).toBeGreaterThan(75);
  expect(result.p95FrameMs).toBeLessThan(80);
  expect(result.mainThreadMs / result.durationMs).toBeLessThan(0.45);
});
