import { expect, test } from "@playwright/test";

// Unobstructed straights in the town junction and regional traffic layers.
for (const [street, view, selector] of [
  ["town L 265", "3292,1104,6", '.vehicle[data-route="0"]'],
  [
    "Wangener Straße",
    "8228,5323,6",
    '.road-vehicle[data-road="Wangener Straße"][data-kind="wagon"]',
  ],
]) {
  test(`a car tracks its lane on every display frame at maximum zoom on ${street}`, async ({
    page,
  }) => {
    await page.emulateMedia({ reducedMotion: "no-preference" });
    const start = new Date("2026-01-01T10:00:00Z");
    await page.clock.install({ time: start });
    await page.clock.pauseAt(new Date(+start + 1000));
    await page.goto(`/?view=${view}`);
    const car = page.locator(`${selector}:visible`).first();
    await expect(car).toBeInViewport();
    const centre = () =>
      car.evaluate((node) => {
        const rect = node.getBoundingClientRect();
        return { x: rect.x + rect.width / 2, y: rect.y + rect.height / 2 };
      });
    // Let the first scheduled paint establish its timestamp before measuring full frames.
    await page.clock.runFor(32);
    const points = [await centre()];
    for (let frame = 0; frame < 24; frame++) {
      await page.clock.runFor(16);
      points.push(await centre());
    }
    const first = points[0];
    const last = points[points.length - 1];
    const dx = last.x - first.x;
    const dy = last.y - first.y;
    const path = Math.hypot(dx, dy);
    expect(path).toBeGreaterThan(40);
    for (let i = 1; i < points.length; i++) {
      const { x, y } = points[i];
      const advance = ((x - points[i - 1].x) * dx + (y - points[i - 1].y) * dy) / path;
      expect(advance, `forward travel at frame ${i}`).toBeGreaterThan(1);
      expect(advance).toBeLessThan(5);
      expect(Math.abs((x - first.x) * dy - (y - first.y) * dx) / path).toBeLessThan(1);
    }
  });
}
