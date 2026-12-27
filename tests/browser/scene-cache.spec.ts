import { expect, test } from "@playwright/test";
import { paintedFrame, sceneShots } from "../../scripts/scene-shots.mjs";
import { framedEncounters } from "./neighbourhood-helpers";

test("the cycling school survives a quick return, releases a long absence, then paints again", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.install({ time: new Date("2026-01-01T10:00:00Z") });
  await page.goto("/#fahrradschule");
  const school = page.locator('[data-scene-id="fahrradschule"]');
  const first = school.locator(".cycling-lesson").first();
  const go = async (title: string) => {
    await page
      .getByRole("list", { name: "Szenen", exact: true })
      .getByRole("button", { name: new RegExp(`^${title}`) })
      .click();
  };
  await page.waitForFunction(paintedFrame, sceneShots.fahrradschule);
  await first.evaluate((node) => node.setAttribute("data-visit", "one"));
  await go("Parkfest");
  await expect(school).toHaveAttribute("hidden", "");
  await page.waitForFunction(paintedFrame, sceneShots.parkfest);

  await page.clock.fastForward(12_000);
  await go("Radfahrstunde");
  await page.waitForFunction(paintedFrame, sceneShots.fahrradschule);
  await page.clock.fastForward(18_000);
  await expect(first).toHaveAttribute("data-visit", "one");
  await go("Parkfest");
  await expect(school).toHaveAttribute("hidden", "");
  await page.waitForFunction(paintedFrame, sceneShots.parkfest);
  await page.clock.fastForward(30_000);
  await expect(school.locator("canvas,img")).toHaveCount(0);
  await page.waitForFunction(paintedFrame, sceneShots.parkfest);
  await go("Radfahrstunde");
  await page.waitForFunction(paintedFrame, sceneShots.fahrradschule);
  await expect(first).not.toHaveAttribute("data-visit", "one");
  await expect(page.locator(".scene-errors")).toBeEmpty();
});

for (const id of ["wald-dinos", "apfel-im-hut", "burgermoos", ...framedEncounters] as const) {
  test(`${id} rebuilds its artwork after leaving the scene behind`, async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.clock.install({ time: new Date("2026-01-01T10:00:01.500Z") });
    await page.goto(`/#${id}`);
    const scene = page.locator(`[data-scene-id="${id}"]`);
    await page.waitForFunction(paintedFrame, sceneShots[id]);
    await expect(scene.locator("canvas").first()).toBeAttached();
    await page.evaluate(() => {
      location.hash = "segelflug";
    });
    await expect(scene).toHaveAttribute("hidden", "");
    await page.clock.fastForward(30_000);
    await expect(scene.locator("canvas,img")).toHaveCount(0);
    await page.evaluate((id) => {
      location.hash = id;
    }, id);
    await page.waitForFunction(paintedFrame, sceneShots[id]);
    await expect(page.locator(".scene-errors")).toBeEmpty();
  });
}
