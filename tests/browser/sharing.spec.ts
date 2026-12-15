import { expect, test } from "@playwright/test";
import { siteUrl } from "../../src/lib/site";

const immutable = "public, max-age=31536000, immutable";

test("a shared link previews with the atlas title, description and a real picture", async ({
  page,
  request,
}) => {
  await page.goto("/?view=7400,7700,4#bahnhof");
  await expect(page.locator("html")).toHaveAttribute("lang", "de");
  await expect(page).toHaveTitle("Kißlegg · Isometrischer Ortsatlas");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(
    "Kißlegg · Isometrischer Ortsatlas",
  );
  // The narrowest phones have no room to print it, yet a screen reader still announces it.
  await page.setViewportSize({ width: 360, height: 740 });
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(
    "Kißlegg · Isometrischer Ortsatlas",
  );
  expect(
    await page.locator("h1").evaluate((node) => node.getBoundingClientRect().width),
  ).toBeLessThanOrEqual(1);
  // Every view and scene is the same document for a search engine.
  await expect(page.locator('link[rel="canonical"]')).toHaveAttribute("href", siteUrl);
  const content = (name: string) =>
    page.locator(`meta[property="${name}"], meta[name="${name}"]`).getAttribute("content");
  expect(await content("og:title")).toBe("Kißlegg · Isometrischer Ortsatlas");
  expect(await content("og:description")).toBe(await content("description"));
  expect(await content("og:locale")).toBe("de_DE");
  expect(await content("twitter:card")).toBe("summary_large_image");
  const picture = await content("og:image");
  expect(await content("twitter:image")).toBe(picture);
  // Crawlers need the absolute address. The preview serves the same path.
  expect(picture?.startsWith(`${siteUrl}/_atlas/`)).toBe(true);
  const image = await request.get(new URL(picture ?? "").pathname);
  expect(image.status()).toBe(200);
  expect(image.headers()["content-type"]).toBe("image/jpeg");
  expect(image.headers()["cache-control"]).toBe(immutable);
  const size = await page.evaluate(
    async (source) => {
      const picture = new Image();
      picture.src = source;
      await picture.decode();
      return [picture.naturalWidth, picture.naturalHeight];
    },
    new URL(picture ?? "").pathname,
  );
  expect(size).toEqual([
    Number(await content("og:image:width")),
    Number(await content("og:image:height")),
  ]);
  expect(size).toEqual([1200, 630]);
});

test("icons and the install manifest are versioned, crawler files sit at the root", async ({
  page,
  request,
}) => {
  await page.goto("/");
  for (const rel of ["icon", "apple-touch-icon", "manifest"]) {
    const href = await page.locator(`link[rel="${rel}"]`).getAttribute("href");
    expect(href, rel).toMatch(/^\/_atlas\/[a-f0-9]+\/map\/brand\//);
    const response = await request.get(href ?? "");
    expect(response.status(), rel).toBe(200);
    expect(response.headers()["cache-control"], rel).toBe(immutable);
  }
  const address = (await page.locator('link[rel="manifest"]').getAttribute("href")) ?? "";
  const manifest = await (await request.get(address)).json();
  expect(manifest.lang).toBe("de");
  expect(new URL(manifest.start_url, page.url()).pathname).toBe("/");
  for (const icon of manifest.icons) {
    const url = new URL(icon.src, new URL(address, page.url())).pathname;
    const size = await page.evaluate(async (source) => {
      const image = new Image();
      image.src = source;
      await image.decode();
      return `${image.naturalWidth}x${image.naturalHeight}`;
    }, url);
    if (icon.sizes !== "any") expect(size, icon.src).toBe(icon.sizes);
    expect((await request.head(url)).headers()["content-type"], icon.src).toBe(icon.type);
  }

  const robots = await request.get("/robots.txt");
  expect(robots.status()).toBe(200);
  expect(await robots.text()).toContain(`Sitemap: ${siteUrl}/sitemap.xml`);
  expect(await robots.text()).not.toMatch(/^Disallow: \//m);
  const sitemap = await request.get("/sitemap.xml");
  expect(sitemap.headers()["content-type"]).toContain("xml");
  expect(await sitemap.text()).toContain(`<loc>${siteUrl}/</loc>`);
  const favicon = await request.get("/favicon.ico");
  expect(favicon.status()).toBe(200);
  // An ICO directory starts with reserved 0, type 1.
  expect([...(await favicon.body()).subarray(0, 4)]).toEqual([0, 0, 1, 0]);
  expect(favicon.headers()["cache-control"]).toBe("public, max-age=86400");
});
