import { devices, expect, test } from "@playwright/test";
import atlas from "../../src/data/atlas.json";
import footprint from "../../src/data/footprint.json";
import { expectSameView, renderedView } from "./map-view";

const homeView = { x: 1871.71, y: 1100.26, scale: 2 ** (3.5 - atlas.nativeZoom) };

test("former restaurant links still frame the venue without opening a listing", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  const errors: string[] = [];
  page.on("response", (response) => {
    if (response.status() >= 400) errors.push(response.url());
  });
  await page.goto("/#ochsen");
  await expectSameView(page, { x: 2237, y: 1216, scale: 1 });
  await page.evaluate(() => {
    window.location.hash = "salvatore";
  });
  await expectSameView(page, { x: 7788, y: 3926, scale: 1 });
  await expect(page.locator("dialog[open]")).toHaveCount(0);
  expect(errors).toEqual([]);
});

test("arrows and zoom keys move the map without a first click or a second zoom step", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await expectSameView(page, homeView);
  const step = 80 / homeView.scale;
  await page.keyboard.press("ArrowRight");
  await expectSameView(page, { ...homeView, x: homeView.x + step });
  await page.keyboard.press("ArrowUp");
  await expectSameView(page, { ...homeView, x: homeView.x + step, y: homeView.y - step });
  await page.keyboard.press("ArrowLeft");
  await expectSameView(page, { ...homeView, y: homeView.y - step });
  await page.keyboard.press("ArrowDown");
  await expectSameView(page, homeView);
  await page.keyboard.press("Shift+Equal");
  await expectSameView(page, { ...homeView, scale: homeView.scale * Math.SQRT2 });
  await page.locator(".map-canvas").press("-");
  await expectSameView(page, homeView);
  await expect(page).toHaveURL((url) => url.searchParams.get("view")?.endsWith(",3.5") ?? false);
});

test("camera shortcuts leave the focused scene controls alone", async ({ page }) => {
  await page.goto("/#parkfest");
  await page.getByRole("button", { name: "Geheimtipps" }).click();
  const before = await renderedView(page);
  const village = page.getByRole("button", { name: "Dorfleben", exact: true });
  await village.press("Enter");
  await village.press("ArrowLeft");
  await village.press("-");
  await expect(village).toBeFocused();
  await expect(village).toHaveAttribute("aria-pressed", "true");
  await expectSameView(page, before);
  await expect(page).toHaveURL("/#parkfest");
});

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
  await page.getByRole("button", { name: "Optionen" }).click();
  await page.getByRole("button", { name: "Mein Standort" }).click();
  await expect(page.locator(".current-location")).toBeInViewport();
  await page.locator(".map-canvas").focus();
  await page.keyboard.press("Control+ArrowRight");
  await page.getByRole("button", { name: "Optionen" }).focus();
  await page.keyboard.press("ArrowRight");
  await page.getByRole("button", { name: "Vergrößern", exact: true }).click();
  await page.setViewportSize({ width: 980, height: 680 });
  await expect(page).toHaveURL(new URL("/?from=friend", page.url()).href);
  const response = await page.reload();
  expect(response?.url()).toBe(new URL("/?from=friend", page.url()).href);
  await expectSameView(page, homeView);
});

test("dragging towards the north-west corner stops over terrain before release", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/?view=-4400,-1600,1");
  const map = page.locator(".map-canvas");
  const box = await map.boundingBox();
  if (!box) throw Error("Missing viewport");
  await expect(page.locator(".leaflet-clouds-pane img")).toBeVisible();
  const start = await renderedView(page);
  await page.mouse.move(box.x + 80, box.y + 80);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width - 50, box.y + box.height - 80, { steps: 12 });
  const dragged = await renderedView(page);
  expect(dragged.x).toBeLessThan(start.x - 320);
  // A rectangular clamp would allow the empty corner well beyond the farms.
  expect(dragged.x + dragged.y).toBeGreaterThan(-8900);
  await page.mouse.up();
  await expect(page).toHaveURL(/view=/);
  await expect
    .poll(async () => (await renderedView(page)).x + (await renderedView(page)).y)
    .toBeGreaterThan(-8900);
});

test("releasing a two-finger pan does not flash beyond the north-west farms", async ({
  browser,
}) => {
  const context = await browser.newContext({
    ...devices["Pixel 7"],
    reducedMotion: "no-preference",
  });
  try {
    const page = await context.newPage();
    await page.goto("/?view=-4400,-1900,0.5");
    await expect(page.locator(".leaflet-tile-loaded").first()).toBeVisible();
    const session = await context.newCDPSession(page);
    const touch = (type: "touchStart" | "touchMove" | "touchEnd", x: number, y: number) =>
      session.send("Input.dispatchTouchEvent", {
        type,
        touchPoints:
          type === "touchEnd"
            ? []
            : [
                { x, y, id: 0 },
                { x: x + 90, y, id: 1 },
              ],
      });
    await touch("touchStart", 45, 210);
    await touch("touchMove", 115, 295);
    await touch("touchMove", 240, 555);
    await expect.poll(async () => (await renderedView(page)).y).toBeLessThan(-2150);
    await touch("touchEnd", 0, 0);
    // Sample the transition itself. A final settled view misses a bounce back from empty sky.
    const minimum = await page
      .locator('img[src$="/map/region-overview.webp"]')
      .evaluate(async (image, [west, north, east]) => {
        const pane = image.closest(".map-canvas")?.getBoundingClientRect();
        if (!pane) throw Error("Missing viewport");
        const start = performance.now();
        let min = Infinity;
        do {
          await new Promise(requestAnimationFrame);
          const box = image.getBoundingClientRect();
          const scale = box.width / (east - west);
          min = Math.min(
            min,
            west +
              north +
              (pane.x + pane.width / 2 - box.x + pane.y + pane.height / 2 - box.y) / scale,
          );
        } while (performance.now() - start < 550);
        return min;
      }, footprint.bounds);
    expect(minimum).toBeGreaterThan(-8900);
  } finally {
    await context.close();
  }
});
