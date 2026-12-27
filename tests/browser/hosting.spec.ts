import { devices, expect, type Page, test } from "@playwright/test";
import { protectDocument } from "../../scripts/export-checks.mjs";
import { securityHeaders } from "../../scripts/hosting.mjs";
import { siteUrl } from "../../src/lib/site";

async function recordAnalytics(page: Page) {
  const token = "0".repeat(32);
  const html = protectDocument(
    '<!doctype html><html><head><meta charset="utf-8"/></head><body></body></html>',
    token,
  );
  const requests: string[] = [];
  // Exercise the real browser policy without sending any visits to Cloudflare.
  await page.route("**/*", (route) => {
    const request = route.request();
    if (request.isNavigationRequest())
      return route.fulfill({ contentType: "text/html", body: html });
    requests.push(request.url());
    const headers = { "Access-Control-Allow-Origin": "*" };
    if (request.resourceType() === "script") {
      return route.fulfill({
        headers,
        contentType: "text/javascript",
        body: `
          const config = JSON.parse(document.querySelector("[data-cf-beacon]").dataset.cfBeacon);
          if (config.spa === false && config.token === "${token}") {
            await fetch("https://cloudflareinsights.com/cdn-cgi/rum", { method: "POST" });
          }
        `,
      });
    }
    return route.fulfill({ headers, status: 204 });
  });
  return requests;
}

for (const name of ["Pixel 7", "iPhone SE"]) {
  test(`Web Analytics skips live checks but counts regular visits on ${name}`, async ({
    playwright,
    channel,
  }) => {
    const profile = devices[name];
    const engine = profile.defaultBrowserType;
    await using browser = await playwright[engine].launch(engine === "chromium" ? { channel } : {});
    const page = await browser.newPage(profile);
    const requests = await recordAnalytics(page);
    const sharedView = `${siteUrl}/?view=1895,1128,4.6#ice`;

    await page.goto(sharedView);
    await page.reload();
    expect(requests).toEqual([]);
    await expect(page.locator("script[data-cf-beacon]")).toHaveCount(0);

    // Simulate a regular visit only in these fully intercepted documents.
    await page.addInitScript(() => {
      Object.defineProperty(navigator, "webdriver", { value: false });
    });
    await page.goto("https://preview.example.org/");
    await page.goto(`${siteUrl}/?editMode=true`);
    expect(requests).toEqual([]);
    await page.goto(sharedView);
    await expect
      .poll(() => requests)
      .toEqual([
        "https://static.cloudflareinsights.com/beacon.min.js",
        "https://cloudflareinsights.com/cdn-cgi/rum",
      ]);
  });
}

test("documents, artwork and missing assets all carry the security headers", async ({
  page,
  request,
}) => {
  const document = await page.goto("/");
  const tile = await page.locator(".leaflet-tile-loaded img").first().getAttribute("src");
  if (!tile) throw Error("Missing tile address");
  for (const response of [
    document,
    await request.get(tile),
    await request.get("/_atlas/removed/map/overview.webp"),
    await request.get("/atlas-release.json"),
  ]) {
    for (const [name, value] of Object.entries(securityHeaders))
      expect(response?.headers()[name.toLowerCase()], `${name} on ${response?.url()}`).toBe(value);
  }
});

test("the atlas runs under its script policy, which refuses injected code", async ({ page }) => {
  await page.addInitScript(() => {
    const blocked: string[] = [];
    Object.assign(window, { blocked });
    document.addEventListener("securitypolicyviolation", (event) =>
      blocked.push(`${event.effectiveDirective} ${event.blockedURI}`),
    );
  });
  const errors: string[] = [];
  page.on("console", (message) => {
    if (message.type() === "error") errors.push(message.text());
  });
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await page.goto("/");
  const blocked = () => page.evaluate(() => (window as unknown as { blocked: string[] }).blocked);
  const policy = page.locator('meta[http-equiv="Content-Security-Policy"]');
  await expect(policy).toHaveAttribute("content", /script-src 'self' 'sha256-[^;]+;/);
  expect(await policy.getAttribute("content")).not.toMatch(/script-src[^;]*unsafe/);

  // Hydration, lazy scene chunks, sprite decoding, the dialog and a camera change.
  await expect(page.locator(".leaflet-traffic-pane canvas.walker:visible").first()).toBeVisible();
  await page.getByRole("button", { name: "Über die Karte" }).click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await page.keyboard.press("Escape");
  await page.getByRole("button", { name: "Verkleinern", exact: true }).click();
  await page.goto("/#bahnhof");
  await expect(page.locator(".leaflet-traffic-pane canvas:visible").first()).toBeVisible();
  await page.waitForLoadState("networkidle");
  expect(await blocked()).toEqual([]);
  expect(errors).toEqual([]);

  const ran = await page.evaluate(() => {
    const script = document.createElement("script");
    script.textContent = "window.injected = true";
    document.head.append(script);
    return "injected" in window;
  });
  expect(ran).toBe(false);
  expect(await blocked()).toEqual(["script-src-elem inline"]);
});

test.describe("static access", () => {
  test.use({ javaScriptEnabled: false });

  test("the map offers a preview and explains how to enable interaction", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByText("Karte wird geladen …")).toBeHidden();
    await expect(page.getByText(/JavaScript/)).toBeVisible();
    await expect(page.getByRole("img", { name: /Kißlegg/ })).toHaveJSProperty("naturalWidth", 1200);
    await expect(page.getByRole("button")).toHaveCount(0);
  });

  test("missing pages lead back to the atlas in German", async ({ page }) => {
    const response = await page.goto("/unbekannte-seite");
    expect(response?.status()).toBe(404);
    await expect(page.getByRole("heading", { name: "Diese Seite gibt es nicht." })).toBeVisible();
    await page.getByRole("link", { name: "Zur Karte" }).click();
    await expect(page).toHaveURL("/");
  });
});
