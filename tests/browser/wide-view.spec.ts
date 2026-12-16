import { expect, type Page, test } from "@playwright/test";

// Records every opacity transition with the value it ends at. Sampling the
// opacity per frame instead would depend on the frame rate of the runner.
async function recordFades(page: Page) {
  await page.evaluate(() => {
    const fades: { target: string; to: string }[] = [];
    Object.assign(window, { fades });
    document.addEventListener("transitionrun", (event) => {
      const node = event.target as HTMLElement;
      if (event.propertyName !== "opacity" || !node.closest(".street-scene")) return;
      const target = node.dataset.route ?? (node.querySelector(".train-car") ? "station" : "scene");
      // The inline value is where the running transition ends.
      fades.push({ target, to: node.style.opacity || "1" });
    });
  });
}

const fades = (page: Page) =>
  page.evaluate(() => (window as unknown as { fades: { target: string; to: string }[] }).fades);

test("station trains stay whole until the railway takes them over", async ({ page }) => {
  await page.clock.setFixedTime(new Date(0));
  await page.goto("/?view=1034,-80,0");
  const station = page.locator(".train-car:visible");
  await expect(station.first()).toBeVisible();
  await recordFades(page);
  await page.getByRole("button", { name: "Verkleinern", exact: true }).click();
  await expect(station).toHaveCount(0);
  await expect(page.locator(".rural-coach:visible").first()).toBeVisible();
  expect((await fades(page)).filter(({ target }) => target === "station")).toEqual([]);
});

test("a driver fades during the zoom that removes them", async ({ page }) => {
  await page.clock.setFixedTime(new Date(0));
  await page.goto("/?view=7181,4126,2");
  const driver = page.locator('[data-route="aldi-driver"]');
  await expect(driver).toBeVisible();
  await expect(driver).toHaveCSS("opacity", "1");
  await recordFades(page);
  await page.getByRole("button", { name: "Verkleinern", exact: true }).click();
  await expect(driver).toBeHidden();
  expect(await fades(page)).toContainEqual({ target: "aldi-driver", to: "0" });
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
