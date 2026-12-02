import { expect, test } from "@playwright/test";

test("the guide finds each moving train after time away and preserves a paused journey", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  const epoch = new Date("2026-01-01T10:00:00Z");
  await page.clock.install({ time: epoch });
  await page.clock.pauseAt(new Date(epoch.getTime() + 1000));
  await page.goto("/");
  await page.getByRole("button", { name: "Szenen", exact: true }).click();
  const row = page.getByRole("button", { name: /Züge am Bahnsteig/ });
  const motion = page.getByRole("switch", { name: "Leben auf der Karte" });
  const overview = page.getByRole("button", { name: "Ganze Region zeigen" });

  async function visit(id: string, title: string) {
    await row.click();
    await page.clock.runFor(32); // Apply the queued camera frame.
    await expect(row).toContainText(title);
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
    return coaches.first().evaluate((n) => new DOMMatrix((n as HTMLElement).style.transform).e);
  }

  const start = await visit("ice", "ICE");
  await motion.click();
  await overview.click();
  await page.clock.runFor(32);
  await expect(page.locator(".train-car").first()).toBeHidden();
  await page.clock.fastForward(43000);
  await motion.click();
  await visit("arverio", "Arverio");
  await visit("bodo", "bodo-Regionalzug");
  const away = await visit("ice", "ICE");
  // After its dwell and acceleration, the ICE covers over 290 metres.
  expect(away - start).toBeGreaterThan(900);
  await overview.click();
  await page.clock.runFor(32);
  await page.clock.fastForward(60000);
  await visit("arverio", "Arverio");
  await visit("bodo", "bodo-Regionalzug");
  expect(await visit("ice", "ICE")).toBe(away);
});

test("following the ICE keeps the countryside consist in view and releases the camera on a drag", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  const started = new Date("2026-01-01T10:00:00Z");
  await page.clock.install({ time: started });
  await page.clock.pauseAt(new Date(+started + 1000));
  await page.goto("/#bahnhof");
  await expect(page.locator("canvas.train-car").first()).toBeVisible();
  const follow = page.getByRole("button", { name: "ICE folgen" });
  await follow.click();
  await expect(follow).toHaveAttribute("aria-pressed", "true");
  await page.getByRole("switch", { name: "Leben auf der Karte" }).click();
  await page.clock.fastForward(108000);
  await page.clock.runFor(450);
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
  await expect(page).toHaveURL(/#bahnhof$/);
  await page.mouse.move(220, 380);
  await page.mouse.down();
  await page.mouse.move(360, 410, { steps: 10 });
  await page.mouse.up();
  await expect(follow).toHaveAttribute("aria-pressed", "false");
});
