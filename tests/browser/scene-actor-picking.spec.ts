import { expect, test } from "@playwright/test";
import { tapAldiDriver, toggleMotion } from "./neighbourhood-helpers";

test.use({ hasTouch: true });

test("tapping an unlisted household shows its gesture at that house", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/?view=1246,1325,5");
  const reader = page.locator('.atlas-resident[data-x="1246"][data-y="1325"]');
  await expect(reader).toBeInViewport();
  await reader.tap();
  await expect(page.locator(".discovery-caption")).toContainText(
    "Noch eine Seite auf der Gartenbank",
  );
  await expect(page).toHaveURL((url) => url.searchParams.get("view") === "1246,1325,5.5");
  await expect(reader).toBeInViewport();
  await expect(page.locator(".actor-highlight")).toBeAttached();
  const zoomOut = page.getByRole("button", { name: "Verkleinern", exact: true });
  // This repeated gesture is culled before the whole resident layer disappears.
  for (let i = 0; i < 6; i++) await zoomOut.click();
  await expect(reader).toBeHidden();
  await expect(page.locator(".actor-highlight")).toHaveCount(0);
  for (let i = 0; i < 2; i++) await zoomOut.click();
  await expect(reader).toBeHidden();
  await expect(page.locator(".actor-highlight")).toHaveCount(0);
  const zoomIn = page.getByRole("button", { name: "Vergrößern", exact: true });
  for (let i = 0; i < 8; i++) await zoomIn.click();
  await expect(reader).toBeInViewport();
  await expect(page.locator(".actor-highlight")).toBeAttached();
});

test("the ALDI driver enters the shop, walks back and drives off in the same follow", async ({
  page,
}) => {
  await page.clock.install({ time: new Date(-1000) });
  await page.clock.pauseAt(new Date(0));
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/?view=7181,4126,5");
  const driver = page.locator('[data-route="aldi-driver"]');
  await expect(driver).toBeInViewport();
  await tapAldiDriver(driver);
  await page.clock.runFor(64);
  await expect(page.locator(".drive-follow")).toContainText("Einkauf bei ALDI SÜD");
  await toggleMotion(page);
  await page.clock.fastForward(10_000);
  const centreError = (route: string) =>
    page.locator(`[data-route="${route}"]`).evaluate((node) => {
      const map = node.closest(".map-canvas")?.getBoundingClientRect();
      if (!map) throw Error("Missing map");
      const box = node.getBoundingClientRect();
      return Math.hypot(
        box.x + box.width / 2 - map.x - map.width / 2,
        box.y + box.height / 2 - map.y - map.height / 2,
      );
    });
  expect(await centreError("aldi-driver")).toBeLessThan(3);
  await page.clock.fastForward(15_000);
  const caption = page.locator(".drive-follow");
  await expect(caption).toHaveText("Einkauf bei ALDI SÜD");
  await expect(page.locator(".actor-highlight")).toHaveCount(0);
  await page.clock.fastForward(25_000);
  await expect(caption).toHaveText("Einkauf bei ALDI SÜD");
  expect(await centreError("aldi-driver")).toBeLessThan(3);
  await page.clock.fastForward(34_000);
  await expect(caption).toHaveText("Einkauf bei ALDI SÜD");
  expect(await centreError("aldi-customer-car")).toBeLessThan(3);
  await expect(page).toHaveURL(/#einkauf-aldi$/);
});

test("keyboard selection follows a specific walker, duck and bike rider", async ({ page }) => {
  await page.clock.setFixedTime(new Date(0));
  await page.emulateMedia({ reducedMotion: "reduce" });
  for (const [view, actor, title] of [
    ["2247,1237,5", "walker:herrenstrasse-east", "Zu Fuß durchs Dorf"],
    ["1621,781,5", "ducks:mallard-1", "Enten auf dem Teich"],
    ["3721,3318,5", "bikepark:1", "Runden im Bikepark"],
  ]) {
    await page.goto(`/?view=${view}`);
    const canvas = page.locator(`[data-actor="${actor}"]`);
    await expect(canvas).toBeInViewport();
    await canvas.press("Enter");
    await expect(page.locator(".drive-follow strong")).toHaveText(title);
    await expect(canvas).toBeInViewport();
  }
});

test("zooming out releases a duck only when it leaves the visible detail level", async ({
  page,
}) => {
  await page.clock.setFixedTime(new Date(0));
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/?view=1621,781,4.5");
  const duck = page.locator('[data-actor="ducks:mallard-1"]');
  await duck.press("Enter");
  const caption = page.locator(".drive-follow");
  await expect(caption).toContainText("Enten auf dem Teich");
  const zoomOut = page.getByRole("button", { name: "Verkleinern", exact: true });
  for (let i = 0; i < 3; i++) await zoomOut.click();
  await expect(duck).toBeInViewport();
  await expect(caption).toBeVisible();
  await zoomOut.click();
  await expect(duck).toBeHidden();
  await expect(caption).toHaveCount(0);
  await expect(page).toHaveURL((url) => url.searchParams.get("view")?.endsWith(",2.5") === true);
});

test("a visible ICE near the cloud edge can be followed without returning to the station", async ({
  page,
}) => {
  await page.clock.setFixedTime(new Date(527000));
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/?view=5540,10682,4");
  const coach = page.locator('.rural-coach[data-route="ice"]:visible').first();
  await expect(coach).toBeInViewport();
  await coach.press("Enter");
  await expect(page.locator(".drive-follow strong")).toHaveText("ICE");
  await expect(page).toHaveURL(/#ice$/);
  await expect(coach).toBeInViewport();
  await expect(page.locator(".drive-follow")).not.toContainText("Wartet");
});

test("the keyboard can browse visible actors without tabbing through the crowd", async ({
  page,
}) => {
  await page.clock.setFixedTime(new Date(0));
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/?view=1621,781,4.5");
  const map = page.locator(".map-canvas");
  await expect(page.locator('[data-actor="ducks:mallard-1"]')).toBeInViewport();
  await map.press("Enter");
  const focused = map.locator("canvas:focus");
  await expect(focused).toBeInViewport();
  const first = await focused.elementHandle();
  await page.keyboard.press("ArrowRight");
  await expect(focused).toBeInViewport();
  expect(await first.evaluate((el) => el === document.activeElement)).toBe(false);
  await page.keyboard.press("Escape");
  await expect(map).toBeFocused();
  // Tabbing to a landmark can briefly move the map as Leaflet brings it into view.
  await page.keyboard.press("Tab");
  await expect(page.locator("canvas[data-map-actor]:focus")).toHaveCount(0);
});
