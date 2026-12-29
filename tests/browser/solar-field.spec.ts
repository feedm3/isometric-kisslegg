import { devices, expect, type Response, test } from "@playwright/test";
import { touch } from "./pinch";

test("the solar park upgrades small overviews only after decoding", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.addInitScript(() => {
    const release = new Promise<void>((resolve) =>
      window.addEventListener("solar-decoded", () => resolve(), { once: true }),
    );
    const decode = HTMLImageElement.prototype.decode;
    HTMLImageElement.prototype.decode = async function () {
      await decode.call(this);
      if (this.src.endsWith("/solar-field/overview-2.webp")) {
        document.documentElement.dataset.solar = "pending";
        await release;
      }
    };
  });
  const requests: string[] = [];
  page.on("request", (request) => {
    const file = request.url().split("/map/solar-field/")[1];
    if (file) requests.push(file);
  });
  await page.goto("/?view=7606,1230,1");
  const picture = page.locator('img.scene-base-decor[src*="/solar-field/"]');
  await expect(picture).toBeInViewport();
  await expect(picture).toHaveAttribute("src", /\/overview-4\.webp$/);
  expect(requests).toEqual(["overview-4.webp"]);
  const size = () =>
    picture.evaluate((img: HTMLImageElement) => [img.naturalWidth, img.naturalHeight]);
  expect(await size()).toEqual([250, 256]);

  const zoomIn = page.getByRole("button", { name: "Vergrößern", exact: true });
  await zoomIn.click();
  await expect(page.locator("html")).toHaveAttribute("data-solar", "pending");
  await expect(picture).toHaveAttribute("src", /\/overview-4\.webp$/);
  await page.evaluate(() => window.dispatchEvent(new Event("solar-decoded")));
  await expect(picture).toHaveAttribute("src", /\/overview-2\.webp$/);
  expect(await size()).toEqual([500, 511]);
  await zoomIn.click();
  await expect(page).toHaveURL((url) => url.searchParams.get("view")?.endsWith(",2") === true);
  expect(requests).toEqual(["overview-4.webp", "overview-2.webp"]);
  await zoomIn.click();
  await expect(picture).toHaveAttribute("src", /\/base\.webp$/);
  expect(await size()).toEqual([1998, 2044]);
  expect(requests).toEqual(["overview-4.webp", "overview-2.webp", "base.webp"]);
});

test.describe("reduced motion on Android", () => {
  const { viewport, deviceScaleFactor, isMobile, hasTouch } = devices["Pixel 7"];
  test.use({ viewport, deviceScaleFactor, isMobile, hasTouch, reducedMotion: "reduce" });

  test("an exact pinch snap restores the detailed solar park", async ({ page }) => {
    await page.goto("/?view=7728.5,869,5");
    const tiles = page.locator('img.scene-decor-tile[src*="/solar-field/"]:visible');
    await expect(tiles.first()).toBeVisible();
    const initial = await tiles.count();
    await touch(page, "touchstart", 150);
    await touch(page, "touchmove", 75);
    const base = page.locator('img[src$="/solar-field/base.webp"]');
    await expect(base).toBeInViewport();
    // The preview must not show through the translucent detail tiles.
    const underTile = await base.evaluate((image) => {
      image.style.pointerEvents = "auto";
      const tiles = document.querySelectorAll('img.scene-decor-tile[src*="/solar-field/"]');
      const covered = [...tiles].some((tile) => {
        const { x, y, width, height } = tile.getBoundingClientRect();
        return document.elementsFromPoint(x + width / 2, y + height / 2).includes(image);
      });
      image.style.pointerEvents = "";
      return covered;
    });
    expect(underTile).toBe(false);
    // Resizing fires moveend even though the fingers have not lifted.
    await page.setViewportSize({ width: viewport.width, height: viewport.height - 60 });
    await page.evaluate(
      () => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve))),
    );
    await expect(base).toBeInViewport();
    await expect(tiles).toHaveCount(initial);
    await touch(page, "touchend", 0);
    await expect.poll(() => tiles.count()).toBeGreaterThan(initial);
  });
});

test("the solar park loads locally and shows the module grid at maximum zoom", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  const responses: Response[] = [];
  page.on("response", (response) => {
    if (response.url().includes("/map/solar-field/")) responses.push(response);
  });
  const base = page.locator('img[src$="/solar-field/base.webp"]');
  const detail = page.locator('img.scene-decor-tile[src*="/solar-field/"]');

  await page.goto("/");
  await page.waitForLoadState("networkidle");
  expect(responses).toEqual([]);

  await page.goto("/#solarpark");
  await expect(base).toBeInViewport();
  await expect(detail).toHaveCount(0);
  expect((await responses[0].body()).length).toBeLessThan(280_000);

  await page.goto("/?view=7606,1230,8");
  await expect(detail.first()).toBeVisible();
  await expect(base).toBeHidden();
  await page.waitForLoadState("networkidle");
  const tiles = responses.filter((r) => !r.url().endsWith("/base.webp"));
  expect(tiles.length).toBeLessThanOrEqual(4);
  expect(responses.every((r) => /\/_atlas\/[a-f0-9]+\/map\//.test(r.url()))).toBe(true);
  for (const tile of tiles) expect((await tile.body()).length).toBeLessThan(60_000);

  // Count the glass and the lighter aluminium rails in the visible crop.
  const [glass, rails] = await detail.evaluateAll((images) => {
    const canvas = document.createElement("canvas");
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;
    const context = canvas.getContext("2d");
    if (!context) throw Error("Missing 2D context");
    context.imageSmoothingEnabled = false;
    for (const image of images) {
      const box = image.getBoundingClientRect();
      context.drawImage(image as HTMLImageElement, box.x, box.y, box.width, box.height);
    }
    const { data } = context.getImageData(0, 0, canvas.width, canvas.height);
    let glass = 0;
    let rails = 0;
    for (let i = 0; i < data.length; i += 4) {
      if (data[i + 3] < 240) continue;
      if (data[i + 2] > data[i] + 35) glass++;
      if (data[i] > 120 && data[i + 2] > data[i] + 20) rails++;
    }
    return [glass, rails];
  });
  expect(glass).toBeGreaterThan(100_000);
  expect(rails).toBeGreaterThan(5_000);

  await page.route("**/map/solar-field/*_*.webp", (route) => route.abort());
  await page.reload();
  await page.waitForLoadState("networkidle");
  await expect(base).toBeInViewport();
  await expect(detail).toHaveCount(0);
});
