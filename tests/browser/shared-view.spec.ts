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

test("the homepage and incomplete camera links open the default view", async ({ page }) => {
  for (const path of ["/", "/?view=,100,4"]) {
    await page.goto(path);
    await expectSameView(page, homeView);
  }
  await page.goto("/?view=2300,1225,4#palace");
  await expect(page.getByRole("heading", { name: "Neues Schloss" })).toBeVisible();
  await expectSameView(page, { x: atlas.points.palace[0], y: atlas.points.palace[1], scale: 1 });
});

test("former atlas destinations open the region and preserve unrelated link parameters", async ({
  page,
}) => {
  for (const oldLink of ["#cafe-fatima", "#immenried-verkehr", "&view=-10040,1200,3"]) {
    await page.goto(`/?from=friend${oldLink}`);
    await expect(page).toHaveURL(new URL("/?from=friend#region", page.url()).href);
    await expect(page.locator(".village-pin")).toHaveCount(4);
  }
  await page.evaluate(() => {
    location.hash = "hofgut-farny";
  });
  await expect(page).toHaveURL(new URL("/?from=friend#region", page.url()).href);
  await page.goto("/?from=friend&view=12000,-4600,3");
  await expect(page.locator('img[src$="/map/clouds.webp"]')).toBeVisible();
  const camera = await renderedView(page);
  expect(camera.x).toBeCloseTo(12000, 0);
  expect(camera.y).toBeCloseTo(-4600, 0);
  await expect(page).toHaveURL(/view=12000,-4600,3$/);
});

test("Back restores a shared northern view after following a place link", async ({ page }) => {
  await page.goto("/?view=1086,-42,3.5");
  const shared = { x: 1086, y: -42, scale: Math.SQRT2 };
  await expectSameView(page, shared);
  await page.evaluate(() => {
    window.location.hash = "palace";
  });
  await expect(page.getByRole("heading", { name: "Neues Schloss" })).toBeVisible();
  const [x, y] = atlas.points.palace;
  await expectSameView(page, { x, y, scale: shared.scale });
  await page.goBack();
  await expectSameView(page, shared);
  await page.locator(".map-canvas").focus();
  await page.keyboard.press("ArrowRight");
  // Restoring the view can reserialize the URL before the keyboard pan settles.
  await expect
    .poll(() => Number(new URL(page.url()).searchParams.get("view")?.split(",")[0]))
    .toBeGreaterThan(shared.x + 20);
  const moved = await renderedView(page);
  expect(moved.x).toBeGreaterThan(shared.x + 20);
  await page.reload();
  await expectSameView(page, moved);
});

test("a phone's zoom button produces a link that opens at desktop size", async ({
  page,
  browser,
  browserName,
  baseURL,
}) => {
  const phone = await browser.newContext(
    devices[browserName === "webkit" ? "iPhone 13" : "Pixel 7"],
  );
  try {
    const mobile = await phone.newPage();
    await mobile.goto(new URL("/?view=1086,-42,3.5", baseURL).href);
    const original = { x: 1086, y: -42, scale: Math.SQRT2 };
    await expectSameView(mobile, original);
    const url = mobile.url();
    await mobile.getByRole("button", { name: "Vergrößern", exact: true }).tap();
    await expect.poll(() => mobile.url()).not.toBe(url);
    const zoomed = { ...original, scale: 2 };
    await expectSameView(mobile, zoomed);
    await page.goto(mobile.url());
    await expectSameView(page, zoomed);
  } finally {
    await phone.close();
  }
});

test("a larger screen keeps the phone's framing at the western map edge", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/?view=-8000,6000,3");
  const edge = { x: -8000, y: 6000, scale: 1 };
  await expectSameView(page, edge);
  const link = page.url();
  await page.setViewportSize({ width: 1440, height: 900 });
  await expectSameView(page, edge);
  await page.goto(link);
  await expectSameView(page, edge);
  await page.goto("/?view=4608,2560,-3");
  await expectSameView(page, { x: 4608, y: 2560, scale: 1 / 64 });
});

test("named navigation from a phone's low zoom stays on the destination", async ({ page }) => {
  for (const target of ["palace", "region"]) {
    await page.goto("/?view=1100,1200,-3");
    await expectSameView(page, { x: 1100, y: 1200, scale: 1 / 64 });
    await page
      .getByRole("button", {
        name: target === "palace" ? "Neues Schloss Barockschloss" : "Ganze Region zeigen",
      })
      .click();
    // Allow Leaflet's 250 ms zoom transition and the settled-view URL write to finish.
    await page.waitForTimeout(500);
    expect(new URL(page.url()).hash).toBe(`#${target}`);
    expect(new URL(page.url()).searchParams.has("view")).toBe(false);
    if (target === "palace") {
      await expectSameView(page, {
        x: atlas.points.palace[0],
        y: atlas.points.palace[1],
        scale: 1,
      });
    } else {
      await expect(page.locator(".village-pin")).toHaveCount(4);
    }
  }
});

test("narrowing the viewport and zooming out keep the shared edge centered", async ({ page }) => {
  const edge = { x: -8000, y: 6000, scale: 1 };
  await page.goto("/?view=-8000,6000,3");
  await expectSameView(page, edge);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.waitForTimeout(500);
  await expectSameView(page, edge);
  await page.setViewportSize({ width: 1440, height: 900 });
  await expectSameView(page, edge);
  await page.getByRole("button", { name: "Verkleinern", exact: true }).click();
  await expectSameView(page, { ...edge, scale: Math.SQRT1_2 });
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
  await page.waitForTimeout(500);
  const response = await page.reload();
  expect(response?.url()).toBe(new URL("/?from=friend", page.url()).href);
  await expectSameView(page, homeView);
});

test("the overview replaces the shared camera on a throttled browser", async ({
  page,
  browserName,
}) => {
  test.skip(browserName !== "chromium", "CPU throttling uses the Chrome DevTools Protocol");
  const session = await page.context().newCDPSession(page);
  await session.send("Emulation.setCPUThrottlingRate", { rate: 6 });
  await page.goto("/?from=friend&view=1086,-42,3.5");
  await page.getByRole("button", { name: "Kißlegg – zur Kartenübersicht" }).click();
  await expect.poll(() => new URL(page.url()).searchParams.get("view")).toMatch(/^1920,1470,/);
  const overview = await renderedView(page);
  await page.waitForTimeout(500);
  await page.reload();
  await expectSameView(page, overview);
});

test("a keyboard zoom beyond the limit keeps panning inside the shared atlas", async ({ page }) => {
  await page.goto("/?view=4608,2560,-3");
  await expectSameView(page, { x: 4608, y: 2560, scale: 1 / 64 });
  await page.locator(".map-canvas").focus();
  await page.keyboard.press("Shift+-");
  for (let i = 0; i < 8; i++) await page.keyboard.press("ArrowLeft");
  await page.waitForTimeout(500);
  const view = await renderedView(page);
  expect(view.x).toBeGreaterThanOrEqual(footprint.bounds[0]);
  const link = page.url();
  await page.goto(link);
  await expectSameView(page, view);
});
