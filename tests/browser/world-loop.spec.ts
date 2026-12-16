import { expect, type Page, test } from "@playwright/test";

const epoch = Date.parse("2026-01-01T10:00:00Z");

function duck(page: Page) {
  return page.locator('canvas.pond-duck[data-route="mallard-1"]');
}

function position(page: Page) {
  return duck(page).evaluate((element: HTMLCanvasElement) => {
    const at = new DOMMatrix(element.style.transform);
    return [at.e, at.f];
  });
}

test("two tabs share actor positions, including reload and the twelve-minute seam", async ({
  context,
  page,
}) => {
  const second = await context.newPage();
  await page.clock.setFixedTime(epoch + 719_950);
  await page.goto("/#schlosspark-enten");
  await expect(duck(page)).toBeVisible();
  const before = await position(page);

  await second.clock.setFixedTime(epoch + 720_050);
  await second.goto("/#schlosspark-enten");
  await expect(duck(second)).toBeVisible();
  const after = await position(second);
  const seamDistance = Math.hypot(after[0] - before[0], after[1] - before[1]);
  expect(seamDistance).toBeGreaterThan(0.01);
  expect(seamDistance).toBeLessThan(0.5);

  await page.clock.setFixedTime(epoch + 720_050);
  await expect.poll(() => position(page)).toEqual(after);
  await page.reload();
  await expect(duck(page)).toBeVisible();
  expect(await position(page)).toEqual(after);

  await page.getByRole("button", { name: "Optionen", exact: true }).click();
  const motion = page.getByRole("switch", { name: "Leben auf der Karte" });
  await motion.click();
  await Promise.all([page, second].map((tab) => tab.clock.setFixedTime(epoch + 740_050)));
  await expect.poll(() => position(second)).not.toEqual(after);
  expect(await position(page)).toEqual(after);
  await motion.click();
  const live = await position(second);
  await expect.poll(() => position(page)).toEqual(live);
});
