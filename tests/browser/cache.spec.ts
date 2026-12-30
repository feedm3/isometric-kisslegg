import { expect, test } from "@playwright/test";
import { version } from "../../package.json";

test("the export revalidates HTML, caches versioned artwork and never caches missing assets", async ({
  page,
  request,
}) => {
  const html = await page.goto("/");
  await expect(page.locator("header")).not.toContainText(version);
  await page.getByRole("button", { name: "Über die Karte" }).click();
  const release = page.getByRole("dialog").locator(".atlas-version");
  await expect(release).toBeVisible();
  await expect(release).toContainText(`Version ${version} · `);
  await page.keyboard.press("Escape");
  expect(html?.headers()["cache-control"]).toContain("must-revalidate");
  const etag = html?.headers().etag;
  if (!etag) throw Error("Missing document ETag");
  const conditional = await request.get("/", { headers: { "If-None-Match": etag } });
  expect(conditional.status()).toBe(304);

  // The opening tiles cover this painting until the camera first moves.
  const image = page.locator('img[src$="/map/overview.webp"]');
  await expect(image).toBeAttached();
  const url = await image.evaluate((node: HTMLImageElement) => node.src);
  expect(new URL(url).pathname).toMatch(/^\/_atlas\/[a-f0-9]+\/map\//);
  const artwork = await request.head(url);
  expect(artwork.status()).toBe(200);
  expect(artwork.headers()["cache-control"]).toBe("public, max-age=31536000, immutable");

  for (const path of [
    "/_atlas/removed/map/station/trains.pack",
    "/_next/static/chunks/missing.js",
  ]) {
    const missing = await request.get(path);
    expect(missing.status()).toBe(404);
    expect(missing.headers()["cache-control"]).toBe("no-store");
  }
});

test("the published region keeps the fringe but skips sky and tiles covered by town", async ({
  page,
  request,
}) => {
  const tile = page.waitForResponse((response) => response.url().includes("/map/region/"));
  await page.goto("/#region");
  const base = (await tile).url().split("/map/region/")[0];
  expect((await request.head(`${base}/map/region/1/-9/3.webp`)).status()).toBe(200);
  expect((await request.head(`${base}/map/region/1/-10/3.webp`)).status()).toBe(404);
  // At level 1 the town has its own raster. At level 0 the regional tile is essential.
  expect((await request.head(`${base}/map/region/1/0/0.webp`)).status()).toBe(404);
  expect((await request.head(`${base}/map/region/0/0/0.webp`)).status()).toBe(200);
});

test("Eggen opens without a cold start of the regional traffic simulator", async ({ page }) => {
  const traffic: string[] = [];
  page.on("request", (req) => {
    if (req.url().includes("/map/road-life/")) traffic.push(req.url());
  });
  await page.goto("/?view=11822,7577,5");
  await expect(page.locator(".leaflet-tile-loaded").first()).toBeAttached();
  await page.waitForLoadState("networkidle");
  expect(traffic).toEqual([]);
});

test("town detail shares an immutable download and decodes each original tile", async ({
  page,
  request,
}) => {
  const bundle = page.waitForResponse("**/map/5/28/7.bundle");
  await page.goto("/?view=1838,1016,5");
  const response = await bundle;
  expect(response.status()).toBe(200);
  expect(response.headers()["cache-control"]).toBe("public, max-age=31536000, immutable");
  const url = new URL(response.url());
  expect(url.pathname).toMatch(/^\/_atlas\/[a-f0-9]+\/map\/5\/28\/7\.bundle$/);
  for (const y of [14, 15]) {
    const tile = page.locator(`.leaflet-tile-loaded img[data-tile="5/28/${y}.webp"]`);
    await expect(tile).toBeInViewport();
    expect(await tile.evaluate((image: HTMLImageElement) => image.naturalWidth)).toBe(512);
    expect((await request.head(new URL(`${y}.webp`, url).href)).status()).toBe(404);
  }
  expect(await page.evaluate((path) => performance.getEntriesByName(path).length, url.href)).toBe(
    1,
  );
});

test("large neighbours in a town strip arrive as separate immutable images", async ({
  page,
  request,
}) => {
  const rows = [22, 23];
  const downloads = rows.map((row) => page.waitForResponse(`**/map/5/30/${row}.webp`));
  await page.goto("/?view=1952,1472,5");
  const responses = await Promise.all(downloads);
  const strip = new URL(".", responses[0].url());
  expect(strip.pathname).toMatch(/^\/_atlas\/[a-f0-9]+\/map\/5\/30\/$/);
  for (const [i, response] of responses.entries()) {
    expect(response.status()).toBe(200);
    expect(response.headers()["cache-control"]).toContain("immutable");
    expect(response.url()).toBe(new URL(`${rows[i]}.webp`, strip).href);
    const tile = page.locator(`.leaflet-tile-loaded img[data-tile="5/30/${rows[i]}.webp"]`);
    await expect(tile).toBeInViewport();
    expect(await tile.evaluate((image: HTMLImageElement) => image.naturalWidth)).toBe(512);
  }
  expect((await request.head(new URL("11.bundle", strip).href)).status()).toBe(404);
  expect((await request.head(new URL("../28/7.bundle", strip).href)).status()).toBe(200);
});
