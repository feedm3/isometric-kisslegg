import { expect, test } from "@playwright/test";

const flightEpoch = new Date("2026-01-01T10:00:00Z");

for (const [id, name, launch] of [
  ["segelflug-ask-13", "ASK 13", 0],
  ["segelflug-dg-300", "DG 300", 80],
  ["segelflug-twin-astir-ii-acro", "Twin Astir II Acro", 160],
] as const) {
  test(`the link follows the individual ${name} through flight and pause`, async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.clock.install({ time: new Date(+flightEpoch + launch * 1000) });
    await page.goto(`/#${id}`);
    const selected = page.locator(`.sailplane[data-model="${name}"]`);
    const centreError = () =>
      selected.evaluate((n) => {
        const r = n.getBoundingClientRect();
        const v = document.querySelector(".map-canvas")?.getBoundingClientRect();
        if (!v) throw new Error("Missing map canvas");
        return Math.hypot(
          (r.left + r.right - v.left - v.right) / 2,
          (r.top + r.bottom - v.top - v.bottom) / 2,
        );
      });
    const control = page.getByRole("button", { name: new RegExp(`^${name} `) });
    await expect(control).toHaveAttribute("aria-pressed", "true");
    await expect.poll(centreError).toBeLessThan(3);
    await page.getByRole("button", { name: "Optionen" }).click();
    const motion = page.getByRole("switch", { name: "Leben auf der Karte" });
    await motion.click();
    await page.clock.fastForward(24_000);
    await motion.click();
    await expect.poll(centreError).toBeLessThan(4);
    const width = (await selected.boundingBox())?.width;
    await page.mouse.move(160, 240);
    await page.mouse.wheel(0, 88);
    await expect.poll(async () => (await selected.boundingBox())?.width).toBeLessThan(width ?? 0);
    await expect.poll(centreError).toBeLessThan(4);
    await expect(control).toHaveAttribute("aria-pressed", "true");
    await control.click();
    await expect(control).toHaveAttribute("aria-pressed", "false");
    await expect(page).toHaveURL(/\?view=[^#]+$/);
    const map = page.locator(".leaflet-map-pane");
    await page.getByRole("button", { name: "Optionen" }).click();
    const camera = await map.getAttribute("style");
    await motion.click();
    await page.clock.fastForward(20_000);
    expect(await map.getAttribute("style")).toBe(camera);
    await page
      .getByRole("list", { name: "Szenen" })
      .getByRole("button", { name: new RegExp(`^${name} `) })
      .click();
    await expect(control).toHaveAttribute("aria-pressed", "true");
    await expect(selected).toBeInViewport();
  });
}

test("the moving ICE camera advances on each display frame and closes in place", async ({
  page,
}) => {
  const epoch = new Date("2026-01-01T10:00:00Z");
  await page.clock.install({ time: epoch });
  await page.clock.pauseAt(new Date(+epoch + 1000));
  await page.goto("/#ice");
  await expect(page.getByRole("button", { name: /^ICE / })).toHaveAttribute("aria-pressed", "true");
  await page.clock.fastForward(108000);
  await page.clock.runFor(64);
  const camera = page.locator(".leaflet-map-pane");
  const location = () =>
    camera.evaluate((n) => {
      const transform = new DOMMatrix(getComputedStyle(n).transform);
      return [transform.e, transform.f];
    });
  const points = [await location()];
  for (let i = 0; i < 24; i++) {
    await page.clock.runFor(16);
    points.push(await location());
  }
  const steps = points.slice(1).map(([x, y], i) => Math.hypot(x - points[i][0], y - points[i][1]));
  expect(Math.min(...steps)).toBeGreaterThan(0.1);
  expect(Math.max(...steps)).toBeLessThan(2 * Math.min(...steps));
  const control = page.getByRole("button", { name: /^ICE / });
  await control.dispatchEvent("click");
  await expect(control).toHaveAttribute("aria-pressed", "false");
  const still = await location();
  await page.clock.runFor(800);
  expect(await location()).toEqual(still);
});

test("a cold glider link frames the aircraft before its model arrives", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date(+flightEpoch + 80_000));
  let release!: () => void;
  const gate = new Promise<void>((resolve) => {
    release = resolve;
  });
  await page.route("**/map/gliders/flight.bin", async (route) => {
    await gate;
    await route.continue();
  });
  const request = page.waitForRequest("**/map/gliders/flight.bin");
  await page.goto("/#segelflug-dg-300", { waitUntil: "domcontentloaded" });
  await request;
  const overview = page.locator('img[src$="/map/region-overview.webp"]');
  const before = await overview.boundingBox();
  release();
  await expect(page.locator('.sailplane[data-model="DG 300"]')).toBeInViewport();
  expect(await overview.boundingBox()).toEqual(before);
});

test("holding the mouse keeps the drag origin fixed while a glider flies", async ({ page }) => {
  await page.clock.install({ time: new Date(+flightEpoch + 180_000) });
  await page.goto("/#segelflug-twin-astir-ii-acro");
  await expect(page.locator('.sailplane[data-model="Twin Astir II Acro"]')).toBeInViewport();
  const camera = page.locator(".leaflet-map-pane");
  const point = () =>
    camera.evaluate((n) => {
      const t = new DOMMatrix(getComputedStyle(n).transform);
      return [t.e, t.f];
    });
  await page.mouse.move(240, 450);
  await page.mouse.down();
  const start = await point();
  await page.clock.runFor(350);
  expect(await point()).toEqual(start);
  await page.mouse.move(300, 450, { steps: 5 });
  await page.clock.runFor(32);
  const end = await point();
  expect(end[0] - start[0]).toBeCloseTo(60, 0);
  expect(end[1] - start[1]).toBeCloseTo(0, 0);
  await page.mouse.up();
  await expect(page.getByRole("button", { name: /^Twin Astir II Acro / })).toHaveAttribute(
    "aria-pressed",
    "false",
  );
});
