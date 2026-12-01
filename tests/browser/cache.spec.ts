import { type BrowserContext, devices, expect, test } from "@playwright/test";

type Asset = { url: string; transfer: number; bytes: number };
async function visit(context: BrowserContext, url: string, witness: string): Promise<Asset[]> {
  // A new document must rebuild its renderer, so zero transferred bytes really
  // exercise the HTTP cache, independently of the atlas's own decoded textures.
  const page = await context.newPage();
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.addInitScript(() => performance.setResourceTimingBufferSize(4000));
  await page.goto(url);
  await expect(page.locator(witness).first()).toBeAttached();
  await page.waitForLoadState("networkidle");
  const assets = await page.evaluate(() =>
    performance.getEntriesByType("resource").flatMap((entry) => {
      if (
        !(entry instanceof PerformanceResourceTiming) ||
        !new URL(entry.name).pathname.startsWith("/_atlas/")
      )
        return [];
      return [{ url: entry.name, transfer: entry.transferSize, bytes: entry.encodedBodySize }];
    }),
  );
  await page.close();
  return assets;
}

test("a fresh document reuses immutable home, train and park artwork from its HTTP cache", async ({
  browser,
  baseURL,
  request,
}, info) => {
  const html = await request.get("/");
  expect(html.headers()["cache-control"]).toContain("must-revalidate");
  expect(html.headers().etag).toBeTruthy();
  const conditional = await request.get("/", { headers: { "If-None-Match": html.headers().etag } });
  expect(conditional.status()).toBe(304);
  for (const path of [
    "/_atlas/removed/map/station/trains.pack",
    "/_next/static/chunks/missing.js",
  ]) {
    const missing = await request.get(path);
    expect(missing.status()).toBe(404);
    expect(missing.headers()["cache-control"]).toBe("no-store");
  }
  const views = [
    { url: "/", witness: ".leaflet-tile-loaded", asset: /\/map\/overview\.webp$/ },
    { url: "/#bahnhof", witness: ".train-car", asset: /\/map\/station\/trains\.pack$/ },
    { url: "/#parkfest", witness: ".party-guest", asset: /\/map\/party\.bin$/ },
  ];
  const metrics = [];
  for (const { url, witness, asset } of views) {
    // The opening view includes the park, so measure each cold visit in its own cache.
    await using context = await browser.newContext({ baseURL });
    const first = await visit(context, url, witness);
    if (url === "/") {
      expect(first.some((a) => /\/map\/(rail-masks\/|station\/trains\.)/.test(a.url))).toBe(false);
    }
    const original = first.find((a) => asset.test(a.url));
    expect(original?.transfer, url).toBeGreaterThan(0);
    if (!original) throw Error(`Missing requested artwork on ${url}`);
    const headers = await request.head(original.url);
    expect(headers.headers()["cache-control"]).toBe("public, max-age=31536000, immutable");
    const again = await visit(context, url, witness);
    const same = new Set(first.map((a) => a.url));
    const repeated = again.filter((a) => same.has(a.url));
    expect(
      repeated.some((a) => a.url === original.url),
      url,
    ).toBe(true);
    expect(
      repeated.filter((a) => a.transfer > 0).map((a) => a.url),
      url,
    ).toEqual([]);
    metrics.push({
      view: url,
      firstBytes: first.reduce((n, a) => n + a.transfer, 0),
      repeatedUrls: new Set(repeated.map((a) => a.url)).size,
      repeatedTransfer: repeated.reduce((n, a) => n + a.transfer, 0),
    });
  }
  console.log("Static cache measurements", JSON.stringify(metrics));
  await info.attach("cache-measurements", {
    contentType: "application/json",
    body: JSON.stringify(metrics, null, 2),
  });
});

test("independent cold phone visits stay within the close-up transfer budget", async ({
  browser,
  baseURL,
}) => {
  const { viewport, deviceScaleFactor, isMobile, hasTouch, userAgent } = devices["iPhone 13"];
  const metrics = [];
  for (const [view, witness, artwork] of [
    ["1936,1007,6", ".party-guest", "/party-detail/"],
    ["846,-75,6", '.train-car[data-route="arverio"]', "/vehicle-art/arverio-"],
  ]) {
    await using context = await browser.newContext({
      baseURL,
      viewport,
      deviceScaleFactor,
      isMobile,
      hasTouch,
      userAgent,
    });
    const page = await context.newPage();
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.addInitScript(() => performance.setResourceTimingBufferSize(4000));
    await page.goto(`/?view=${view}`);
    await expect(page.locator(witness).first()).toBeAttached();
    await expect
      .poll(() =>
        page.evaluate(
          (path) => performance.getEntriesByType("resource").some((r) => r.name.includes(path)),
          artwork,
        ),
      )
      .toBe(true);
    await page.waitForLoadState("networkidle");
    const transfer = await page.evaluate(() => {
      const entries = [
        ...performance.getEntriesByType("navigation"),
        ...performance.getEntriesByType("resource"),
      ].filter(
        (r): r is PerformanceResourceTiming =>
          r instanceof PerformanceResourceTiming && new URL(r.name).origin === location.origin,
      );
      return {
        requests: entries.length,
        total: entries.reduce((sum, r) => sum + r.transferSize, 0),
        map: entries
          .filter((r) => new URL(r.name).pathname.startsWith("/_atlas/"))
          .reduce((sum, r) => sum + r.transferSize, 0),
      };
    });
    // Includes the document, scripts, fonts, map tiles, poses, and visible artwork.
    expect(transfer.map).toBeGreaterThan(0);
    expect(transfer.total).toBeLessThan(3 * 1024 * 1024);
    metrics.push({ view, ...transfer });
  }
  console.log("Cold mobile close-ups", JSON.stringify(metrics));
});
