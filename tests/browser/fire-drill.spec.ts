import { expect, test } from "@playwright/test";
import loops from "../../src/data/encounter-loops.json";
import dressing from "../../src/data/scene-dressing.json";
import { renderedView } from "./map-view";
import { painted } from "./neighbourhood-helpers";

const lf20 = dressing.feuerwehr.lf20;
const landscape = { width: 844, height: 390 };
const portrait = { width: 390, height: 844 };

test("the old garden race link still opens the race and updates the shared link", async ({
  page,
}) => {
  await page.goto("/#minifeuerwehr");
  await expect(page.locator(".discovery-caption")).toContainText(
    "Rennschnecke gegen Karottenflitzer",
  );
  await expect(page).toHaveURL(/#karottenflitzer$/);
});

for (const id of ["feuerwehr", "regenbogen", "karottenflitzer"]) {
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

test("rotating after zooming into the fire engine keeps the chosen scale", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.setViewportSize(portrait);
  await page.goto("/#feuerwehr");
  await expect(page.locator(".discovery-caption")).toBeVisible();
  await page.getByRole("button", { name: "Vergrößern", exact: true }).click();
  await expect(page).toHaveURL(/\?view=/);
  const { scale } = await renderedView(page);
  await page.setViewportSize(landscape);
  await expect
    .poll(() => page.locator(".map-canvas").evaluate((map) => map.clientHeight))
    .toBeLessThan(400);
  expect((await renderedView(page)).scale).toBeCloseTo(scale, 2);
});

for (const loop of [lf20, loops.feuerwehr, loops.regenbogen, loops.karottenflitzer]) {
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

test("the base LF 20 can open the whole drill even when its detail pack fails", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.setViewportSize({ width: 390, height: 790 });
  const pack = "**/map/scene-dressing/feuerwehr/close.pack";
  await page.route(pack, (route) => route.abort());
  const request = page.waitForEvent("requestfailed", (r) =>
    r.url().endsWith("/feuerwehr/close.pack"),
  );
  await page.goto(`/?view=${lf20.routes[0].point.join(",")},8`);
  await request;
  const truck = page.locator('canvas[data-route="feuerwehr-lf20"]');
  await expect.poll(() => painted(truck)).toBe(true);
  await expect(truck).toHaveJSProperty("width", lf20.frame.width);
  // Tap the silver equipment shutters while the basin lies outside this close-up.
  const box = await truck.boundingBox();
  if (!box) throw Error("Missing fire engine");
  await page.mouse.click(box.x + box.width * 0.58, box.y + box.height * 0.46);
  await expect(page).toHaveURL(/#feuerwehr$/);
  await expect(page.locator(".discovery-caption")).toContainText("Löschübung mit Badeente");
  await expect(truck).toBeInViewport({ ratio: 0.99 });
  await expect(page.locator('canvas[data-route="feuerwehr"]')).toBeInViewport({ ratio: 0.99 });
  await page.unroute(pack);
  await page.reload();
  await expect(truck).toHaveJSProperty("width", lf20.details.at(-1)?.groups[0].frame.width);
});
