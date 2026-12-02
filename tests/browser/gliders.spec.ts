import { expect, test } from "@playwright/test";

test("the next club glider reaches the launch while Wallmusried is offscreen", async ({ page }) => {
  const requests: string[] = [];
  page.on("request", (r) => {
    if (r.url().includes("/map/gliders/")) requests.push(r.url());
  });
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.install();
  await page.goto("/");
  await page.getByRole("button", { name: "Orte", exact: true }).click();
  const scene = page.getByRole("button", { name: /Segelflug am Windenstart/ });
  await expect(scene).toBeVisible();
  expect(requests).toEqual([]);
  await scene.click();
  const ask = page.locator('.sailplane[data-model="ASK 13"]');
  const dg = page.locator('.sailplane[data-model="DG 300"]');
  await expect(ask).toBeInViewport();
  const atStart = await ask.evaluate((n: HTMLElement) => n.style.transform);
  await page.getByRole("button", { name: "Szenen", exact: true }).click();
  await page.getByRole("button", { name: /Enten auf dem Teich/ }).click();
  await expect(ask).toBeHidden();
  expect(await ask.evaluate((c: HTMLCanvasElement) => c.width)).toBe(1);
  await page.getByRole("button", { name: "Ebenen" }).click();
  const motion = page.getByRole("switch", { name: "Leben auf der Karte" });
  await motion.click();
  await page.clock.fastForward(68_000);
  await motion.click();
  await page.getByRole("button", { name: "Orte", exact: true }).click();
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
  await page.clock.fastForward(90_000);
  expect(await dg.evaluate((n: HTMLElement) => n.style.transform)).toBe(next);
  expect(requests.filter((path) => path.endsWith("flight.bin"))).toHaveLength(1);
  await page.reload();
  await expect(page.getByRole("button", { name: "Orte", exact: true })).toHaveAttribute(
    "aria-pressed",
    "true",
  );
});
