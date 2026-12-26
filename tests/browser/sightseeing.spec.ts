import { expect, test } from "@playwright/test";
import { expectSameView, renderedView } from "./map-view";

test("a sightseeing flight crosses the world seam, pauses and rejoins the live route", async ({
  page,
}) => {
  await page.clock.setFixedTime(719_990);
  await page.goto("/#rundflug");
  const plane = page.locator(".sightseeing-plane");
  const caption = page.locator(".drive-follow");
  await expect(plane).toBeInViewport();
  await expect(page.locator(".sightseeing-shadow")).toBeInViewport();
  await expect(caption.locator("small")).toHaveText("Zellersee");
  const before = await renderedView(page);
  await page.clock.setFixedTime(720_010);
  await expectSameView(page, { x: 1065, y: 2017, scale: 2 ** 0.25 });
  await page.getByRole("button", { name: "Optionen" }).click();
  const motion = page.getByRole("switch", { name: "Leben auf der Karte" });
  await motion.click();
  await page.clock.setFixedTime(1_079_000);
  // A camera still following the live clock would already be at the station.
  await page.waitForTimeout(175);
  await expectSameView(page, before);
  await motion.click();
  await expectSameView(page, { x: 1105, y: -47, scale: before.scale });
  await expect(caption.locator("small")).toHaveText("Bahnhof Kißlegg");
  await page.getByRole("button", { name: "Verfolgung beenden" }).click();
  await page.clock.setFixedTime(1_416_500);
  await expect(plane).toBeHidden();
  await expect(plane).toHaveAttribute("width", "1");
  await expectSameView(page, { x: 1105, y: -47, scale: before.scale });
});

test("a passing aircraft wakes a stationary view and can be picked above the water", async ({
  page,
}) => {
  await page.clock.setFixedTime(359_000);
  await page.goto("/?view=1065,2016,6");
  await expectSameView(page, { x: 1065, y: 2016, scale: 8 });
  const plane = page.locator(".sightseeing-plane");
  await expect(plane).toHaveCount(0);
  await page.clock.setFixedTime(720_000);
  await expect(plane).toBeInViewport();
  const rect = await plane.boundingBox();
  if (!rect) throw Error("No aeroplane");
  await page.mouse.click(rect.x + rect.width / 2, rect.y + rect.height / 2);
  await expect(page).toHaveURL(/#rundflug$/);
  await expectSameView(page, { x: 1065, y: 2016, scale: 2 ** 0.25 });
  await expect(page.locator(".drive-follow strong")).toHaveText("Rundflug im Doppeldecker");
  await page.mouse.move(360, 410);
  await page.mouse.down();
  await page.mouse.move(480, 410, { steps: 8 });
  await page.mouse.up();
  await expect(page.locator(".drive-follow")).toHaveCount(0);
  await expect(page).toHaveURL(/\?view=[^#]+$/);
});

test("the full-screen flight follows across the station and returns without losing the pilot", async ({
  page,
}) => {
  await page.setViewportSize({ width: 320, height: 640 });
  await page.clock.setFixedTime(696_500);
  await page.goto("/#rundflug");
  const expand = page.getByRole("button", { name: "Rundflug im Vollbild" });
  await expect(expand).toBeInViewport({ ratio: 1 });
  await expect(page.getByRole("button", { name: "Verfolgung beenden" })).toBeInViewport({
    ratio: 1,
  });
  await expand.press("Enter");
  await expect(page.locator(".drive-follow")).toBeHidden();
  await expect(page.locator(".actor-highlight")).toBeHidden();
  await page.clock.setFixedTime(1_079_000);
  await expectSameView(page, { x: 1105, y: -47, scale: 2 ** 0.25 });
  await expect(page.locator(".sightseeing-plane")).toBeInViewport();
  await page.keyboard.press("Escape");
  await expect(expand).toBeVisible();
  await expect(page.locator(".drive-follow small")).toHaveText("Bahnhof Kißlegg");
  await expect(page).toHaveURL(/#rundflug$/);
  await page.getByRole("button", { name: "Vergrößern", exact: true }).click();
  await expectSameView(page, { x: 1105, y: -47, scale: 2 ** 0.75 });
  await expect(page.locator(".sightseeing-plane")).toBeInViewport();
  const close = await renderedView(page);
  await page.locator(".sightseeing-plane").click({ force: true });
  await page.clock.setFixedTime(1_440_000);
  await expectSameView(page, { x: 1065, y: 2016, scale: close.scale });
});
