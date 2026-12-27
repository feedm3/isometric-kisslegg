import { devices, expect, test } from "@playwright/test";
import site from "../../src/data/achweg.json";

const { viewport, deviceScaleFactor, isMobile, hasTouch, userAgent } = devices["iPhone 13"];
test.use({
  browserName: "webkit",
  channel: "",
  viewport,
  deviceScaleFactor,
  isMobile,
  hasTouch,
  userAgent,
});

test("Achweg shows the full setting and keeps the roof closed during the party", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await page.clock.setFixedTime(new Date(456_000));
  const loaded: string[] = [];
  page.on("request", (request) => {
    if (request.url().includes("/map/achweg/")) loaded.push(request.url());
  });
  await page.goto("/?view=1046,-89,6");
  await expect(page.locator(".leaflet-tile-loaded").first()).toBeVisible();
  expect(loaded).toEqual([]);

  const setting = page.locator('img[src$="/map/achweg/setting.svg"]');
  const party = page.locator("canvas.achweg-party");
  await page.goto("/?view=2161,1580,3.25");
  await expect(setting).toBeInViewport({ ratio: 0.9 });
  await expect(party).toHaveAttribute("width", "0");
  await expect(party).toBeHidden();

  // No hash, dialog, or click required once the camera is close enough.
  await page.goto("/?view=2206,1563,5.25");
  await expect(page.locator('img[src$="/map/achweg/roofs.svg"]')).toBeInViewport();
  expect(loaded.some((url) => url.includes("/_atlas/") && url.endsWith("/setting.svg"))).toBe(true);
  await expect(party).toBeVisible();
  await expect(party).toHaveAttribute("data-phase", "456.00");
  await expect(page.getByRole("button", { name: "Ins Haus" })).toHaveCount(0);

  const roofPaint = () =>
    party.evaluate(
      (node: HTMLCanvasElement, { witness, bounds }) => {
        const density = node.width / (bounds[2] - bounds[0]);
        const x = Math.floor((witness[0] - bounds[0]) * density);
        const y = Math.floor((witness[1] - bounds[1]) * density);
        const ctx = node.getContext("2d");
        if (!ctx) throw Error("No 2D context");
        return ctx
          .getImageData(x - density, y - density, density * 2, density * 2)
          .data.some((n, i) => i % 4 === 3 && n > 0);
      },
      { witness: site.opaqueRoofWitness, bounds: site.partyBounds },
    );
  const pose = () => party.evaluate((node: HTMLCanvasElement) => node.toDataURL());
  expect(await roofPaint()).toBe(false);
  const first = await pose();
  await page.clock.setFixedTime(new Date(458_500));
  await expect(party).toHaveAttribute("data-phase", "458.50");
  expect(await roofPaint()).toBe(false);
  const second = await pose();
  expect(second).not.toBe(first);

  await page.getByRole("button", { name: "Optionen" }).click();
  await page.getByRole("switch", { name: "Leben auf der Karte" }).click();
  await page.clock.setFixedTime(new Date(480_000));
  await expect(party).toHaveAttribute("data-phase", "458.50");
  expect(await pose()).toEqual(second);
});
