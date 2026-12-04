import { devices, expect, type Page, test } from "@playwright/test";
import atlas from "../../src/data/atlas.json";
import footprint from "../../src/data/footprint.json";

const homeView = { x: 1838.51, y: 1016.47, scale: 2 ** (3.75 - atlas.nativeZoom) };

// Measure the artwork under the center of the actual map pane, independently of the URL.
async function renderedView(page: Page) {
  return page
    .locator('img[src$="/map/region-overview.webp"]')
    .evaluate((image, [west, north, east]) => {
      const art = image.getBoundingClientRect();
      const pane = image.closest(".map-canvas")?.getBoundingClientRect();
      if (!pane) throw Error("Map pane missing");
      const scale = art.width / (east - west);
      return {
        x: west + (pane.x + pane.width / 2 - art.x) / scale,
        y: north + (pane.y + pane.height / 2 - art.y) / scale,
        scale,
      };
    }, footprint.bounds);
}

async function expectSameView(page: Page, expected: Awaited<ReturnType<typeof renderedView>>) {
  await expect(page.locator(".leaflet-tile-loaded").first()).toBeVisible();
  await expect
    .poll(async () => {
      const view = await renderedView(page);
      if (Math.abs(view.scale - expected.scale) > 0.001) return Infinity;
      return Math.hypot(view.x - expected.x, view.y - expected.y) * expected.scale;
    })
    .toBeLessThan(2);
}

test("Back restores a shared northern view after following a place link", async ({ page }) => {
  await page.goto("/?view=1086,-42,3.5");
  const shared = { x: 1086, y: -42, scale: Math.SQRT2 };
  await expectSameView(page, shared);
  await page.evaluate(() => {
    window.location.hash = "palace";
  });
  await expect(page.getByRole("heading", { name: "Neues Schloss" })).toBeVisible();
  const [palaceX, palaceY] = atlas.points.palace;
  await expectSameView(page, { x: palaceX, y: palaceY, scale: shared.scale });
  await page.goBack();
  await expectSameView(page, shared);
  await page.locator(".map-canvas").focus();
  await page.keyboard.press("ArrowRight");
  // Restoring the view can reserialize the URL before the keyboard pan settles.
  await expect
    .poll(() => Number(new URL(page.url()).searchParams.get("view")?.split(",")[0]))
    .toBeGreaterThan(shared.x + 20);
  const [x, y] = (new URL(page.url()).searchParams.get("view") ?? "").split(",").map(Number);
  const moved = { x, y, scale: shared.scale };
  await expectSameView(page, moved);
  await page.reload();
  await expectSameView(page, moved);
});

test("a desktop drag and wheel zoom share the same center with a phone, and touch gestures share it back", async ({
  page,
  browser,
}) => {
  await page.goto("/?from=friend#palace");
  await expect(page.getByRole("heading", { name: "Neues Schloss" })).toBeVisible();
  const historyLength = await page.evaluate(() => history.length);
  const initialView = await renderedView(page);
  await page.mouse.move(350, 370);
  await page.mouse.wheel(0, -70);
  await expect
    .poll(async () => (await renderedView(page)).scale)
    .toBeGreaterThan(initialView.scale);
  await expect(page).toHaveURL(/view=/);
  const zoomedUrl = page.url();
  await page.mouse.down();
  await page.mouse.move(520, 460, { steps: 12 });
  await page.mouse.up();
  await expect.poll(() => page.url()).not.toBe(zoomedUrl);
  await expect(page.getByRole("list", { name: "Szenen", exact: true })).toBeVisible();
  const desktopLink = page.url();
  expect(new URL(desktopLink).searchParams.get("from")).toBe("friend");
  expect(await page.evaluate(() => history.length)).toBe(historyLength);
  const desktopView = await renderedView(page);

  const phone = await browser.newContext({ ...devices["Pixel 7"] });
  try {
    const mobile = await phone.newPage();
    await mobile.goto(desktopLink);
    await expectSameView(mobile, desktopView);
    const session = await phone.newCDPSession(mobile);
    const touch = (type: "touchStart" | "touchMove" | "touchEnd", xs: number[], y: number) =>
      session.send("Input.dispatchTouchEvent", {
        type,
        touchPoints: xs.map((x, id) => ({ x, y, id })),
      });
    await touch("touchStart", [135, 235], 300);
    await touch("touchMove", [115, 255], 300);
    await touch("touchMove", [95, 275], 300);
    await touch("touchEnd", [], 300);
    await expect
      .poll(async () => (await renderedView(mobile)).scale)
      .toBeGreaterThan(desktopView.scale * 1.4);
    await expect.poll(() => mobile.url()).not.toBe(desktopLink);
    const pinchLink = mobile.url();
    await touch("touchStart", [150], 275);
    await touch("touchMove", [185], 315);
    await touch("touchMove", [230], 350);
    await touch("touchEnd", [], 350);
    await expect.poll(() => mobile.url()).not.toBe(pinchLink);
    const mobileView = await renderedView(mobile);
    const mobileLink = mobile.url();
    await page.goto(mobileLink);
    await expectSameView(page, mobileView);
    await mobile.reload();
    await expectSameView(mobile, mobileView);
    await mobile.setViewportSize({ width: 850, height: 393 });
    await expectSameView(mobile, mobileView);
  } finally {
    await phone.close();
  }
});

test("locating keeps the device fix out of copied and reloaded URLs", async ({ page, context }) => {
  await context.grantPermissions(["geolocation"]);
  await context.setGeolocation({ longitude: 9.881945, latitude: 47.788673 });
  await page.goto("/?from=friend&view=1086,-42,3.5");
  await page.getByRole("button", { name: "Mein Standort" }).click();
  await expect(page.locator(".current-location")).toBeInViewport();
  await page.locator(".map-canvas").focus();
  await page.keyboard.press("Control+ArrowRight");
  await page.locator(".atlas-pin").first().focus();
  await page.keyboard.press("ArrowRight");
  await page.getByRole("button", { name: "Vergrößern", exact: true }).click();
  await page.setViewportSize({ width: 980, height: 680 });
  await expect(page).toHaveURL(new URL("/?from=friend", page.url()).href);
  const response = await page.reload();
  expect(response?.url()).toBe(new URL("/?from=friend", page.url()).href);
  await expectSameView(page, homeView);
});
