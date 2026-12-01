import { expect, test } from "@playwright/test";

test("the schoolyard shows children climbing the net and pauses their movement", async ({
  page,
}) => {
  await page.goto("/#grundschule");
  await expect(
    page.locator('.schoolyard-decor:visible, .scene-decor-tile[src*="/schoolyard-close/"]').first(),
  ).toBeInViewport();
  await expect(page.locator(".schoolyard-person")).toHaveCount(11);
  const climbers = page.locator('.schoolyard-person[data-route^="climb-"]');
  await expect(climbers).toHaveCount(4);
  for (const child of await climbers.all()) await expect(child).toBeInViewport();
  await expect(page.locator('.schoolyard-person[data-route^="teacher-"]')).toHaveCount(3);
  const pose = () => climbers.first().evaluate((el: HTMLCanvasElement) => el.toDataURL());
  const motion = page.getByRole("switch", { name: "Leben auf der Karte" });
  await motion.click();
  const frozen = await pose();
  await page.waitForTimeout(300);
  expect(await pose()).toEqual(frozen);
  await motion.click();
  await expect.poll(pose).not.toEqual(frozen);
  await page.getByRole("button", { name: "Ganze Region zeigen" }).click();
  await expect(climbers.first()).toBeHidden();
});
