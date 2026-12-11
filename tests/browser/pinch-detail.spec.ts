import { devices, expect, type Page, test } from "@playwright/test";
import roads from "../../public/map/road-life/index.json";
import station from "../../public/map/station/index.json";
import party from "../../src/data/party.json";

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

async function touch(page: Page, type: string, radius: number) {
  await page.locator(".map-canvas").evaluate(
    (map, { type, radius }) => {
      const rect = map.getBoundingClientRect();
      const touches = radius
        ? [-1, 1].map((side, identifier) => ({
            target: map,
            identifier,
            clientX: rect.x + rect.width / 2 + side * radius,
            clientY: rect.y + rect.height / 2,
          }))
        : [];
      map.dispatchEvent(
        Object.assign(new Event(type, { bubbles: true, cancelable: true }), {
          touches,
          targetTouches: touches,
          changedTouches: touches,
        }),
      );
    },
    { type, radius },
  );
}

for (const [view, selector, cell, radius] of [
  ["1941,1051,5.5", ".party-guest", party.cell, 75],
  ["1046,-89,6", ".train-car", station.cell, 30],
  ["8161,5272,6", ".road-vehicle", roads.cell, 17],
] as const) {
  test(`newly revealed ${selector} sprites paint from the preview until pinch release`, async ({
    page,
  }) => {
    await page.clock.setFixedTime(new Date("2026-01-01T10:00:00Z"));
    await page.goto(`/?view=${view}`);
    const sprites = page.locator(`${selector}:visible`);
    const painted = () =>
      sprites.evaluateAll((nodes, cell) => {
        let preview = 0,
          detailed = 0;
        for (const canvas of nodes) {
          if (!(canvas instanceof HTMLCanvasElement)) continue;
          const pixels = canvas
            .getContext("2d")
            ?.getImageData(0, 0, canvas.width, canvas.height).data;
          if (!pixels?.some((v, i) => i % 4 === 3 && v > 200)) continue;
          if (canvas.width === cell) preview++;
          else detailed++;
        }
        return { preview, detailed };
      }, cell);
    await expect.poll(async () => (await painted()).detailed).toBeGreaterThan(0);
    await page.waitForLoadState("networkidle");
    const initial = await painted();
    const sheets: string[] = [];
    page.on("request", (request) => {
      if (/\/party-detail\/\d+-\d+\.rgba\.webp/.test(request.url())) sheets.push(request.url());
      if (selector === ".road-vehicle" && request.url().includes("/vehicle-art/road-"))
        sheets.push(request.url());
    });
    await touch(page, "touchstart", 150);
    await touch(page, "touchmove", radius);
    await expect.poll(async () => (await painted()).preview).toBeGreaterThan(initial.preview);
    await page.waitForLoadState("networkidle");
    const held = await painted();
    expect(held.detailed).toBe(initial.detailed);
    expect(held.preview).toBeGreaterThan(initial.preview);
    expect(sheets).toEqual([]);
    await touch(page, "touchend", 0);
    await expect.poll(async () => (await painted()).detailed).toBeGreaterThan(initial.detailed);
    if (selector === ".party-guest") {
      expect(sheets.length).toBeGreaterThan(0);
      expect(sheets.some((path) => path.endsWith("-4.rgba.webp"))).toBe(false);
    }
  });
}
