import { expect, type Locator, test } from "@playwright/test";
import encounters from "../../src/data/encounters.json";
import { painted } from "./neighbourhood-helpers";

// A companion cell of each dressed town scene, the story it belongs to and
// a moment, in milliseconds, at which the cell reacts to the story.
const scenes = [
  ["realschule", "bank", "Landeplatz Lehrerfrisur", 2750],
  ["pausenaufsicht", "pausenverkauf", "Die Pausenaufsicht hebt ab", 1250],
  ["beinschuss", "jubel", "Zweimal ausgetrickst!", 1500],
  ["glanzparade", "reihe", "Den hält doch keiner!", 2500],
  ["doppelpass", "zaungast", "Doppelpass auf dem Bolzplatz", 2500],
  ["hochzeitsfoto", "gaeste", "Alle mal lächeln!", 3000],
  ["bluetenregen", "petalkind", "Opa blüht auf", 3000],
  ["eisnase", "tisch", "Eine Nase voll Erdbeereis", 3000],
] as const;

const view = (id: string) => {
  const site = encounters.find((entry) => entry.id === id);
  if (!site) throw Error(`Missing encounter ${id}`);
  return `/?view=${site.point.join(",")},6`;
};
const cell = (page: { locator(selector: string): Locator }, id: string, name: string) =>
  page.locator(`canvas[data-actor^="scene-dressing/${id}/${name}/"]`);
const order = (canvas: Locator) => canvas.evaluate((node) => Number(getComputedStyle(node).zIndex));

for (const [id, name, title, moment] of scenes) {
  test(`${name} moves with ${id} and opens its story`, async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.clock.setFixedTime(new Date(0));
    await page.goto(view(id));
    const canvas = cell(page, id, name);
    await expect.poll(() => painted(canvas)).toBe(true);
    await page.waitForLoadState("networkidle");
    const frame = () => canvas.evaluate((node: HTMLCanvasElement) => node.toDataURL());
    const still = await frame();
    await page.clock.setFixedTime(new Date(moment));
    await expect.poll(frame).toBe(still);
    await page.emulateMedia({ reducedMotion: "no-preference" });
    await expect.poll(frame).not.toBe(still);
    const spot = await canvas.evaluate((node: HTMLCanvasElement) => {
      const box = node.getBoundingClientRect();
      const pixels = node.getContext("2d")?.getImageData(0, 0, node.width, node.height).data;
      if (!pixels) throw Error("No canvas");
      // The middle of the longest opaque run: a body, not a hairline.
      let best = { length: 0, x: 0, y: 0 };
      for (let y = 0; y < node.height; y++) {
        let run = 0;
        for (let x = 0; x <= node.width; x++) {
          if (x < node.width && pixels[(y * node.width + x) * 4 + 3] === 255) run++;
          else {
            if (run > best.length) best = { length: run, x: x - run / 2, y };
            run = 0;
          }
        }
      }
      return {
        x: box.x + (best.x * box.width) / node.width,
        y: box.y + ((best.y + 0.5) * box.height) / node.height,
      };
    });
    await page.mouse.click(spot.x, spot.y);
    await expect(page.locator(".discovery-caption")).toContainText(title);
  });
}

test("the bar table and the pigeons stand in front of the ice-cream story", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date(0));
  await page.goto(view("eisnase"));
  const story = page.locator('canvas[data-map-activity="eisnase"]');
  const table = cell(page, "eisnase", "tisch");
  const pigeons = cell(page, "eisnase", "tauben");
  await expect.poll(() => painted(table)).toBe(true);
  await expect.poll(() => painted(pigeons)).toBe(true);
  // Both lie south of the story, so they are drawn over it, the table last.
  expect(await order(pigeons)).toBeGreaterThan(await order(story));
  expect(await order(table)).toBeGreaterThan(await order(pigeons));
  // The Linde table begins below the story's canvas and leaves it readable.
  const [above, below] = await Promise.all([story.boundingBox(), table.boundingBox()]);
  if (!above || !below) throw Error("Missing café canvases");
  expect(below.y).toBeGreaterThanOrEqual(above.y + above.height - 8);
});

test("one wedding party serves both stories on the green", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date(3000));
  await page.goto(view("hochzeitsfoto"));
  const car = cell(page, "hochzeitsfoto", "auto");
  const guests = cell(page, "hochzeitsfoto", "gaeste");
  const toddler = cell(page, "bluetenregen", "petalkind");
  for (const canvas of [car, guests, toddler]) await expect.poll(() => painted(canvas)).toBe(true);
  // Only the photograph carries a ground layer. The petal shower adds none.
  await expect(
    page.locator('img.scene-decor-tile[src*="/scene-dressing/hochzeitsfoto/"]'),
  ).toBeVisible();
  await expect(page.locator('img[src*="/scene-dressing/bluetenregen/"]')).toHaveCount(0);
  // Cream body of the parked car: sunlit tone of #f2e8cf.
  const cream = await car.evaluate((node: HTMLCanvasElement) => {
    const pixels = node.getContext("2d")?.getImageData(0, 0, node.width, node.height).data;
    if (!pixels) throw Error("No canvas");
    let count = 0;
    for (let i = 0; i < pixels.length; i += 4)
      if (pixels[i + 3] === 255 && pixels[i] > 215 && pixels[i + 1] > 205 && pixels[i + 2] > 170)
        count++;
    return count / (node.width * node.height);
  });
  expect(cream).toBeGreaterThan(0.1);
});
