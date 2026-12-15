import { expect, test } from "@playwright/test";
import { readRoadAssets, witness } from "../road-assets";

const roads = readRoadAssets();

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
