import { devices, expect, test } from "@playwright/test";
import atlas from "../../src/data/atlas.json";
import party from "../../src/data/party.json";

declare global {
  interface Window {
    partyPaints: number;
  }
}

test("the park guide opens the party, pausing freezes its guests, and the region hides it", async ({
  page,
}) => {
  await page.goto("/#park");
  await page.getByRole("button", { name: "Zum Parkfest" }).click();
  await expect(page).toHaveURL(/#parkfest$/);
  const dancer = page.locator('canvas.party-guest[data-route^="step-"]').first();
  await expect(dancer).toBeInViewport();
  const motion = page.getByRole("switch", { name: "Leben auf der Karte" });
  await motion.click();
  const pose = () => dancer.evaluate((n: HTMLCanvasElement) => [n.style.transform, n.toDataURL()]);
  const still = await pose();
  await page.waitForTimeout(320);
  expect(await pose()).toEqual(still);
  await motion.click();
  await expect.poll(pose).not.toEqual(still);
  await page.getByRole("button", { name: "Ganze Region zeigen" }).click();
  await expect(dancer).toBeHidden();
});

for (const mobile of [false, true]) {
  test.describe(mobile ? "Pixel 7" : "desktop", () => {
    const { viewport, deviceScaleFactor, isMobile, hasTouch, userAgent } = devices["Pixel 7"];
    test.use(mobile ? { viewport, deviceScaleFactor, isMobile, hasTouch, userAgent } : {});
    test("fifty visible party guests animate at the palace", async ({
      page,
      browser,
      browserName,
    }, info) => {
      // WebKit supports the same rendering checks, while CDP throttling is Chromium-specific.
      const cdp = browserName === "chromium" ? await page.context().newCDPSession(page) : undefined;
      const cpuThrottle = mobile && cdp ? 4 : 1;
      if (cdp) await cdp.send("Emulation.setCPUThrottlingRate", { rate: cpuThrottle });
      // Count painted beats as well as travelling feet. Clapping in place changes
      // the sprite frame without moving its anchor.
      await page.addInitScript(() => {
        window.partyPaints = 0;
        const proto = CanvasRenderingContext2D.prototype;
        proto.drawImage = new Proxy(proto.drawImage, {
          apply(draw, context, args) {
            if (context.canvas.classList?.contains("party-guest")) window.partyPaints++;
            return Reflect.apply(draw, context, args);
          },
        });
      });
      await page.goto("/#parkfest");
      await expect(page.locator("canvas.party-guest")).toHaveCount(50);
      await page.waitForLoadState("networkidle");
      const guests = page.locator("canvas.party-guest");
      const painted = await guests.evaluateAll(
        (nodes, anchors) => {
          const view = document.querySelector(".map-canvas")?.getBoundingClientRect();
          const town = document
            .querySelector('img[src$="/map/overview.webp"]')
            ?.getBoundingClientRect();
          if (!view || !town) throw Error("Map missing");
          const scale = town.width / anchors.townWidth;
          const scenery = [
            ...document.querySelectorAll<HTMLImageElement>(".leaflet-tile-loaded img"),
          ];
          const swatch = document.createElement("canvas");
          swatch.width = swatch.height = 1;
          const ctx = swatch.getContext("2d", { willReadFrequently: true });
          function backgroundAt(x: number, y: number) {
            if (!ctx || !view || x < view.left || x > view.right || y < view.top || y > view.bottom)
              return [];
            for (const tile of scenery) {
              const rect = tile.getBoundingClientRect();
              if (x < rect.left || y < rect.top || x >= rect.right || y >= rect.bottom) continue;
              const tx = Math.floor(((x - rect.left) * tile.naturalWidth) / rect.width);
              const ty = Math.floor(((y - rect.top) * tile.naturalHeight) / rect.height);
              ctx.drawImage(tile, tx, ty, 1, 1, 0, 0, 1, 1);
              return Array.from(ctx.getImageData(0, 0, 1, 1).data);
            }
            return [];
          }
          // The red mark in the reference image centres on [1915,1011]. The palace
          // roof beyond the deck must also remain visible in the concert framing.
          const [roofR, roofG] = backgroundAt(town.left + 1944 * scale, town.top + 1044 * scale);
          let onLawn = 0,
            musicians = 0,
            sumX = 0,
            sumY = 0;
          const roles: Record<string, number> = {};
          const heights: number[] = [];
          for (const n of nodes) {
            if (!(n instanceof HTMLCanvasElement) || n.hidden) continue;
            const r = n.getBoundingClientRect();
            if (
              r.left < view.left ||
              r.right > view.right ||
              r.top < view.top ||
              r.bottom > view.bottom
            )
              continue;
            const pixels = n.getContext("2d")?.getImageData(0, 0, n.width, n.height).data;
            if (!pixels) continue;
            let top = n.height,
              bottom = -1;
            for (let i = 3; i < pixels.length; i += 4) {
              if (pixels[i] !== 255) continue;
              const y = Math.floor(i / (4 * n.width));
              top = Math.min(top, y);
              bottom = Math.max(bottom, y);
            }
            if (bottom < top) continue;
            heights.push(((bottom - top + 1) * r.height) / n.height);
            const role = n.dataset.route?.split("-")[0] ?? "";
            roles[role] = (roles[role] ?? 0) + 1;
            const footX = r.left + anchors.x * r.width;
            const footY = r.top + anchors.y * r.height;
            if (["accordion", "horn", "guitar", "drum"].includes(role)) {
              musicians++;
              sumX += (footX - town.left) / scale;
              sumY += (footY - town.top) / scale;
            } else {
              const [red, green, blue] = backgroundAt(footX, footY);
              if (green - red >= 8 && green - blue >= 35) onLawn++;
            }
          }
          heights.sort((a, b) => a - b);
          return {
            roles,
            onLawn,
            roofInView: roofR - roofG > 40,
            stage: [sumX / musicians, sumY / musicians],
            medianHeight: heights[Math.floor(heights.length / 2)],
          };
        },
        { x: party.anchorX / party.cell, y: party.anchorY / party.cell, townWidth: atlas.width },
      );
      expect(painted.roofInView).toBe(true);
      expect(Math.hypot(painted.stage[0] - 1915, painted.stage[1] - 1011)).toBeLessThan(9);
      expect(painted.onLawn).toBe(46);
      expect(painted.roles).toEqual({
        accordion: 1,
        horn: 1,
        guitar: 1,
        drum: 1,
        sway: 12,
        step: 12,
        clap: 15,
        cheer: 7,
      });
      await cdp?.send("Performance.enable");
      async function taskDuration() {
        const metrics = await cdp?.send("Performance.getMetrics");
        return metrics?.metrics.find((m) => m.name === "TaskDuration")?.value;
      }
      const before = await taskDuration();
      const cadence = await page.evaluate(async () => {
        const intervals: number[] = [];
        let lastPaints = window.partyPaints,
          updates = 0;
        const start = await new Promise<number>(requestAnimationFrame);
        let last = start;
        while (last - start < 5000) {
          const time = await new Promise<number>(requestAnimationFrame);
          intervals.push(time - last);
          last = time;
          if (window.partyPaints !== lastPaints) updates++;
          lastPaints = window.partyPaints;
        }
        intervals.sort((a, b) => a - b);
        return {
          frames: intervals.length,
          medianMs: intervals[Math.floor(intervals.length / 2)],
          p95Ms: intervals[Math.ceil(intervals.length * 0.95) - 1],
          durationMs: last - start,
          updates,
          width: innerWidth,
          height: innerHeight,
          dpr: devicePixelRatio,
        };
      });
      const after = await taskDuration();
      const result = {
        engine: browserName,
        version: browser.version(),
        cpuThrottle,
        guests: 50,
        medianActorCssPx: painted.medianHeight,
        ...cadence,
        mainThreadMs:
          before !== undefined && after !== undefined ? (after - before) * 1000 : undefined,
      };
      console.log("Parkfest performance", JSON.stringify(result));
      await info.attach("parkfest-metrics", {
        body: JSON.stringify(result, null, 2),
        contentType: "application/json",
      });
      expect(cadence.updates).toBeGreaterThan(35);
      expect(cadence.p95Ms).toBeLessThan(48);
      await page.screenshot({ path: info.outputPath("parkfest.png") });
    });
  });
}

test.describe("Retina close-up", () => {
  const { viewport, deviceScaleFactor, isMobile, hasTouch, userAgent } = devices["iPhone 13"];
  test.use({ viewport, deviceScaleFactor, isMobile, hasTouch, userAgent });

  test("loads measured party artwork for just the visible neighbourhood and releases it on exit", async ({
    page,
  }, info) => {
    const pages = new Set<string>();
    page.on("request", (request) => {
      const match = new URL(request.url()).pathname.match(/\/party-detail\/(\d+)-4\.png$/);
      if (match) pages.add(match[1]);
    });
    await page.goto("/?view=1936,1007,6");
    const guests = page.locator("canvas.party-guest");
    await expect
      .poll(async () =>
        guests.evaluateAll((nodes) => {
          return nodes.some((n) => {
            if (!(n instanceof HTMLCanvasElement) || n.hidden) return false;
            const rect = n.getBoundingClientRect();
            return (
              rect.left >= 0 &&
              rect.right <= innerWidth &&
              rect.top >= 0 &&
              rect.bottom <= innerHeight &&
              n.width >= rect.width * devicePixelRatio * 0.99 &&
              n
                .getContext("2d")
                ?.getImageData(0, 0, n.width, n.height)
                .data.some((v, i) => i % 4 === 3 && v === 255)
            );
          });
        }),
      )
      .toBe(true);
    await page.waitForLoadState("networkidle");
    expect(pages.size).toBeGreaterThan(0);
    expect(pages.size).toBeLessThan(party.details[1].groups.length);
    await page.screenshot({ path: info.outputPath("parkfest-retina.png") });
    await page.getByRole("button", { name: "Ganze Region zeigen" }).click();
    await expect(guests.first()).toBeHidden();
    await expect
      .poll(() =>
        guests.evaluateAll((nodes) =>
          nodes.some((n) => n instanceof HTMLCanvasElement && n.width > 60),
        ),
      )
      .toBe(false);
  });
});
