import { expect, test } from "@playwright/test";

const opacities = (nodes: Element[]) =>
  nodes.map((node) => {
    const own = Number(getComputedStyle(node).opacity);
    const scene = node.closest(".street-scene");
    return own * Number(scene ? getComputedStyle(scene).opacity : 1);
  });

test("station trains stay whole until the railway takes them over", async ({ page }) => {
  await page.clock.setFixedTime(new Date(0));
  await page.goto("/?view=1034,-80,0");
  const station = page.locator(".train-car:visible");
  const railway = page.locator(".rural-coach:visible");
  await expect(station.first()).toBeVisible();
  await page.evaluate(() => {
    const seen: number[] = [];
    Object.assign(window, { seen });
    const sample = () => {
      const car = [...document.querySelectorAll<HTMLElement>(".train-car")].find(
        (node) => node.getClientRects().length,
      );
      const scene = car?.closest(".street-scene");
      if (scene) seen.push(Number(getComputedStyle(scene).opacity));
      requestAnimationFrame(sample);
    };
    sample();
  });
  await page.getByRole("button", { name: "Verkleinern", exact: true }).click();
  await expect(station).toHaveCount(0);
  await expect(railway.first()).toBeVisible();
  const seen = await page.evaluate(() => (window as unknown as { seen: number[] }).seen);
  expect(seen.length).toBeGreaterThan(3);
  expect(Math.min(...seen)).toBe(1);
});

test("a driver fades during the zoom that removes them", async ({ page }) => {
  await page.clock.setFixedTime(new Date(0));
  await page.goto("/?view=7181,4126,2");
  const driver = page.locator('[data-route="aldi-driver"]');
  await expect(driver).toBeVisible();
  expect((await driver.evaluateAll(opacities))[0]).toBe(1);
  await driver.evaluate((node: HTMLElement) => {
    const seen: number[] = [];
    Object.assign(window, { seen });
    const sample = () => {
      if (node.hidden) return;
      seen.push(Number(getComputedStyle(node).opacity));
      requestAnimationFrame(sample);
    };
    sample();
  });
  await page.getByRole("button", { name: "Verkleinern", exact: true }).click();
  await expect(driver).toBeHidden();
  const seen = await page.evaluate(() => (window as unknown as { seen: number[] }).seen);
  expect(seen.some((opacity) => opacity > 0.1 && opacity < 0.9)).toBe(true);
  expect(seen.at(-1)).toBeLessThan(0.3);
});

test("the moor hike lets go of the camera once its walkers are too small", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date(0));
  await page.goto("/#burgermoos");
  const zoomOut = page.getByRole("button", { name: "Verkleinern", exact: true });
  const zoom = () => Number(new URL(page.url()).searchParams.get("view")?.split(",")[2] ?? 6);
  await expect(page.locator(".drive-follow")).toBeVisible();
  for (let i = 0; i < 12 && (await page.locator(".drive-follow").count()); i++) {
    await zoomOut.click();
  }
  await expect(page.locator(".drive-follow,.actor-highlight")).toHaveCount(0);
  await expect.poll(zoom).toBeGreaterThanOrEqual(1.5);
  expect(zoom()).toBeLessThan(2);
});

test("a settlement name keeps clear of a scene in a wide view", async ({ page }) => {
  await page.clock.setFixedTime(new Date(0));
  await page.goto("/?view=728,5282,1.25");
  const scene = page.locator('[data-route="hochzeitsfoto"]');
  await expect(scene).toBeVisible();
  const name = page.locator(".settlement-name span").filter({ hasText: "Bärenweiler" });
  const figures = await scene.boundingBox();
  const label = await name.first().boundingBox();
  if (!figures || !label) throw Error("Missing wedding or settlement name");
  const apart =
    label.y >= figures.y + figures.height ||
    label.y + label.height <= figures.y ||
    label.x >= figures.x + figures.width ||
    label.x + label.width <= figures.x;
  expect(apart).toBe(true);
});
