import { devices, expect, test } from "@playwright/test";
import { readRoadAssets, witness } from "../road-assets";
import { tapAldiDriver } from "./neighbourhood-helpers";

const { viewport, deviceScaleFactor, isMobile, hasTouch, userAgent } = devices["iPhone 13"];
test.use({
  browserName: "webkit",
  channel: "",
  viewport,
  deviceScaleFactor,
  isMobile,
  hasTouch,
  userAgent,
});

test("tapping ordinary traffic follows that same moving car until dismissed", async ({ page }) => {
  const car = witness(readRoadAssets(), (lane) => lane.name === "Wangener Straße", 8228, 5323);
  const instant = Date.UTC(2026, 0, 1) + Math.round(car.phase * 1000);
  await page.clock.install({ time: new Date(instant - 1000) });
  await page.clock.pauseAt(new Date(instant));
  await page.goto(`/?view=${car.x},${car.y},6`);
  const sprite = page.locator(`[data-vehicle="${car.id}"]`);
  await expect(sprite).toBeInViewport();
  const start = await sprite.evaluate((node: HTMLElement) => node.style.transform);
  await sprite.tap();
  await page.clock.runFor(400);
  const caption = page.locator(".drive-follow");
  await expect(caption.locator("strong")).toHaveText(/Kombi|Kleinwagen|Betonmischer/);
  const measure = () =>
    sprite.evaluate((node: HTMLElement) => {
      const box = node.getBoundingClientRect();
      const map = node.closest(".map-canvas")?.getBoundingClientRect();
      if (!map) throw Error("Missing viewport");
      return {
        position: node.style.transform,
        error: Math.hypot(
          box.x + box.width / 2 - map.x - map.width / 2,
          box.y + box.height / 2 - map.y - map.height / 2,
        ),
      };
    });
  const offset = await measure();
  expect(offset.position).not.toBe(start);
  expect(offset.error).toBeLessThan(6);
  // A suspended tab misses every intermediate frame and the intervening road patches.
  await page.clock.fastForward(60_000);
  await expect
    .poll(async () => {
      await page.clock.runFor(32);
      if (!(await sprite.count())) return Infinity;
      return (await measure()).error;
    })
    .toBeLessThan(6);
  await caption.getByRole("button", { name: "Verfolgung beenden" }).tap();
  await expect(caption).toHaveCount(0);
  await expect(page).toHaveURL(/\?view=[^#]+$/);
  const pane = page.locator(".leaflet-map-pane");
  const stopped = await pane.getAttribute("style");
  await page.clock.runFor(500);
  expect(await pane.getAttribute("style")).toBe(stopped);
});

test("a linked journey releases the camera when its driver leaves the visible zoom range", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date(0));
  await page.goto("/#einkauf-aldi");
  const driver = page.locator('[data-route="aldi-driver"]');
  const zoomOut = page.getByRole("button", { name: "Verkleinern", exact: true });
  await expect(driver).toBeInViewport();
  for (let i = 0; i < 5; i++) await zoomOut.tap();
  await expect(driver).toBeInViewport();
  await expect(page.locator(".drive-follow")).toContainText("Einkauf bei ALDI SÜD");
  await zoomOut.tap();
  await expect(page.locator(".drive-follow,.actor-highlight")).toHaveCount(0);
  await expect(page).toHaveURL(
    (url) => !url.hash && url.searchParams.get("view")?.endsWith(",1.75") === true,
  );
  // The forecourt outlasts the driver, who is too small to make out from here.
  await zoomOut.tap();
  await expect(driver).toBeHidden();
  await expect(page.locator(".shopping-aldi\\/forecourt\\.rgba")).toBeVisible();
});

test("dismissing a pending follow preserves the next zoom input", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.install({ time: new Date(-1000) });
  await page.clock.pauseAt(new Date(0));
  await page.goto("/?view=7181,4126,5");
  // Hold the frame that would start the follow camera, as during a Leaflet zoom.
  const driver = page.locator('[data-route="aldi-driver"]');
  await expect(driver).toBeInViewport();
  await tapAldiDriver(driver);
  await expect(page.getByRole("button", { name: "Szenentitel schließen" })).toBeVisible();
  await page.getByRole("button", { name: "Verkleinern", exact: true }).tap();
  await page.getByRole("button", { name: "Szenentitel schließen" }).tap();
  await page.clock.runFor(450);
  await expect(page.locator(".drive-follow,.actor-highlight")).toHaveCount(0);
  await expect(page).toHaveURL((url) => url.searchParams.get("view")?.endsWith(",4.5") === true);
});

test("double tapping beside a resident zooms the map while a single tap still selects", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date(10_000));
  const view = "/?view=1246,1325,4";
  const tapBeside = async (count: number, offset: number) => {
    await page.goto(view);
    const resident = page.locator('[data-actor="resident:1246:1325"]');
    await expect(resident).toBeInViewport();
    const box = await resident.boundingBox();
    if (!box) throw Error("Missing reader");
    for (let i = 0; i < count; i++)
      await page.touchscreen.tap(box.x + box.width + offset, box.y + box.height / 2);
  };
  // Both the transparent canvas edge and the clear ground just outside it.
  for (const offset of [-1, 6]) {
    await tapBeside(2, offset);
    await expect(page).toHaveURL((url) => url.searchParams.get("view")?.endsWith(",4.5") === true);
    await expect(page.locator(".discovery-caption")).toHaveCount(0);
  }
  await tapBeside(1, 6);
  await expect(page.locator(".discovery-caption")).toContainText("Noch eine Seite");
});

test("tapping an aircraft or coach opens the matching named camera", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date(0));
  await page.goto("/#segelflug");
  await page.locator('.sailplane[data-model="ASK 13"]').tap();
  await expect(page).toHaveURL(/#segelflug-ask-13$/);
  const caption = page.locator(".drive-follow");
  await expect(caption.locator("strong")).toHaveText("ASK 13");
  await page.goto("/?view=1046,-89,4");
  const coach = page.locator('.train-car[data-route="ice"]:visible').nth(1);
  await expect(coach).toBeInViewport();
  const rect = await coach.boundingBox();
  if (!rect) throw Error("Missing ICE");
  await page.touchscreen.tap(rect.x + rect.width / 2, rect.y + rect.height / 2);
  await expect(page).toHaveURL(/#ice$/);
  await expect(caption.locator("strong")).toHaveText("ICE");
});
