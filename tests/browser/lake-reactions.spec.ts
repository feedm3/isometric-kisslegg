import { expect, test } from "@playwright/test";
import { paintedSize } from "./model-scale";
import { toggleMotion } from "./neighbourhood-helpers";

for (const [id, t] of [
  ["platsch-am-obersee", 10875],
  ["knapp-am-haken-vorbei", 13167],
  ["seegespenst", 6167],
] as const) {
  test(`#${id} frames the scattering fish inside the phone highlight`, async ({ page }) => {
    await page.setViewportSize({ width: 320, height: 640 });
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.clock.setFixedTime(t);
    await page.goto(`/#${id}`);
    await expect(page.locator(".actor-highlight")).toBeAttached();
    const fish = page.locator(".fish-shoal:visible");
    await expect(fish).toBeInViewport();
    const margin = await fish.evaluate((canvas: HTMLCanvasElement) => {
      const marker = document.querySelector<HTMLElement>(".actor-highlight");
      const pixels = canvas.getContext("2d")?.getImageData(0, 0, canvas.width, canvas.height).data;
      if (!marker || !pixels) throw Error("Missing fish or highlight");
      const { x, y } = marker.getBoundingClientRect();
      const radius = Number.parseFloat(marker.style.getPropertyValue("--diameter")) / 2;
      const rect = canvas.getBoundingClientRect();
      let outer = 0;
      for (let i = 3; i < pixels.length; i += 4) {
        if (pixels[i] < 40) continue;
        const n = i >> 2;
        const dx = rect.x + (((n % canvas.width) + 0.5) * rect.width) / canvas.width - x;
        const dy =
          rect.y + ((Math.floor(n / canvas.width) + 0.5) * rect.height) / canvas.height - y;
        outer = Math.max(outer, Math.hypot(dx, dy));
      }
      if (!outer) throw Error("No fish painted");
      return Math.min(radius - outer, x - radius, innerWidth - x - radius);
    });
    expect(margin, id).toBeGreaterThan(2);
  });
}

for (const [site, camera, contact, nextSplash] of [
  ["Zellersee", "1399,2341,7", 12_500, 6_000],
  ["Obersee", "-582,-666,7", 10_208, 10_000],
  ["Lautersee", "903,5815,7", 5_500, 6_000],
] as const) {
  test(`${site} sends a short wake only when the fish are nearby`, async ({ page }) => {
    await page.clock.setFixedTime(contact - 80);
    await page.goto(`/?view=${camera}`);
    const wake = page.locator(".lake-wake");
    const school = page.locator(".fish-shoal:visible");
    await expect(school).toBeInViewport();
    await expect(wake).toHaveCount(0);
    await page.clock.setFixedTime(contact + 370);
    await expect(wake).toBeInViewport();
    await expect.poll(async () => (await paintedSize(wake)).width).toBeGreaterThan(5);
    expect((await paintedSize(wake)).margin).toBeGreaterThan(0.5);
    await expect(page.locator(".lake-ripple")).toHaveCount(0);
    await toggleMotion(page);
    const held = await wake.evaluate((node: HTMLCanvasElement) => node.toDataURL());
    await page.clock.setFixedTime(contact + 1200);
    await page.waitForTimeout(140);
    expect(await wake.evaluate((node: HTMLCanvasElement) => node.toDataURL())).toBe(held);
    await toggleMotion(page);
    await expect(wake).toBeHidden();
    await expect(wake).toHaveJSProperty("width", 1);
    const swimming = await school.evaluate((node: HTMLCanvasElement) => node.toDataURL());
    await page.clock.setFixedTime(contact + nextSplash + 370);
    await expect
      .poll(() => school.evaluate((node: HTMLCanvasElement) => node.toDataURL()))
      .not.toBe(swimming);
    await expect(wake).toBeHidden();
  });
}

test("a tap during the fish landing takes precedence without clipping the school", async ({
  page,
}) => {
  await page.clock.setFixedTime(12_500);
  await page.goto("/?view=1399,2341,6");
  const school = page.locator(".fish-shoal:visible");
  const splash = page.locator(".lake-ripple");
  await expect(school).toBeInViewport();
  const calm = await paintedSize(school);
  await page.clock.setFixedTime(13_170);
  await expect
    .poll(async () => (await paintedSize(school)).width)
    .toBeGreaterThan(calm.width + 1.5);
  const fan = await paintedSize(school);
  await expect(splash).toHaveCount(0);

  // Repeat the same close pass with a tap timed to peak at the same moment.
  await page.clock.setFixedTime(36_670);
  await school.click({ force: true });
  await expect(splash).toBeVisible();
  await page.clock.setFixedTime(37_170);
  await expect.poll(async () => (await paintedSize(school)).width).toBeGreaterThan(fan.width + 2.5);
  expect((await paintedSize(school)).margin).toBeGreaterThan(1);

  // One lap later, the original landing response is back on its own.
  await page.clock.setFixedTime(61_170);
  await expect(splash).toBeHidden();
  await expect.poll(async () => (await paintedSize(school)).width).toBeCloseTo(fan.width, 1);
});
