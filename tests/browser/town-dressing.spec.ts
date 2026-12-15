import { expect, type Locator, test } from "@playwright/test";
import encounters from "../../src/data/encounters.json";
import { painted } from "./neighbourhood-helpers";

// A companion cell of each dressed town scene, the story it belongs to and
// a moment, in milliseconds, at which the cell reacts to the story.
const scenes = [
  ["glanzparade", "reihe", "Den hält doch keiner!", 2500],
  ["doppelpass", "zaungast", "Doppelpass auf dem Bolzplatz", 2500],
] as const;

const view = (id: string) => {
  const site = encounters.find((entry) => entry.id === id);
  if (!site) throw Error(`Missing encounter ${id}`);
  return `/?view=${site.point.join(",")},6`;
};
const cell = (page: { locator(selector: string): Locator }, id: string, name: string) =>
  page.locator(`canvas[data-actor^="scene-dressing/${id}/${name}/"]`);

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
