import { expect, test } from "@playwright/test";

const epoch = new Date("2026-01-01T10:00:00Z");

test("the guide flags absent trains before selection and follows the paused map clock", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(+epoch + 188_000);
  await page.goto("/");
  const ice = page.getByRole("button", { name: /^ICE / });
  await expect(ice).toHaveAttribute("aria-pressed", "false");
  await expect(ice).toHaveAccessibleDescription(/außerhalb der Karte/);
  const clock = ice.locator(".lucide-clock-3");
  await expect(clock).toBeVisible();
  await page.clock.setFixedTime(+epoch + 290_000);
  await page.getByRole("button", { name: "Optionen" }).click();
  await expect(clock).toBeVisible();
  await page.getByRole("switch", { name: "Leben auf der Karte" }).click();
  await expect(clock).toBeHidden();
  await expect(ice).not.toHaveAccessibleDescription(/außerhalb der Karte/);
  await page.clock.setFixedTime(+epoch + 548_000);
  await expect(clock).toBeVisible();
  await page.clock.setFixedTime(+epoch + 719_990);
  await expect(clock).toBeHidden();
  await page.clock.setFixedTime(+epoch + 720_010);
  await expect(clock).toBeHidden();
});

test("the guide finds each moving train after time away and preserves a paused journey", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date(+epoch + 10_000));
  await page.goto("/");
  const motion = page.getByRole("switch", { name: "Leben auf der Karte" });

  async function visit(id: string, title: string) {
    const row = page
      .getByRole("list", { name: "Szenen" })
      .getByRole("button", { name: new RegExp(`^${title} `) });
    await row.click();
    await expect(row).toHaveAttribute("aria-current", "location");
    await expect(page).toHaveURL(new RegExp(`#${id}$`));
    const coaches = page.locator(
      `.train-car[data-route="${id}"]:visible, .rural-coach[data-route="${id}"]:visible`,
    );
    await expect(coaches.first()).toBeInViewport();
    await expect
      .poll(() =>
        coaches.evaluateAll((nodes) => {
          const map = document.querySelector(".map-canvas")?.getBoundingClientRect();
          if (!map) throw new Error("Missing map canvas");
          let x = 0,
            y = 0;
          for (const n of nodes) {
            const rect = n.getBoundingClientRect();
            x += (rect.x + rect.width / 2) / nodes.length;
            y += (rect.y + rect.height / 2) / nodes.length;
          }
          return Math.hypot(x - map.x - map.width / 2, y - map.y - map.height / 2);
        }),
      )
      .toBeLessThan(12);
    return coaches.first().evaluate((n) => new DOMMatrix(getComputedStyle(n).transform).e);
  }

  const start = await visit("ice", "ICE");
  await page.getByRole("button", { name: "Optionen" }).click();
  await motion.click();
  await page.getByRole("button", { name: "Kißlegg – zur Kartenübersicht" }).click();
  await expect(page.locator(".train-car").first()).toBeHidden();
  await page.clock.setFixedTime(new Date(+epoch + 75_000));
  await page.getByRole("button", { name: "Optionen" }).click();
  await motion.click();
  await visit("arverio", "Arverio");
  await visit("bodo", "bodo-Regionalzug");
  const away = await visit("ice", "ICE");
  expect(away - start).toBeGreaterThan(400);
  await page.getByRole("button", { name: "Kißlegg – zur Kartenübersicht" }).click();
  await page.clock.setFixedTime(new Date(+epoch + 135_000));
  await visit("arverio", "Arverio");
  await visit("bodo", "bodo-Regionalzug");
  expect(await visit("ice", "ICE")).toBe(away);
});

for (const [id, title, timeAtTurnback, timeUnderCloud, cars] of [
  ["ice", "ICE", 188, 216, 4],
  ["arverio", "Arverio", 188, 213.625, 4],
  ["bodo", "bodo-Regionalzug", 203, 230.375, 2],
] as const) {
  test(`following ${title} waits for the same formation to return from its turnback`, async ({
    page,
  }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.clock.setFixedTime(new Date(+epoch + timeAtTurnback * 1000));
    await page.goto(`/#${id}`);
    const row = page.getByRole("button", { name: new RegExp(`^${title} `) });
    await expect(row).toHaveAttribute("aria-pressed", "true");
    await expect(row).toContainText("Wartet");
    await expect(row.locator(".lucide-clock-3")).toBeVisible();
    const formation = page.locator(`.rural-coach[data-route="${id}"]:visible`);
    await expect(formation).toHaveCount(0);
    await page.getByRole("button", { name: "Optionen" }).click();
    const motion = page.getByRole("switch", { name: "Leben auf der Karte" });
    await expect(motion).not.toBeChecked();
    await page.clock.setFixedTime(new Date(+epoch + timeUnderCloud * 1000));
    await expect(row).toContainText("Wartet");
    await motion.click();
    await expect(motion).toBeChecked();
    // The train's centre is already inside the map while a cab is under clouds.
    await expect(row).toContainText("Wartet");
    await page.clock.setFixedTime(new Date(+epoch + 290_000));
    await expect(row).toContainText("Stopp");
    await expect(row.locator(".lucide-clock-3")).toBeHidden();
    await expect(formation).toHaveCount(cars);
    for (let i = 0; i < cars; i++) await expect(formation.nth(i)).toBeInViewport();
    await expect(page).toHaveURL(new RegExp(`#${id}$`));
  });
}

test("following the ICE keeps the countryside consist in view and releases the camera on a drag", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  const started = new Date("2026-01-01T10:00:00Z");
  await page.clock.install({ time: started });
  await page.goto("/#bahnhof");
  await expect(page.locator("canvas.train-car").first()).toBeVisible();
  const follow = page.getByRole("button", { name: /^ICE / });
  await expect(follow).toHaveAttribute("aria-pressed", "true");
  await page.getByRole("button", { name: "Optionen" }).click();
  await page.getByRole("switch", { name: "Leben auf der Karte" }).click();
  await page.clock.fastForward(108000);
  const remote = page.locator('.rural-coach[data-route="ice"]');
  await expect(remote.first()).toBeInViewport();
  await expect(remote.last()).toBeInViewport();
  await expect
    .poll(() =>
      remote.evaluateAll((nodes) =>
        nodes.some((node) => {
          const canvas = node as HTMLCanvasElement;
          const pixels = canvas
            .getContext("2d")
            ?.getImageData(0, 0, canvas.width, canvas.height).data;
          if (!pixels) return false;
          let redStripe = false;
          let lightBody = false;
          for (let i = 0; i < pixels.length; i += 4) {
            if (pixels[i + 3] < 180) continue;
            const [r, g, b] = [pixels[i], pixels[i + 1], pixels[i + 2]];
            redStripe ||= r > g + 45 && r > b + 40;
            lightBody ||= Math.min(r, g, b) > 160 && Math.abs(r - b) < 40;
            if (redStripe && lightBody) return true;
          }
          return false;
        }),
      ),
    )
    .toBe(true);
  await expect(page).toHaveURL(/#ice$/);
  await page.mouse.move(220, 380);
  await page.mouse.down();
  await page.mouse.move(360, 410, { steps: 10 });
  await page.mouse.up();
  await expect(follow).toHaveAttribute("aria-pressed", "false");
});

test("the intermediate station view draws the ICE once with the platform cutouts", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(epoch);
  await page.goto("/?view=1034,-80,1");
  await expect(page.locator('.train-car[data-route="ice"]:visible')).toHaveCount(4);
  await expect(page.locator('.rural-coach[data-route="ice"]:visible')).toHaveCount(0);
});
