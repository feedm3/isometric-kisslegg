import { expect, type Page, test } from "@playwright/test";
import { cloudPeriod } from "../../src/lib/cloud-field";

const epoch = Date.parse("2026-01-01T10:00:00Z");
// A lawn in the Schlosspark. Both views below contain it.
const field = [1800, 900];

// Find which part of the repeating texture currently shades a native map
// point, from the transformed canvas the compositor actually displays.
function texturePoint(page: Page, view: number[], point: number[], period: number) {
  return page.locator("canvas.cloud-shadows").evaluate(
    (canvas: HTMLCanvasElement, [viewX, viewY, zoom, x, y, period]) => {
      const map = canvas.closest(".map-canvas")?.getBoundingClientRect();
      if (!map) throw Error("Map pane missing");
      const scale = 2 ** (zoom - 3);
      const screenX = map.x + map.width / 2 + (x - viewX) * scale;
      const screenY = map.y + map.height / 2 + (y - viewY) * scale;
      const shown = canvas.getBoundingClientRect();
      const [, , step, offsetX, offsetY] = (canvas.dataset.raster ?? "").split(",").map(Number);
      const tile = period / step;
      const wrap = (value: number) => ((value % 1) + 1) % 1;
      return [
        wrap((((screenX - shown.x) / shown.width) * canvas.width + offsetX) / tile),
        wrap((((screenY - shown.y) / shown.height) * canvas.height + offsetY) / tile),
      ];
    },
    [...view, ...point, period],
  );
}

function distance(a: number[], b: number[]) {
  const wrapped = (d: number) => Math.min(Math.abs(d), 1 - Math.abs(d));
  return Math.hypot(wrapped(a[0] - b[0]), wrapped(a[1] - b[1]));
}

test("two views shade the same field and the shade drifts east with the world clock", async ({
  context,
  page,
}) => {
  const close = await context.newPage();
  for (const tab of [page, close]) {
    // A paused map holds the exact clock phase, so both tabs are comparable.
    await tab.emulateMedia({ reducedMotion: "reduce" });
    await tab.clock.setFixedTime(epoch + 100_000);
  }
  const wide = [1838, 1016, 3.75];
  const near = [1790, 905, 6];
  await page.goto(`/?view=${wide.join(",")}`);
  await close.goto(`/?view=${near.join(",")}`);
  const shadow = page.locator("canvas.cloud-shadows");
  await expect(shadow).toBeVisible();
  await expect(close.locator("canvas.cloud-shadows")).toBeVisible();
  const first = await texturePoint(page, wide, field, cloudPeriod);
  expect(distance(first, await texturePoint(close, near, field, cloudPeriod))).toBeLessThan(0.004);

  // The canvas is a small texture stretched by its transform, not a screen-sized bitmap.
  const size = await shadow.evaluate((canvas: HTMLCanvasElement) => canvas.width * canvas.height);
  expect(size).toBeLessThanOrEqual(400_000);
  await expect
    .poll(() => shadow.evaluate((canvas) => canvas.getAnimations()[0]?.playState))
    .toBe("paused");

  // 36 seconds later the same shade lies 5 % of a period further east.
  await page.clock.setFixedTime(epoch + 136_000);
  await page.getByRole("button", { name: "Optionen", exact: true }).click();
  const motion = page.getByRole("switch", { name: "Leben auf der Karte" });
  await motion.click();
  await expect
    .poll(() => shadow.evaluate((canvas) => canvas.getAnimations()[0]?.playState))
    .toBe("running");
  await motion.click();
  await expect
    .poll(() => shadow.evaluate((canvas) => canvas.getAnimations()[0]?.playState))
    .toBe("paused");
  const later = await texturePoint(page, wide, field, cloudPeriod);
  expect(distance(later, [first[0] - 0.05, first[1]])).toBeLessThan(0.004);

  // Across the twelve-minute seam the field advances by an ordinary step.
  await page.clock.setFixedTime(epoch + 719_950);
  await motion.click();
  await motion.click();
  const before = await texturePoint(page, wide, field, cloudPeriod);
  await page.clock.setFixedTime(epoch + 720_050);
  await motion.click();
  await motion.click();
  const after = await texturePoint(page, wide, field, cloudPeriod);
  expect(distance(after, [before[0] - 0.1 / 720, before[1]])).toBeLessThan(0.002);
});

test("the shade keeps its place on the ground through a pan and a zoom", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(epoch + 300_000);
  await page.goto("/?view=1838,1016,3.75");
  await expect(page.locator("canvas.cloud-shadows")).toBeVisible();
  const start = await texturePoint(page, [1838, 1016, 3.75], field, cloudPeriod);
  const map = page.locator(".map-canvas");
  const box = await map.boundingBox();
  if (!box) throw Error("Map pane missing");
  // Drag far enough to leave the padded canvas, then zoom in twice.
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width / 2 - 600, box.y + box.height / 2 - 300, { steps: 8 });
  await page.mouse.up();
  await page.getByRole("button", { name: "Vergrößern" }).click();
  await page.getByRole("button", { name: "Vergrößern" }).click();
  await expect(page).toHaveURL(/view=[\d.]+(,|%2C)[\d.]+(,|%2C)4\.75/);
  const view = new URL(page.url()).searchParams.get("view")?.split(",").map(Number);
  if (!view) throw Error("Missing shared view");
  const moved = await texturePoint(page, view, field, cloudPeriod);
  expect(distance(moved, start)).toBeLessThan(0.004);
});
