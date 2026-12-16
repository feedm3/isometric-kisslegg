import { devices, expect, test } from "@playwright/test";

declare global {
  interface Window {
    ruralDecodes: string[];
  }
}

const { viewport, deviceScaleFactor, isMobile, hasTouch, userAgent } = devices["iPhone 13"];
test.use({ viewport, deviceScaleFactor, isMobile, hasTouch, userAgent });

for (const zoom of [2.5, 3]) {
  test(`two rural trains retain decoded headings at zoom ${zoom}`, async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "no-preference" });
    await page.addInitScript(() => {
      const decode = HTMLImageElement.prototype.decode;
      const decoded: string[] = [];
      window.ruralDecodes = decoded;
      HTMLImageElement.prototype.decode = function () {
        const path = new URL(this.src, location.href).pathname;
        if (/\/map\/(vehicle-art|railway-art)\/(ice|bodo|arverio)-/.test(path)) decoded.push(path);
        return decode.call(this);
      };
    });
    const start = new Date("2026-01-01T10:00:00Z");
    await page.clock.install({ time: start });
    await page.clock.pauseAt(new Date(+start + 1000));
    await page.goto(`/?view=-575,650,${zoom}`);
    await expect(page.locator(".rural-coach").first()).toBeAttached();
    await page.clock.fastForward(406000);
    // In this overlap, the model textures exceed the shared cache's retention
    // budget. The ICE and bodo must each show actual multi-material artwork.
    await expect
      .poll(async () => {
        await page.clock.runFor(32);
        return page.locator(".rural-coach:visible").evaluateAll((nodes) => {
          const painted = new Set<string>();
          for (const node of nodes) {
            const c = node as HTMLCanvasElement;
            const pixels = c.getContext("2d")?.getImageData(0, 0, c.width, c.height).data;
            if (!pixels) continue;
            const colours = new Set<number>();
            for (let i = 0; i < pixels.length; i += 4)
              if (pixels[i + 3] === 255) {
                colours.add((pixels[i] << 16) | (pixels[i + 1] << 8) | pixels[i + 2]);
                if (colours.size > 8) {
                  painted.add(c.dataset.route ?? "");
                  break;
                }
              }
          }
          return [...painted].sort();
        });
      })
      .toEqual(["bodo", "ice"]);
    await page.clock.runFor(2000);
    const downloads = await page.evaluate(() => window.ruralDecodes);
    const unique = new Set(downloads);
    expect(unique.size).toBeGreaterThan(1);
    expect(downloads.length).toBeLessThan(unique.size + 6);
    expect(downloads.length).toBeLessThan(35);
    const tier = zoom === 2.5 ? "/railway-art/" : "/vehicle-art/";
    expect([...unique].every((path) => path.includes(tier))).toBe(true);
  });
}

test("zooming out keeps the ICE consist and livery at map scale", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date("2026-01-01T10:00:00Z"));
  const widths: number[] = [];
  const masks: string[] = [];
  page.on("request", (request) => {
    if (request.url().includes("/rail-masks/")) masks.push(request.url());
  });
  for (const zoom of [-1, -3]) {
    await page.goto(`/?view=1034,-80,${zoom}`);
    const cars = page.locator('.rural-coach[data-route="ice"]:visible');
    await expect(cars).toHaveCount(4);
    const bounds = await cars.evaluateAll((nodes) => {
      let left = Infinity;
      let right = -Infinity;
      let redStripe = false;
      let whiteBody = false;
      for (const node of nodes) {
        const rect = node.getBoundingClientRect();
        left = Math.min(left, rect.left);
        right = Math.max(right, rect.right);
        const car = node as HTMLCanvasElement;
        const pixels = car.getContext("2d")?.getImageData(0, 0, car.width, car.height).data;
        if (!pixels) throw new Error("Missing coach pixels");
        for (let i = 0; i < pixels.length; i += 4) {
          if (pixels[i + 3] < 180) continue;
          const [r, g, b] = [pixels[i], pixels[i + 1], pixels[i + 2]];
          redStripe ||= r > g + 45 && r > b + 40;
          whiteBody ||= Math.min(r, g, b) > 160 && Math.abs(r - b) < 40;
        }
      }
      return { width: right - left, redStripe, whiteBody };
    });
    expect(bounds.redStripe && bounds.whiteBody).toBe(true);
    widths.push(bounds.width);
  }
  expect(widths[0] / widths[1]).toBeCloseTo(4, 1);
  expect(masks).toEqual([]);
});

test("a paused rural scene uses the same smaller carriage model if close-up art fails", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date("2026-01-01T10:01:20Z"));
  await page.route("**/vehicle-art/arverio-*.webp", (route) => route.abort());
  const baseArt = page.waitForResponse(
    (response) => response.url().includes("/railway-art/arverio-") && response.ok(),
  );
  await page.goto("/#arverio");
  await baseArt;
  await expect(page.locator('.rural-coach[data-route="arverio"]:visible')).toHaveCount(4);
});
