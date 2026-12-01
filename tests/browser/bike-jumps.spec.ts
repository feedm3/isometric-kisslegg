import { expect, test } from "@playwright/test";

test("three riders take off and land, and one completes a backflip", async ({ page }, info) => {
  const start = new Date("2026-01-01T10:00:00Z");
  await page.clock.install({ time: start });
  await page.clock.pauseAt(new Date(start.getTime() + 1000));
  await page.goto("/#bikepark-runden");
  const riders = page.locator("canvas.bike-rider");
  await expect(riders).toHaveCount(3);
  const seenAir = new Set<number>();
  const landed = new Set<number>();
  const inverted = new Set<number>();
  const rotations = [0, 0, 0];
  const previous = [0, 0, 0];
  let maxRotation = 0;
  let captured = false;
  for (let tick = 0; tick < 160; tick++) {
    await page.clock.runFor(250);
    const poses = await riders.evaluateAll((nodes) => {
      const shadows = document.querySelectorAll<HTMLElement>(".bike-shadow");
      return nodes.map((rider, i) => {
        const pose = new DOMMatrix(getComputedStyle(rider).transform);
        const shadow = shadows[i];
        const ground = new DOMMatrix(getComputedStyle(shadow).transform);
        return {
          airborne: !shadow.hidden && ground.f + 1.5 - (pose.f + 16) > 3,
          traveling: !shadow.hidden,
          angle: (Math.atan2(pose.b, pose.a) * 180) / Math.PI,
        };
      });
    });
    for (const [i, pose] of poses.entries()) {
      if (pose.airborne) seenAir.add(i);
      if (!pose.traveling && seenAir.has(i)) landed.add(i);
      if (pose.airborne && Math.abs(pose.angle) > 110) {
        inverted.add(i);
        if (!captured) {
          await page.screenshot({ path: info.outputPath("bikepark-backflip.png") });
          captured = true;
        }
      }
      const delta = ((pose.angle - previous[i] + 540) % 360) - 180;
      rotations[i] += delta;
      previous[i] = pose.angle;
      maxRotation = Math.max(maxRotation, Math.abs(rotations[i]));
    }
    if (landed.size === 3 && maxRotation >= 359) break;
  }
  expect(landed.size).toBe(3);
  expect(inverted.size).toBe(1);
  expect(maxRotation).toBeGreaterThanOrEqual(359);
});
