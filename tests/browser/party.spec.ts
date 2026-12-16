import { expect, test } from "@playwright/test";

test("the park guide opens the party, pausing freezes its guests, and the region hides it", async ({
  page,
}) => {
  await page.clock.install();
  await page.goto("/#park");
  await page.getByRole("button", { name: "Zum Parkfest" }).click();
  await expect(page).toHaveURL(/#parkfest$/);
  const dancer = page.locator('canvas.party-guest[data-route^="step-"]').first();
  await expect(dancer).toBeInViewport();
  await page.getByRole("button", { name: "Optionen" }).click();
  const motion = page.getByRole("switch", { name: "Leben auf der Karte" });
  await motion.click();
  const pose = () => dancer.evaluate((n: HTMLCanvasElement) => [n.style.transform, n.toDataURL()]);
  const still = await pose();
  await page.clock.runFor(320);
  expect(await pose()).toEqual(still);
  await motion.click();
  await expect.poll(pose).not.toEqual(still);
  await page.evaluate(() => {
    location.hash = "region";
  });
  await expect(dancer).toBeHidden();
});
