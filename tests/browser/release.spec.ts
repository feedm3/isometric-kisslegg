import { expect, test } from "@playwright/test";

test("a stale open map offers a reload at the same scene after an asset disappears", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  const pointer = "**/atlas-release.json";
  let checks = 0;
  await page.route(pointer, (route) => {
    checks++;
    return route.fulfill({ json: { release: "027c9bc8-4097-4879-b3f3-76e39897c45b" } });
  });
  const missing = "**/map/party*.{webp,bin}";
  await page.route(missing, (route) => route.fulfill({ status: 404, body: "" }));
  await page.goto("/#region");
  await expect(page.locator(".village-pin").first()).toBeVisible();
  expect(checks).toBe(0);
  await page.evaluate(() => {
    location.hash = "parkfest";
  });
  const reload = page.getByRole("button", { name: "Karte neu laden" });
  await expect(reload).toBeVisible();
  expect(checks).toBe(1);
  await page.getByRole("button", { name: "Entdecken", exact: true }).click();
  await page.keyboard.press("Shift+Tab");
  await expect(reload).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(page.getByRole("button", { name: "Entdecken schließen" })).toBeFocused();
  await page.unroute(missing);
  await page.unroute(pointer);
  await Promise.all([page.waitForEvent("load"), reload.click()]);
  await expect(page).toHaveURL(/#parkfest$/);
  await expect(page.locator("canvas.party-guest")).toHaveCount(50);
  await expect(reload).toHaveCount(0);
});

test("a temporarily missing scene retries on the same release", async ({ page, request }) => {
  await page.clock.setFixedTime(new Date("2026-01-01T10:00:00Z"));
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
  await page.evaluate(() => {
    location.hash = "region";
  });
  await expect(page.locator("canvas.rural-coach:visible").first()).toBeInViewport();
  await expect(page.getByText("Das Parkfest konnte nicht geladen werden.")).toHaveCount(0);
  await page.unroute(level);
  await page.evaluate(() => {
    location.hash = "parkfest";
  });
  await expect(page.locator("canvas.party-guest")).toHaveCount(50);
  await expect(reload).toHaveCount(0);
});

test("a scene that fails after leaving stays silent", async ({ page }) => {
  const held = Promise.withResolvers<void>();
  const requested = page.waitForRequest("**/map/party.bin");
  await page.route("**/map/party.bin", async (route) => {
    await held.promise;
    await route.fulfill({ status: 503, body: "" });
  });
  try {
    await page.goto("/#parkfest", { waitUntil: "domcontentloaded" });
    await requested;
    await page.goto("/#region");
    await expect(page.locator("canvas.rural-coach:visible").first()).toBeInViewport();
    const checked = page.waitForResponse("**/atlas-release.json");
    held.resolve();
    await checked;
    const errors = page.locator(".scene-errors");
    await expect(errors).toBeEmpty();
    const retry = page.waitForRequest("**/map/party.bin");
    const resume = Promise.withResolvers<void>();
    let attempts = 0;
    await page.route("**/map/party.bin", async (route) => {
      attempts++;
      await resume.promise;
      await route.continue();
    });
    try {
      await page.goto("/#parkfest");
      await retry;
      await page.goto("/#region");
      await expect(page.locator("canvas.rural-coach:visible").first()).toBeInViewport();
      await page.goto("/#parkfest");
      await expect(page.locator("canvas.rural-coach:visible")).toHaveCount(0);
      await expect(errors).toBeEmpty();
    } finally {
      resume.resolve();
    }
    await expect(page.locator("canvas.party-guest")).toHaveCount(50);
    expect(attempts).toBe(1);
  } finally {
    held.resolve();
  }
});
