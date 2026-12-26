import { devices, expect, test } from "@playwright/test";
import { mapActivities } from "../../src/lib/map-activities";
import { sceneBounds } from "../../src/lib/scene-bounds";
import { openingRolls, openingScenes } from "../../src/lib/surprise";
import { readRoadAssets, witness } from "../road-assets";

const car = witness(readRoadAssets(), (lane) => lane.name === "Wangener Straße", 8228, 5323);
const time = new Date(Date.UTC(2026, 0, 1) + Math.round(car.phase * 1000));
const view = `view=${car.x},${car.y},5`;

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
test("the ring stays on the selected car, releases cleanly and never exposes editor routes", async ({
  page,
}) => {
  await page.clock.install({ time: new Date(+time - 1000) });
  await page.clock.pauseAt(time);
  await page.goto(`/?${view}`);
  const sprite = page.locator(`[data-vehicle="${car.id}"]`);
  await sprite.tap();
  await page.clock.runFor(450);
  const ring = page.locator(".actor-highlight");
  await expect(ring).toBeAttached();
  const distance = () =>
    sprite.evaluate((el) => {
      const box = el.getBoundingClientRect();
      const marker = document.querySelector(".actor-highlight");
      if (!marker) throw Error("Missing ring");
      const b = marker.getBoundingClientRect();
      return Math.hypot(box.x + box.width / 2 - b.x, box.y + box.height / 2 - b.y);
    });
  expect(await distance()).toBeLessThan(5);
  await page.clock.runFor(750);
  expect(await distance()).toBeLessThan(5);
  await expect(page.locator(".route-toggle,.route-future,.route-past")).toHaveCount(0);
  await page.getByRole("button", { name: "Verfolgung beenden" }).tap();
  await expect(ring).toHaveCount(0);
});

test("surprise reveals a hidden scene without adding it to the guide", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(time);
  // First group is a registered resident discovery. Use the same deterministic
  // random choice again to check that the picker advances to another title.
  await page.addInitScript(() => {
    Math.random = () => 0;
  });
  await page.goto("/");
  const dice = page.getByRole("button", { name: "Überrasch mich" });
  // The opening rolls visit crowd-pullers from the public list first.
  for (let roll = 0; roll < openingRolls; roll++) {
    await dice.tap();
    await expect(page).toHaveURL(new RegExp(`#(${openingScenes.join("|")})$`));
  }
  await dice.tap();
  const scene = mapActivities(sceneBounds).find((a) => a.id === new URL(page.url()).hash.slice(1));
  expect(scene?.ambient).toBe(true);
  if (!scene) throw Error("Missing surprise");
  await expect(page.locator(".discovery-caption strong")).toHaveText(scene.title);
  await expect(page.locator(`canvas[data-map-activity="${scene.id}"]`)).toBeInViewport();
  await page.getByRole("button", { name: "Entdecken", exact: true }).tap();
  await expect(
    page.getByRole("list", { name: "Szenen" }).getByText(scene.title, { exact: true }),
  ).toHaveCount(0);
  await dice.tap();
  await expect(page.getByRole("complementary")).toBeHidden();
  await expect(page.locator(".discovery-caption strong")).not.toHaveText(scene.title);
  await expect(page).not.toHaveURL(new RegExp(`#${scene.id}$`));
});

test("a narrow editor can switch from picking a position to inspecting a route by touch", async ({
  page,
}) => {
  await page.setViewportSize({ width: 320, height: 640 });
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(time);
  await page.goto(`/?editMode=true&${view}`);
  await page.getByRole("button", { name: "Erkunden", exact: true }).tap();
  await page.locator(`[data-vehicle="${car.id}"]`).tap();
  const future = page.locator("path.route-future");
  await expect(future).toHaveAttribute("d", /L/);
  await page.getByRole("slider").fill("0");
  const path = await future.boundingBox();
  const panel = await page.locator(".route-timeline").boundingBox();
  if (!path || !panel) throw Error("Missing route or timeline");
  expect(path.y + path.height).toBeLessThan(panel.y);
  expect(panel.x + panel.width).toBeLessThanOrEqual(320);
  await expect(page.locator(".idea-pin")).toHaveCount(0);
  await page.getByRole("button", { name: "Route anzeigen" }).tap();
  await expect(page.locator(".route-key")).toHaveCount(0);
  await page.getByRole("button", { name: "Ort setzen" }).tap();
  await page.locator(".map-canvas").tap({ position: { x: 165, y: 278 } });
  await expect(page.getByRole("textbox")).toBeVisible();
  await expect(page.locator(".idea-pin")).toHaveCount(1);
});

test("long discovery names leave room for the close button on a narrow phone", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 640 });
  await page.goto("/#musikheim-probenpause");
  const caption = page.locator(".discovery-caption");
  await expect(caption).toContainText("Instrumentenkoffer");
  await page.evaluate(() => document.fonts.ready);
  expect(await caption.evaluate((el) => el.scrollWidth <= el.clientWidth)).toBe(true);
});

