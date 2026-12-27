import { expect, test } from "@playwright/test";
import loops from "../../src/data/encounter-loops.json";
import dressing from "../../src/data/scene-dressing.json";
import { renderedView } from "./map-view";
import { framedEncounters, painted } from "./neighbourhood-helpers";

const lf20 = dressing.feuerwehr.lf20;
const landscape = { width: 844, height: 390 };
const portrait = { width: 390, height: 844 };

for (const id of framedEncounters) {
  test(`${id} fits between the caption and zoom controls in landscape`, async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.setViewportSize(landscape);
    await page.goto(`/#${id}`);
    const caption = page.locator(".discovery-caption");
    const controls = page.locator(".zoom-tools");
    await expect(caption).toBeVisible();
    await expect(controls).toBeVisible();
    for (const route of id === "feuerwehr" ? [id, "feuerwehr-lf20"] : [id]) {
      const actor = page.locator(`canvas[data-route="${route}"]`);
      await expect.poll(() => painted(actor)).toBe(true);
      await expect
        .poll(() =>
          actor.evaluate((canvas) => {
            const scene = canvas.getBoundingClientRect();
            const top = document.querySelector(".discovery-caption")?.getBoundingClientRect();
            const bottom = document.querySelector(".zoom-tools")?.getBoundingClientRect();
            return top && bottom && Math.min(scene.top - top.bottom, bottom.top - scene.bottom);
          }),
        )
        .toBeGreaterThan(0);
    }
    const scale = async () => (await renderedView(page)).scale;
    const initial = await scale();
    await page.setViewportSize(portrait);
    await expect.poll(scale).toBeGreaterThan(initial);
    await page.setViewportSize(landscape);
    await expect.poll(scale).toBeCloseTo(initial, 2);
    await expect(page).toHaveURL(new RegExp(`#${id}$`));
  });
}

for (const loop of [lf20, ...framedEncounters.map((id) => loops[id])]) {
  const { id, point } = loop.routes[0];
  test(`${id} retains its detail and wraps to the opening pose at maximum zoom`, async ({
    page,
  }) => {
    await page.clock.setFixedTime(719_990);
    await page.goto(`/?view=${point.join(",")},8`);
    const canvas = page.locator(`canvas[data-route="${id}"]`);
    await expect(canvas).toHaveJSProperty("width", loop.details.at(-1)?.groups[0].frame.width);
    await expect.poll(() => painted(canvas)).toBe(true);
    const frame = () => canvas.evaluate((node: HTMLCanvasElement) => node.toDataURL());
    const opening = await frame();
    // Require a repaint in between, so a stopped clock cannot pass the seam check.
    await page.clock.setFixedTime(722_250);
    await expect.poll(frame).not.toBe(opening);
    await page.clock.setFixedTime(720_010);
    await expect.poll(frame).toBe(opening);
    expect((await renderedView(page)).scale).toBeCloseTo(32, 1);
  });
}
