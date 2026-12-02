import { expect, test } from "@playwright/test";

test("a stale open map offers a reload at the same scene after an asset disappears", async ({
  page,
}) => {
  const pointer = "**/atlas-release.json";
  let checks = 0;
  await page.route(pointer, (route) => {
    checks++;
    return route.fulfill({ json: { release: "027c9bc8-4097-4879-b3f3-76e39897c45b" } });
  });
  const missing = "**/map/party*.{png,bin}";
  await page.route(missing, (route) => route.fulfill({ status: 404, body: "" }));
  await page.goto("/#region");
  await expect(page.getByRole("button", { name: "Ganze Region zeigen" })).toBeEnabled();
  await expect(page.locator(".village-pin").first()).toBeVisible();
  expect(checks).toBe(0);
  await page.evaluate(() => {
    location.hash = "parkfest";
  });
  const reload = page.getByRole("button", { name: "Karte neu laden" });
  await expect(reload).toBeVisible();
  expect(checks).toBe(1);
  await page.unroute(missing);
  await page.unroute(pointer);
  await Promise.all([page.waitForEvent("load"), reload.click()]);
  await expect(page).toHaveURL(/#parkfest$/);
  await expect(page.locator("canvas.party-guest")).toHaveCount(50);
  await expect(reload).toHaveCount(0);
});

test("a temporarily missing scene retries on the same release", async ({ page, request }) => {
  const level = "**/map/party.bin";
  const checks: number[] = [];
  page.on("response", (response) => {
    if (new URL(response.url()).pathname === "/atlas-release.json") checks.push(response.status());
  });
  await page.route(level, (route) => route.fulfill({ status: 404, body: "" }));
  await page.goto("/#parkfest");
  const release = await request.get("/atlas-release.json");
  expect(release.headers()["cache-control"]).toContain("must-revalidate");
  await expect(page.locator('meta[name="atlas-release"]')).toHaveAttribute(
    "content",
    (await release.json()).release,
  );
  await expect(page.getByText("Das Parkfest konnte nicht geladen werden.")).toHaveCount(1);
  await expect.poll(() => checks).toEqual([200]);
  const reload = page.getByRole("button", { name: "Karte neu laden" });
  await expect(reload).toHaveCount(0);
  await page.getByRole("button", { name: "Ganze Region zeigen" }).click();
  await expect(page.locator("canvas.rural-coach:visible").first()).toBeInViewport();
  await page.unroute(level);
  await page.evaluate(() => {
    location.hash = "parkfest";
  });
  await expect(page.locator("canvas.party-guest")).toHaveCount(50);
  await expect(reload).toHaveCount(0);
});
