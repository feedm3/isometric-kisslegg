import { expect, test } from "@playwright/test";
import works from "../../src/data/concrete-works-view.json";

test("the loading bay keeps its base while detail arrives and the shift follows the motion control", async ({
  page,
}, testInfo) => {
  const requests: string[] = [];
  page.on("request", (request) => {
    if (request.url().includes("/map/concrete-works/")) requests.push(request.url());
  });
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.install({ time: new Date(-1000) });
  await page.clock.pauseAt(new Date(0));
  await page.goto("/");
  const scene = page.getByRole("button", {
    name: "Betonwerk Rinninger Stolzenseeweg 9 Zum Ort",
    exact: true,
  });
  await expect(scene).toBeVisible();
  expect(requests).toEqual([]);

  const details = /\/map\/concrete-works\/-?\d+_-?\d+\.webp$/;
  await page.route(details, (route) => route.abort());
  await scene.click();
  await page.clock.runFor(64);
  await page.getByRole("button", { name: "Vergrößern" }).click();
  await page.clock.runFor(64);
  await expect.poll(() => requests.some((url) => details.test(url))).toBe(true);
  const base = page.locator('img[src$="/map/concrete-works/plant-decor.webp"]');
  await expect(base).toBeInViewport();
  await expect
    .poll(() => base.evaluate((el: HTMLImageElement) => el.naturalWidth))
    .toBeGreaterThan(0);
  await page.unroute(details);
  await page.goto(`/?view=${works.point.join(",")},6`);
  await expect(base).toBeHidden();
  const tower = page.locator('img.scene-decor-tile[src*="/map/concrete-works/"]');
  await expect.poll(() => tower.count()).toBeGreaterThan(0);
  await expect
    .poll(() =>
      tower.evaluateAll((images) =>
        images.every((el) => (el as HTMLImageElement).naturalWidth > 0),
      ),
    )
    .toBe(true);
  await expect
    .poll(() =>
      requests.some((url) =>
        /\/_atlas\/[a-f0-9]+\/map\/concrete-works\/models\/\d+\.rgba\.webp/.test(url),
      ),
    )
    .toBe(true);
  await page.waitForLoadState("networkidle");
  await page.screenshot({ path: testInfo.outputPath("mischturm-zoom-6.png") });
  const mixer = page.locator('.works-actor[data-route="fahrmischer"]');
  await expect(mixer).toBeInViewport();
  const pose = () => mixer.evaluate((actor: HTMLElement) => actor.style.transform);
  const stopped = await pose();
  await page.getByRole("button", { name: "Ebenen" }).click();
  const motion = page.getByRole("switch", { name: "Leben auf der Karte" });
  await expect(motion).not.toBeChecked();
  await motion.click();
  await page.clock.fastForward(1000);
  await expect.poll(pose).not.toBe(stopped);
  await page.keyboard.press("Escape");
  await page.getByRole("button", { name: /Parkfest mit Livemusik/ }).click();
  await page.clock.runFor(64);
  await expect(mixer).toBeHidden();
  await scene.click();
  await page.clock.runFor(64);
  await expect(mixer).toBeInViewport();
  await page.waitForLoadState("networkidle");
  await page.screenshot({ path: testInfo.outputPath("betonwerk.png") });
});
