import { expect, test } from "@playwright/test";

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
  const image = page.locator('img[src="/map/overview.webp"]');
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