test("the village walk frames a pedestrian even at the far end of the path", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date(510000));
  await page.goto("/#spaziergang");
  await expect(page.locator('[data-route="herrenstrasse-east"]')).toBeInViewport();
  await expect(page.locator(".discovery-caption strong")).toHaveText("Zu Fuß durchs Dorf");
  await page.getByRole("button", { name: "Szenentitel schließen" }).tap();
  await expect(page).toHaveURL(/\?view=[^#]+$/);
});

test("linked and listed cameras can be stopped with the mobile guide closed", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date(0));
  await page.goto("/#ice");
  const caption = page.locator(".drive-follow");
  const stop = caption.getByRole("button", { name: "Verfolgung beenden" });
  await expect(caption.locator("strong")).toHaveText("ICE");
  await stop.tap();
  await expect(page).toHaveURL(/\?view=[^#]+$/);
  await page.getByRole("button", { name: "Entdecken", exact: true }).tap();
  await page
    .getByRole("list", { name: "Szenen" })
    .getByRole("button", { name: /^ASK 13 / })
    .tap();
  await expect(page.getByRole("complementary")).toBeHidden();
  await expect(caption.locator("strong")).toHaveText("ASK 13");
  await stop.tap();
  await expect(caption).toHaveCount(0);
  await expect(page.locator(".actor-highlight")).toHaveCount(0);
  await expect(page).toHaveURL(/\?view=[^#]+$/);
});

test("the phone drawer reveals hidden scenes in place and lets visitors pick a story", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await page.getByRole("button", { name: "Entdecken", exact: true }).tap();
  const drawer = page.getByRole("complementary");
  const tips = drawer.getByRole("button", { name: "Geheimtipps" });
  await tips.scrollIntoViewIfNeeded();
  const position = await drawer.evaluate((el) => el.scrollTop);
  expect(position).toBeGreaterThan(0);
  await tips.tap();
  await expect(tips).toBeInViewport({ ratio: 1 });
  await expect(tips).toHaveAttribute("aria-expanded", "true");
  expect(await drawer.evaluate((el) => el.scrollTop)).toBe(position);
  const first = drawer.getByRole("button", { name: /Alle mal lächeln/ });
  await first.scrollIntoViewIfNeeded();
  await expect(first).toBeInViewport({ ratio: 1 });
  const box = await drawer.locator(".guide-top").boundingBox();
  if (!box) throw Error("Missing guide heading");
  await expect.poll(async () => (await first.boundingBox())?.y).toBeGreaterThan(box.y + box.height);
  await drawer.getByRole("button", { name: /Kuckuck, Mama/ }).tap();
  await expect(page).toHaveURL("/#gummistiefel");
  await expect(drawer).toBeHidden();
  await page.reload();
  await page.getByRole("button", { name: "Entdecken", exact: true }).tap();
  await expect(drawer.getByRole("button", { name: /Kuckuck, Mama/ })).toHaveAttribute(
    "aria-current",
    "location",
  );
});

test("fullscreen keeps the map interactive and a tap on clear ground restores controls", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date(10_000));
  await page.goto("/?view=1246,1325,5");
  const reader = page.locator('[data-actor="resident:1246:1325"]');
  await expect(reader).toBeInViewport();
  const options = page.getByRole("button", { name: "Optionen" });
  await options.tap();
  await page.getByRole("button", { name: "Vollbild", exact: true }).tap();
  const map = page.locator(".map-canvas");
  await expect.poll(() => map.boundingBox()).toEqual({ x: 0, y: 0, ...viewport });
  await expect(options).toBeHidden();
  await expect(page.getByRole("button", { name: "Entdecken", exact: true })).toBeHidden();
  await expect(
    page.locator(".masthead, .compass, .zoom-tools").filter({ visible: true }),
  ).toHaveCount(0);
  await reader.tap();
  await expect(page.locator(".actor-highlight")).toBeAttached();
  await expect(page.locator(".discovery-caption")).toBeHidden();
  const name = page
    .getByText("Noch eine Seite auf der Gartenbank", { exact: true })
    .filter({ visible: true });
  await expect(name).toBeInViewport();
  await expect(name).toHaveCount(0);
  await expect(options).toBeHidden();
  await expect(page.locator(".actor-highlight")).toBeAttached();
  const selected = page.url();
  await page.touchscreen.tap(45, 80);
  await expect(options).toBeVisible();
  await expect(page).toHaveURL(selected);
  await expect(page.locator(".discovery-caption")).toHaveText("Noch eine Seite auf der Gartenbank");
  await options.tap();
  await page.getByRole("button", { name: "Vollbild", exact: true }).tap();
  await expect(name).toHaveCount(0);
  await reader.tap();
  await expect(name).toBeInViewport();
});

test("double tapping clear ground in fullscreen zooms without bringing back the toolbar", async ({
  page,
}) => {
  await page.clock.setFixedTime(new Date(10_000));
  await page.goto("/?view=1246,1325,5");
  const options = page.getByRole("button", { name: "Optionen" });
  await options.tap();
  await page.getByRole("button", { name: "Vollbild", exact: true }).tap();
  await page.touchscreen.tap(45, 80);
  await page.touchscreen.tap(45, 80);
  await expect(page).toHaveURL((url) => url.searchParams.get("view")?.endsWith(",5.5") === true);
  await expect(options).toBeHidden();
});
