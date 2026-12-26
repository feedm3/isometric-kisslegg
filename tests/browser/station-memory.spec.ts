import { devices, expect, test } from "@playwright/test";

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

test("close station coaches keep full detail, shadow clearance and touch targets under 18 MiB", async ({
  page,
}) => {
  await page.clock.setFixedTime(new Date("2026-01-01T10:00:00Z"));
  await page.goto("/?view=1046,-89,6");
  const coaches = page.locator(".train-car:visible");
  // Five detailed coaches and one low-resolution edge preview at the loop seam.
  await expect(coaches).toHaveCount(6);
  await expect
    .poll(() =>
      coaches.evaluateAll(
        (nodes: HTMLCanvasElement[]) => nodes.filter((n) => n.width > 224).length,
      ),
    )
    .toBe(5);
  const { pixels, detail } = await coaches.evaluateAll((nodes: HTMLCanvasElement[]) => ({
    pixels: nodes.reduce((sum, n) => sum + n.width * n.height, 0),
    detail: nodes
      .filter((n) => n.width > 224)
      .map((n) => {
        const { height, paddingTop, paddingBottom } = n.style;
        const painted =
          Number.parseFloat(height) -
          Number.parseFloat(paddingTop) -
          Number.parseFloat(paddingBottom);
        const ctx = n.getContext("2d");
        if (!ctx) throw Error("Missing coach");
        const strip = ctx.getImageData(0, n.height - 48, n.width, 48).data;
        const end = strip.findLastIndex((value, i) => i % 4 === 3 && value > 0);
        return { samples: n.height / painted, clearRows: 47 - Math.floor(end / (n.width * 4)) };
      }),
  }));
  expect(pixels * 4).toBeLessThan(18 * 1024 * 1024);
  for (const coach of detail) {
    expect(coach.samples).toBeCloseTo(16);
    expect(coach.clearRows).toBeGreaterThan(0);
    expect(coach.clearRows).toBeLessThan(48);
  }
  // Touch the lower ICE body just below the adjacent bodo.
  await page.touchscreen.tap(50, 425);
  await expect(page).toHaveURL(/#ice$/);
  await expect(page.locator(".drive-follow strong")).toHaveText("ICE");
});
