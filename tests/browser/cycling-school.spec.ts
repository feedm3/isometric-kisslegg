import { expect, test } from "@playwright/test";

test("the children wait at the red light, then ride on green", async ({ page }, info) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/#fahrradschule");
  const riders = page.locator('.cycling-lesson[data-route^="child-"]');
  const officer = page.locator('.cycling-lesson[data-route="officer"]');
  await expect(riders).toHaveCount(8);
  for (const actor of [...(await riders.all()), officer]) {
    await expect(actor).toBeInViewport();
    expect(
      await actor.evaluate((n: HTMLCanvasElement) =>
        n
          .getContext("2d")
          ?.getImageData(0, 0, n.width, n.height)
          .data.some((v, i) => i % 4 === 3 && v === 255),
      ),
    ).toBe(true);
  }
  await page.waitForLoadState("networkidle");
  const positions = () => riders.evaluateAll((nodes) => nodes.map((n) => n.style.transform));
  const start = await positions();
  const instructor = await officer.evaluate((n) => n.style.transform);
  await page.locator(".map-canvas").screenshot({ path: info.outputPath("fahrradschule.png") });
  expect(await positions()).toEqual(start);

  const motion = page.getByRole("switch", { name: "Leben auf der Karte" });
  const light = (direction: string) =>
    page
      .locator(`.cycling-lesson[data-route="signal-${direction}"]`)
      .evaluate((n: HTMLCanvasElement) => {
        const rgba = n.getContext("2d")?.getImageData(0, 0, n.width, n.height).data;
        if (!rgba) return null;
        for (let i = 0; i < rgba.length; i += 4) {
          if (rgba[i + 3] !== 255) continue;
          if (rgba[i] > 150 && rgba[i] > 3 * rgba[i + 1]) return "red";
          if (rgba[i + 1] > 150 && rgba[i + 1] > 3 * rgba[i]) return "green";
        }
        return null;
      });
  const epoch = new Date();
  await page.clock.install({ time: epoch });
  await page.clock.pauseAt(new Date(epoch.getTime() + 1000));
  for (const direction of ["east", "west", "north", "south"]) {
    expect(await light(direction)).toBe("red");
  }
  await motion.click();
  await page.clock.runFor(2500);
  expect(await light("east")).toBe("red");
  expect((await positions())[0]).toBe(start[0]);
  expect((await positions())[1]).not.toBe(start[1]);
  await page.clock.runFor(1400);
  expect(await light("east")).toBe("green");
  expect(await light("west")).toBe("green");
  expect(await light("north")).toBe("red");
  expect((await positions())[0]).not.toBe(start[0]);
  await page.clock.runFor(6000);
  expect(await light("north")).toBe("green");
  expect(await light("south")).toBe("green");
  expect(await light("east")).toBe("red");
  expect(await officer.evaluate((n) => n.style.transform)).toBe(instructor);
  await motion.click();
  const paused = await positions();
  await page.clock.runFor(300);
  expect(await positions()).toEqual(paused);
  await page.getByRole("button", { name: "Ganze Region zeigen" }).click();
  await page.clock.runFor(1000);
  await expect(officer).toBeHidden();
});
