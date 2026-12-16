import { expect, test } from "@playwright/test";

test("the western gate switches to local detail and keeps its overview on failure", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  const requested: string[] = [];
  page.on("request", (request) => {
    if (request.url().includes("/map/spital-wall/")) requested.push(request.url());
  });
  await page.goto("/#segelflug");
  await page.waitForLoadState("networkidle");
  expect(requested).toEqual([]);

  const base = page.locator('img[src$="/spital-wall/base.webp"]');
  const detail = page.locator('img.scene-decor-tile[src*="/spital-wall/"]');
  await page.goto("/#spitalmauer");
  await expect(base).toBeInViewport();
  await expect(detail).toHaveCount(0);
  await page.goto("/?view=344,5397,7");
  await expect(detail.first()).toBeVisible();
  await expect(base).toBeHidden();
  expect(await detail.count()).toBeLessThan(5);
  expect(requested.every((url) => /\/_atlas\/[a-f0-9]+\/map\//.test(url))).toBe(true);

  await page.route("**/map/spital-wall/*_*.webp", (route) => route.abort());
  await page.reload();
  await page.waitForLoadState("networkidle");
  await expect(base).toBeInViewport();
  await expect(detail).toHaveCount(0);
});
