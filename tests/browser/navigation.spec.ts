import { expect, test } from "@playwright/test";

test("the overview control becomes available when the map is ready to navigate", async ({
  page,
}) => {
  const { promise: scripts, resolve: resume } = Promise.withResolvers<void>();
  await page.route(/\/_next\/static\/.*\.js$/, async (route) => {
    await scripts;
    await route.continue();
  });
  const overview = page.getByRole("button", { name: "Kißlegg – zur Kartenübersicht" });
  try {
    await page.goto("/", { waitUntil: "commit" });
    await expect(overview).toBeDisabled();
  } finally {
    resume();
  }
  await overview.click();
  const town = page.locator('img[src$="/map/overview.webp"]');
  await expect
    .poll(() => town.evaluate((image) => image.getBoundingClientRect().width))
    .toBeLessThan(4096);
});

test("the guide releases the map width and retains its state on reopening", async ({ page }) => {
  await page.setViewportSize({ width: 850, height: 750 });
  await page.goto("/");
  const guide = page.getByRole("complementary", { name: "Ortsverzeichnis" });
  const canvas = page.locator(".map-canvas");
  const names = guide.getByRole("switch", { name: "Ortsnamen" });
  await names.click();
  const width = await canvas.evaluate((node) => node.getBoundingClientRect().width);
  const labels = await guide
    .locator(".view-options button > span:first-of-type")
    .evaluateAll((nodes) =>
      nodes.map((n) => [n.getBoundingClientRect().left, getComputedStyle(n).textAlign]),
    );
  expect(new Set(labels.map(([x]) => x)).size).toBe(1);
  expect(labels.every(([, align]) => align === "start" || align === "left")).toBe(true);
  await guide.getByRole("button", { name: "Ortsverzeichnis schließen" }).click();
  await expect(guide).toBeHidden();
  await expect
    .poll(async () => await canvas.evaluate((node) => node.getBoundingClientRect().width))
    .toBeGreaterThan(width + 200);
  const open = page.getByRole("button", { name: "Orte entdecken" });
  await expect(open).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(guide).toBeVisible();
  await expect(names).not.toBeChecked();
  await expect(guide.getByRole("button", { name: "Ortsverzeichnis schließen" })).toBeFocused();
  await expect
    .poll(async () => await canvas.evaluate((node) => node.getBoundingClientRect().width))
    .toBe(width);
});

test("a wheel notch zooms promptly in both directions and small trackpad events accumulate", async ({
  page,
}) => {
  await page.goto("/");
  const image = page.locator('img[src$="/map/overview.webp"]');
  await expect(image).toBeVisible();
  const width = async () => await image.evaluate((node) => node.getBoundingClientRect().width);
  const initial = await width();
  await page.mouse.move(350, 340);
  await page.mouse.wheel(0, -100);
  await expect.poll(width).toBeGreaterThan(initial * 1.8);
  await page.mouse.wheel(0, 100);
  await expect.poll(width).toBeCloseTo(initial, -1);
  for (let i = 0; i < 6; i++) await page.mouse.wheel(0, -4);
  await expect.poll(width).toBeGreaterThan(initial * 1.12);
  expect(await width()).toBeLessThan(initial * 1.3);
});

test("the bike park has moving riders, a pause control and a linkable guide entry", async ({
  page,
}, info) => {
  await page.goto("/#bikepark");
  await expect(page.getByRole("heading", { name: "Bikepark Kißlegg" })).toBeVisible();
  const rider = page.locator(".bike-rider").first();
  await expect(rider).toBeInViewport();
  const pose = () => rider.evaluate((node) => node.style.transform);
  const initial = await pose();
  await expect.poll(pose).not.toBe(initial);
  await page.getByRole("switch", { name: "Leben auf der Karte" }).click();
  const paused = await pose();
  await page.waitForTimeout(240);
  expect(await pose()).toBe(paused);
  await page.getByRole("button", { name: "Vergrößern", exact: true }).click();
  await page.waitForLoadState("networkidle");
  await page.screenshot({ path: info.outputPath("bikepark.png") });
  await page.getByRole("button", { name: "Ganze Region zeigen" }).click();
  await expect(rider).toBeHidden();
  await expect(rider).toHaveJSProperty("width", 1);
});

