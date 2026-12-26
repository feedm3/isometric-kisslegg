import { expect, type Locator, test } from "@playwright/test";
import { painted } from "./neighbourhood-helpers";

// Measure the pink muzzle and the lowest opaque row (hooves, excluding
// the translucent shadow) in native pixels within each fixed crop.
function pose(actor: Locator) {
  return actor.evaluate((canvas: HTMLCanvasElement) => {
    const { width, height } = canvas;
    const density = width / Number.parseFloat(canvas.style.width);
    const rgba = canvas.getContext("2d")?.getImageData(0, 0, width, height).data;
    if (!rgba) throw Error("Missing pasture canvas");
    let bottom = -1;
    let sum = 0;
    let count = 0;
    for (let p = 0; p < rgba.length; p += 4) {
      if (rgba[p + 3] !== 255) continue;
      bottom = Math.floor(p / (4 * width));
      if (
        Math.abs(rgba[p] - 243) < 10 &&
        Math.abs(rgba[p + 1] - 153) < 10 &&
        Math.abs(rgba[p + 2] - 129) < 10
      ) {
        sum += bottom;
        count++;
      }
    }
    return { muzzle: sum / count / density, hooves: bottom / density, density };
  });
}

test("the grazing cow notices the shuttle first, then the calf leaps and lands", async ({
  page,
}) => {
  const packs: string[] = [];
  page.on("request", (request) => {
    const path = request.url().split("/map/scene-dressing/hatschi/")[1];
    if (path) packs.push(path);
  });
  await page.clock.setFixedTime(new Date(58_000));
  await page.goto("/?view=-2016,666,6");
  const cow = page.locator('[data-route="zugweide-kuh-schreck"]');
  const calf = page.locator('[data-route="zugweide-kalb"]');
  for (const actor of [cow, calf]) {
    await expect.poll(async () => (await pose(actor)).density).toBeCloseTo(12);
  }
  expect(packs.sort()).toEqual(["actors.pack", "close.pack"]);
  const grazing = await pose(cow);
  const grounded = await pose(calf);
  await page.clock.setFixedTime(new Date(62_320));
  await expect.poll(async () => (await pose(cow)).muzzle).toBeLessThan(grazing.muzzle - 3);
  expect((await pose(calf)).hooves).toBeCloseTo(grounded.hooves);
  await page.clock.setFixedTime(new Date(62_630));
  await expect.poll(async () => (await pose(calf)).hooves).toBeLessThan(grounded.hooves - 1);
  await page.clock.setFixedTime(new Date(63_310));
  await expect.poll(async () => (await pose(calf)).hooves).toBeCloseTo(grounded.hooves);
  const coach = page.locator('.rural-coach[data-route="bodo"]:visible').first();
  await expect.poll(() => painted(coach)).toBe(true);
  // The stationary herd and the passing train remain separately selectable.
  const box = await cow.boundingBox();
  if (!box) throw Error("Missing cow");
  await page.mouse.click(box.x + box.width / 2, box.y + box.height / 2);
  await expect(page).toHaveURL(/#zugweide$/);
  await coach.press("Enter");
  await expect(page).toHaveURL(/#bodo$/);
});

test("a missing pasture close-up keeps all three base animals painted", async ({ page }) => {
  await page.clock.setFixedTime(new Date(144_000));
  await page.route("**/map/scene-dressing/hatschi/close.pack", (route) => route.abort());
  await page.goto("/?view=-2016,666,6");
  await page.waitForLoadState("networkidle");
  for (const cell of ["kuh-schreck", "kalb", "kuh-liegt"]) {
    const actor = page.locator(`[data-route="zugweide-${cell}"]`);
    await expect.poll(() => painted(actor)).toBe(true);
    expect((await pose(actor)).density).toBeCloseTo(2);
  }
});
