import { devices, expect, test } from "@playwright/test";
import neighbourhood from "../../src/data/neighbourhood.json";
import drives from "../../src/data/resident-drives.json";
import { car, painted, residents, stopTime, toggleMotion } from "./neighbourhood-helpers";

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

test("the party animates at inspection zoom and stays put while paused", async ({ page }, info) => {
  await stopTime(page);
  const party = neighbourhood.find((group) => group.id === "gartenfest");
  if (!party) throw Error("Missing garden party");
  await page.goto(`/?view=${party.point.join(",")},6`);
  const guests = page.locator(`${residents}[data-route^="gartenfest-"]`);
  await expect
    .poll(async () => {
      await page.clock.runFor(64);
      return painted(guests);
    })
    .toBe(true);
  await page.waitForLoadState("networkidle");
  const poses = () =>
    guests.evaluateAll((nodes) =>
      nodes.map((node) => {
        const sprite = node as HTMLCanvasElement;
        return [sprite.style.transform, sprite.toDataURL()];
      }),
    );
  await page.clock.runFor(128);
  const first = await poses();
  await page.clock.runFor(500);
  expect(await poses()).toEqual(first);
  await toggleMotion(page);
  await page.clock.runFor(600);
  expect(await poses()).not.toEqual(first);
  await page.screenshot({ path: info.outputPath("garden-party-retina.png") });
  await guests.first().tap();
  // The centre of a guest's canvas can be transparent between poses.
  // Let the enlarged touch target finish checking for a second tap.
  await page.clock.runFor(250);
  await expect(page).toHaveURL(/#gartenfest$/);
  const caption = page.locator(".discovery-caption");
  await expect(caption).toContainText(party.title);
  await caption.getByRole("button", { name: "Szenentitel schließen" }).tap();
  await expect(caption).toHaveCount(0);
});

test("a map tap follows a car and survives zooming, then closes in place", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  // The drive passes behind buildings. Tap on a clear stretch of the route.
  await page.clock.setFixedTime(new Date(0));
  const drive = drives.find((d) => d.id === "besuch-beim-gartenfest");
  if (!drive) throw Error("Missing neighbour visit");
  await page.goto(`/#${drive.id}`);
  const selected = page.locator(car(drive.id));
  const close = page.getByRole("button", { name: "Verfolgung beenden" });
  await expect(selected).toBeInViewport();
  await close.tap();
  await expect(close).toHaveCount(0);
  await expect.poll(() => painted(selected)).toBe(true);
  await selected.tap();
  await expect(close).toBeVisible();
  await expect(page).toHaveURL(new RegExp(`#${drive.id}$`));
  await page.getByRole("button", { name: "Verkleinern", exact: true }).tap();
  await expect(page.getByRole("button", { name: "Vergrößern", exact: true })).toBeEnabled();
  await expect(selected).toBeInViewport();
  await expect(close).toBeVisible();
  await close.tap();
  const transform = await page.locator(".leaflet-map-pane").getAttribute("style");
  await page.waitForLoadState("networkidle");
  expect(await page.locator(".leaflet-map-pane").getAttribute("style")).toBe(transform);
});
