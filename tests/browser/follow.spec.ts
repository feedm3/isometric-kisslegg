import { expect, test } from "@playwright/test";

for (const [id, name] of [
  ["segelflug-ask-13", "ASK 13"],
  ["segelflug-dg-300", "DG 300"],
  ["segelflug-twin-astir-ii-acro", "Twin Astir II Acro"],
]) {
  test(`the link follows the individual ${name} through flight and pause`, async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.clock.install();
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
    const control = page.getByRole("button", { name: `${name} folgen` });
    await expect(control).toHaveAttribute("aria-pressed", "true");
    await expect.poll(centreError).toBeLessThan(3);
    const motion = page.getByRole("switch", { name: "Leben auf der Karte" });
    await motion.click();
    await page.clock.fastForward(24_000);
    await motion.click();
    await expect.poll(centreError).toBeLessThan(4);
    await page.getByRole("button", { name: "Verfolgung schließen" }).click();
    await expect(control).toHaveCount(0);
    await expect(page).toHaveURL(/\?view=[^#]+$/);
    const map = page.locator(".leaflet-map-pane");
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
  await expect(page.getByRole("button", { name: "ICE folgen" })).toHaveAttribute(
    "aria-pressed",
    "true",
  );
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
  await page.getByRole("button", { name: "Verfolgung schließen" }).dispatchEvent("click");
  await expect(page.getByRole("button", { name: "ICE folgen" })).toHaveCount(0);
  const still = await location();
  await page.clock.runFor(800);
  expect(await location()).toEqual(still);
});
