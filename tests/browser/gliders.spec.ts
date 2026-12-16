import { expect, test } from "@playwright/test";

test("the next club glider reaches the launch while Wallmusried is offscreen", async ({ page }) => {
  const requests: string[] = [];
  page.on("request", (r) => {
    if (r.url().includes("/map/gliders/")) requests.push(r.url());
  });
  await page.emulateMedia({ reducedMotion: "reduce" });
  const epoch = new Date("2026-01-01T10:00:00Z");
  await page.clock.setFixedTime(epoch);
  await page.goto("/");
  const scene = page.getByRole("button", { name: /Segelflug am Windenstart/ });
  await expect(scene).toBeVisible();
  expect(requests).toEqual([]);
  await scene.click();
  const ask = page.locator('.sailplane[data-model="ASK 13"]');
  const dg = page.locator('.sailplane[data-model="DG 300"]');
  await expect(ask).toBeInViewport();
  const atStart = await ask.evaluate((n: HTMLElement) => n.style.transform);
  await page.getByRole("button", { name: /Parkfest mit Livemusik/ }).click();
  await expect(ask).toBeHidden();
  expect(await ask.evaluate((c: HTMLCanvasElement) => c.width)).toBe(1);
  await page.getByRole("button", { name: "Optionen" }).click();
  const motion = page.getByRole("switch", { name: "Leben auf der Karte" });
  await motion.click();
  await page.clock.setFixedTime(new Date(+epoch + 80_000));
  await motion.click();
  await scene.click();
  await expect(page).toHaveURL(/#segelflug$/);
  await expect(dg).toBeInViewport();
  await expect(ask).toBeHidden();
  const next = await dg.evaluate((n: HTMLElement) => n.style.transform);
  expect(
    await page.evaluate(
      ([a, b]) => {
        const p = new DOMMatrix(a),
          q = new DOMMatrix(b);
        return Math.hypot(q.e - p.e, q.f - p.f);
      },
      [atStart, next],
    ),
  ).toBeLessThan(12);
  await page.clock.setFixedTime(new Date(+epoch + 170_000));
  expect(await dg.evaluate((n: HTMLElement) => n.style.transform)).toBe(next);
  expect(requests.filter((path) => path.endsWith("flight.bin"))).toHaveLength(1);
  await page.reload();
  await expect(scene).toHaveAttribute("aria-current", "location");
});
