import { expect, test } from "@playwright/test";

test("the lake and the plane load on demand and a late plane joins at the live position", async ({
  page,
}) => {
  const release = Promise.withResolvers<void>();
  const loads: string[] = [];
  await page.route("**/_next/static/chunks/*.js", async (route) => {
    // The export fingerprints chunk filenames. Identify the two painters
    // by their canvas names so chunk reordering doesn't change this test.
    const response = await route.fetch();
    const script = await response.text();
    if (script.includes("fish-shoal")) loads.push("lake");
    if (script.includes("sightseeing-plane")) {
      loads.push("plane");
      await release.promise;
    }
    await route.fulfill({ response });
  });
  await page.clock.setFixedTime(359_000);
  try {
    await page.goto("/#wald-dinos");
    await page.waitForLoadState("networkidle");
    expect(loads).toEqual([]);
    await page.evaluate(() => {
      location.hash = "silberschwarm";
    });
    await expect(page.locator(".fish-shoal:visible")).toBeInViewport();
    expect(loads).toEqual(["lake"]);
    // The aircraft is still out of frame. Hold its first request while
    // it crosses the lake, then look for it at a different landmark.
    await page.clock.setFixedTime(720_000);
    await expect.poll(() => loads).toEqual(["lake", "plane"]);
    await page.clock.setFixedTime(1_079_000);
    await page.evaluate(() => {
      location.hash = "rundflug";
    });
    await expect(page.locator(".drive-follow small")).toHaveText("Bahnhof Kißlegg");
    await expect(page.locator(".sightseeing-plane")).toHaveCount(0);
  } finally {
    release.resolve();
  }
  await expect(page.locator(".sightseeing-plane")).toBeInViewport();
  await expect(page.locator(".fish-shoal:visible")).toHaveCount(0);
  await expect(page.locator(".scene-errors")).toBeEmpty();
  expect(loads).toEqual(["lake", "plane"]);
});
