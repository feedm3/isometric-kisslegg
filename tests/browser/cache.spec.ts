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

  const image = page.locator('img[src$="/map/overview.webp"]');
  await expect(image).toBeVisible();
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
