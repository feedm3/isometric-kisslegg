import { expect, test } from "@playwright/test";

test("the guide finds each moving train after time away and preserves a paused journey", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  const epoch = new Date("2026-01-01T10:00:00Z");
  await page.clock.install({ time: epoch });
  await page.goto("/");
  await page.getByRole("button", { name: "Szenen", exact: true }).click();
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
  await page.getByRole("button", { name: "Ebenen" }).click();
  await motion.click();
  await page.getByRole("button", { name: "Kißlegg – zur Kartenübersicht" }).click();
  await expect(page.locator(".train-car").first()).toBeHidden();
  await page.clock.fastForward(43000);
  await page.getByRole("button", { name: "Ebenen" }).click();
  await motion.click();
  await visit("arverio", "Arverio");
  await visit("bodo", "bodo-Regionalzug");
  const away = await visit("ice", "ICE");
  expect(away - start).toBeGreaterThan(400);
  await page.getByRole("button", { name: "Kißlegg – zur Kartenübersicht" }).click();
  await page.clock.fastForward(60000);
  await visit("arverio", "Arverio");
  await visit("bodo", "bodo-Regionalzug");
  expect(await visit("ice", "ICE")).toBe(away);
});

for (const [id, title, timeAtCloud, cars] of [
  // ICE is still leaving towards Leutkirch, shortly before its wrap at 147.6 s.
  ["ice", "ICE", 145, 4],
  ["arverio", "Arverio", 389, 3],
  ["bodo", "bodo-Regionalzug", 265, 2],
] as const) {
  test(`selecting the paused ${title} under the edge clouds reveals the whole formation`, async ({
    page,
  }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.clock.install();
    await page.goto("/");
    const motion = page.getByRole("switch", { name: "Leben auf der Karte" });
    await page.getByRole("button", { name: "Ebenen" }).click();
    await motion.click();
    await page.clock.fastForward(timeAtCloud * 1000);
    await motion.click();
    await page.getByRole("button", { name: "Szenen", exact: true }).click();
    await page
      .getByRole("list", { name: "Szenen" })
      .getByRole("button", { name: new RegExp(`^${title} `) })
      .click();
    const formation = page.locator(`.rural-coach[data-route="${id}"]:visible`);
    await expect(formation).toHaveCount(cars);
    for (let i = 0; i < cars; i++) await expect(formation.nth(i)).toBeInViewport();
    const entry = await formation.first().evaluate((node) => {
      const matrix = new DOMMatrix(getComputedStyle(node).transform);
      return { x: matrix.e, y: matrix.f };
    });
    if (id === "bodo")
      expect(entry.x).toBeLessThan(-4000); // Reute branch
    else expect(entry.y).toBeGreaterThan(5000); // Wallmusried branch
    await page.getByRole("button", { name: "Ebenen" }).click();
    await expect(motion).not.toBeChecked();
    const cloudAlpha = await formation.evaluateAll(async (nodes) => {
      const clouds = document.querySelector<HTMLImageElement>(".leaflet-clouds-pane img");
      if (!clouds) return 0;
      await clouds.decode();
      const bounds = clouds.getBoundingClientRect();
      const canvas = document.createElement("canvas");
      canvas.width = canvas.height = 1;
      const ctx = canvas.getContext("2d");
      if (!ctx) throw new Error("Missing pixel sampling context");
      return Math.max(
        ...nodes.map((node) => {
          const coach = node.getBoundingClientRect();
          const x = ((coach.x + coach.width / 2 - bounds.x) / bounds.width) * clouds.naturalWidth;
          const y =
            ((coach.y + coach.height / 2 - bounds.y) / bounds.height) * clouds.naturalHeight;
          ctx.clearRect(0, 0, 1, 1);
          ctx.drawImage(clouds, x, y, 1, 1, 0, 0, 1, 1);
          return ctx.getImageData(0, 0, 1, 1).data[3];
        }),
      );
    });
    expect(cloudAlpha).toBeLessThan(32);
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
  await page.getByRole("button", { name: "Ebenen" }).click();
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
  await page.goto("/?view=1034,-80,1");
  await expect(page.locator('.train-car[data-route="ice"]:visible')).toHaveCount(4);
  await expect(page.locator('.rural-coach[data-route="ice"]:visible')).toHaveCount(0);
});
