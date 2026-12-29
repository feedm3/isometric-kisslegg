import { expect, test } from "@playwright/test";
import { painted } from "./neighbourhood-helpers";

test("reconnecting during a stalled retry gives the walker a fresh attempt", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.install({ time: new Date(0) });
  await page.clock.pauseAt(new Date(4000));
  const held = Promise.withResolvers<void>();
  const started = Promise.withResolvers<void>();
  let attempts = 0;
  await page.route("**/map/walkers.webp", async (route) => {
    if (++attempts === 1) return route.abort();
    if (attempts === 2) {
      started.resolve();
      await held.promise;
      return route.abort();
    }
    return route.continue();
  });
  await page.goto("/?view=2263,1231.25,6");
  const error = page.getByText("Die Fußgänger konnten nicht geladen werden.");
  await expect(error).toBeVisible();
  await page.clock.fastForward(30_100);
  await started.promise;
  const failed = page.waitForEvent("requestfailed", (request) =>
    request.url().endsWith("/map/walkers.webp"),
  );
  await page.evaluate(() => window.dispatchEvent(new Event("online")));
  held.resolve();
  await failed;
  await page.waitForLoadState("networkidle");
  expect(attempts).toBe(2);
  await page.clock.fastForward(30_100);
  await expect(page.locator('canvas.walker[data-route="herrenstrasse-east"]')).toBeInViewport();
  await expect(error).toHaveCount(0);
  expect(attempts).toBe(3);
});

test("the clipped Herrenstraße walker recovers from a broken sheet and keeps the shadow until detail arrives", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.install({ time: new Date(0) });
  await page.clock.pauseAt(new Date(4000));
  const sheet = "**/map/walkers.webp";
  await page.route(
    sheet,
    (route) => route.fulfill({ contentType: "image/webp", body: "invalid" }),
    { times: 1 },
  );
  const detail = Promise.withResolvers<void>();
  const heading = "**/map/walker-art/0-0.rgba.webp";
  await page.route(heading, async (route) => {
    await detail.promise;
    await route.continue();
  });
  const walker = page.locator('canvas.walker[data-route="herrenstrasse-east"]');
  const error = page.getByText("Die Fußgänger konnten nicht geladen werden.");
  try {
    await page.goto("/?view=2263,1231.25,6");
    await expect(error).toHaveCount(1);
    await expect(walker).not.toBeAttached();
    const request = page.waitForRequest(heading);
    await page.clock.fastForward(30_100);
    await request;
    await expect(error).toHaveCount(0);
    await expect(walker).toBeInViewport();
    // At 4 s the foreground covers 49 body and 27 shadow pixels in the original preview.
    const samples = await walker.evaluate((canvas: HTMLCanvasElement) => {
      const pixels = canvas.getContext("2d")?.getImageData(0, 0, canvas.width, canvas.height);
      if (!pixels) throw Error("Missing walker pixels");
      let body = 0;
      let shadow = 0;
      for (let i = 3; i < pixels.data.length; i += 4) {
        if (pixels.data[i] === 255) body++;
        else if (pixels.data[i]) shadow++;
      }
      return { body, shadow };
    });
    expect(samples).toEqual({ body: 46, shadow: 22 });
  } finally {
    detail.resolve();
  }
  await expect
    .poll(() => walker.evaluate((node: HTMLCanvasElement) => node.width))
    .toBeGreaterThan(23);
  expect(await painted(walker)).toBe(true);
});
