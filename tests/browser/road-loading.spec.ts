import { expect, test } from "@playwright/test";
import { readRoadAssets, witness } from "../road-assets";

const roads = readRoadAssets();

test("reconnecting after both opening timetable attempts puts the same car back in view", async ({
  page,
}) => {
  const car = witness(roads, () => true, 1903, 1132);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date(Date.UTC(2026, 0, 1) + Math.round(car.phase * 1000)));
  let attempts = 0;
  await page.route("**/map/road-life/schedules-*.pack", (route) =>
    ++attempts <= 2 ? route.abort() : route.continue(),
  );
  await page.goto("/");
  const error = page.getByText("Der Straßenverkehr konnte nicht geladen werden.");
  await expect(error).toBeVisible();
  await page.evaluate(() => window.dispatchEvent(new Event("online")));
  await expect(page.locator(`[data-vehicle="${car.id}"]`)).toBeInViewport();
  await expect(error).toHaveCount(0);
  expect(attempts).toBe(3);
});

test("a missing patch stops reporting an error after a pan onto an already loaded road", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.route("**/map/road-life/0_0_*.pack", (route) => route.abort());
  const neighbour = page.waitForResponse(/\/map\/road-life\/1_0_[a-f0-9]+\.pack$/);
  await page.goto("/?view=1648,975,6", { waitUntil: "networkidle" });
  expect((await neighbour).ok()).toBe(true);
  const error = page.getByText("Der Straßenverkehr konnte nicht geladen werden.");
  await expect(error).toBeVisible();
  await page.locator(".map-canvas").focus();
  for (let i = 0; i < 10; i++) await page.keyboard.press("ArrowRight");
  await expect(error).toHaveCount(0);
});

for (const recovery of ["automatic retry", "reconnect"]) {
  test(`a missing local timetable recovers in place on ${recovery}`, async ({ page }) => {
    const car = witness(roads, (lane) => lane.name === "Wangener Straße", 8228, 5323);
    await page.setViewportSize({ width: 390, height: 844 });
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.clock.setFixedTime(new Date(Date.UTC(2026, 0, 1) + Math.round(car.phase * 1000)));
    const tables: string[] = [];
    await page.route("**/map/road-life/schedules-*.pack", async (route) => {
      tables.push(route.request().url());
      if (tables.length === 2 || (tables.length === 3 && recovery === "reconnect"))
        await route.abort();
      else await route.continue();
    });
    await page.goto("/", { waitUntil: "networkidle" });
    expect(tables).toHaveLength(1);
    await page.evaluate(() => {
      location.hash = "zaisenhofen-verkehr";
    });
    const error = page.getByText("Der Straßenverkehr konnte nicht geladen werden.");
    if (recovery === "reconnect") {
      await expect(error).toBeVisible();
      await page.evaluate(() => window.dispatchEvent(new Event("online")));
    }
    await expect(page.locator(`[data-vehicle="${car.id}"]`)).toBeInViewport();
    await expect(error).toHaveCount(0);
    expect(tables).toHaveLength(recovery === "reconnect" ? 4 : 3);
    expect(tables[1]).not.toBe(tables[0]);
    expect(new Set(tables.slice(1)).size).toBe(1);
  });
}

test("the road patch under the camera downloads alongside the timetable, once", async ({
  page,
}) => {
  const actor = witness(roads, (section) => section.ref === "L 265", 3292, 1104);
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await page.clock.setFixedTime(new Date(Date.UTC(2026, 0, 1) + actor.phase * 1000));
  const held = Promise.withResolvers<void>();
  await page.route("**/map/road-life/schedules-*.pack", async (route) => {
    await held.promise;
    await route.continue();
  });
  const patches: string[] = [];
  page.on("request", (request) => {
    const name = /\/map\/road-life\/(\d+_\d+_[0-9a-f]+\.pack)$/.exec(request.url())?.[1];
    if (name) patches.push(name);
  });
  const patch = page.waitForResponse((response) =>
    /\/map\/road-life\/\d+_\d+_[0-9a-f]+\.pack$/.test(response.url()),
  );
  const timetable = page.waitForRequest(/\/map\/road-life\/schedules-[0-9a-f]+\.pack$/);
  await page.goto(`/?view=${actor.x},${actor.y},6`);
  await timetable;
  // The whole patch arrives while the timetable is still on its way.
  expect((await patch).status()).toBe(200);
  await (await patch).finished();
  const car = page.locator(`[data-vehicle="${actor.id}"]`);
  await expect(car).toHaveCount(0);

  held.resolve();
  await expect(car).toBeInViewport();
  await page.waitForLoadState("networkidle");
  expect(patches.length).toBeGreaterThan(0);
  expect(new Set(patches).size).toBe(patches.length);
});