test("rapid camera commands survive a button zoom", async ({ page }) => {
  await page.goto("/#palace");
  const overview = page.locator('img[src$="/map/overview.webp"]');
  await expect(overview).toBeVisible();
  const width = await overview.evaluate((n) => n.getBoundingClientRect().width);
  await page.evaluate(() => {
    document.querySelector<HTMLButtonElement>('[aria-label="Verkleinern"]')?.click();
    document.querySelector(".map-canvas")?.dispatchEvent(
      new WheelEvent("wheel", {
        bubbles: true,
        cancelable: true,
        deltaY: 100,
        clientX: 480,
        clientY: 360,
      }),
    );
  });
  await expect
    .poll(() => overview.evaluate((n) => n.getBoundingClientRect().width))
    .toBeLessThan(width * 0.45);
  await page.evaluate(() => {
    document.querySelector<HTMLButtonElement>('[aria-label="Vergrößern"]')?.click();
    document.querySelector<HTMLButtonElement>('[aria-label="Ganze Region zeigen"]')?.click();
  });
  await expect(page.locator(".village-pin")).toHaveCount(4);
  await expect
    .poll(() => overview.evaluate((n) => n.getBoundingClientRect().width))
    .toBeLessThan(width * 0.18);
});

test("trackpad momentum cannot cancel a place selection or replay an earlier gesture", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Kißlegg – zur Kartenübersicht" }).click();
  const image = page.locator('img[src$="/map/overview.webp"]');
  await expect(image).toBeVisible();
  const width = () => image.evaluate((img) => img.getBoundingClientRect().width);
  await expect.poll(width).toBeLessThan(4096);
  const initial = await width();
  await page
    .getByRole("button", { name: "Altes Schloss Schloss am See" })
    .evaluate((button: HTMLButtonElement) => {
      const wheel = (deltaY: number) =>
        document
          .querySelector(".map-canvas")
          ?.dispatchEvent(new WheelEvent("wheel", { deltaY, bubbles: true, cancelable: true }));
      wheel(300);
      button.click();
      wheel(2);
    });
  await expect.poll(width).toBeGreaterThan(initial * 1.5);
  const selected = await width();
  await page.mouse.move(350, 340);
  await page.mouse.wheel(0, 2);
  await page.evaluate(
    () =>
      new Promise<void>((done) => requestAnimationFrame(() => requestAnimationFrame(() => done()))),
  );
  expect(await width()).toBe(selected);
});

test("zoom buttons apply relative to the preceding wheel or destination", async ({ page }) => {
  await page.goto("/#palace");
  const image = page.locator('img[src$="/map/overview.webp"]');
  await expect(image).toBeVisible();
  const width = () => image.evaluate((img) => img.getBoundingClientRect().width);
  const initial = await width();
  await page.evaluate(() => {
    document
      .querySelector(".map-canvas")
      ?.dispatchEvent(new WheelEvent("wheel", { deltaY: 100, cancelable: true }));
    document.querySelector<HTMLButtonElement>('[aria-label="Verkleinern"]')?.click();
  });
  await expect.poll(width).toBeCloseTo(initial * 2 ** -1.5, -1);
  const region = page.getByRole("button", { name: "Ganze Region zeigen" });
  await region.click();
  await expect(page.locator(".village-pin")).toHaveCount(4);
  const regional = await width();
  await page.goto("/#palace");
  await expect.poll(width).toBeCloseTo(initial, -1);
  await region.evaluate((button: HTMLButtonElement) => {
    button.click();
    document.querySelector<HTMLButtonElement>('[aria-label="Vergrößern"]')?.click();
  });
  await expect.poll(width).toBeCloseTo(regional * 2 ** 0.5, -1);
});
