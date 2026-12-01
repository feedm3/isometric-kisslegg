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
    await page.goto(`/?view=-350,200,${zoom}`);
    await expect(page.locator(".rural-coach").first()).toBeAttached();
    await page.clock.fastForward(484000);
    await page.clock.resume();
    // In this overlap, the model textures exceed the shared cache's retention
    // budget. The ICE and Arverio must each show actual multi-material artwork.
    await expect
      .poll(() =>
        page.locator(".rural-coach:visible").evaluateAll((nodes) => {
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
        }),
      )
      .toEqual(["arverio", "ice"]);
    const downloads = await page.evaluate(async () => {
      const start = performance.now();
      while (performance.now() - start < 2000) await new Promise(requestAnimationFrame);
      return window.ruralDecodes;
    });
    const unique = new Set(downloads);
    console.log("Two rural trains", { zoom, decodes: downloads.length, headings: unique.size });
    expect(unique.size).toBeGreaterThan(1);
    expect(downloads.length).toBeLessThan(unique.size + 6);
    expect(downloads.length).toBeLessThan(35);
    const tier = zoom === 2.5 ? "/railway-art/" : "/vehicle-art/";
    expect([...unique].every((path) => path.includes(tier))).toBe(true);
  });
}
