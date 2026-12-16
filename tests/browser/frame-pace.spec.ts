import { expect, type Page, test } from "@playwright/test";
import { readRoadAssets, witness } from "../road-assets";

const roads = readRoadAssets();
const actor = witness(roads, (section) => section.ref === "L 265", 3292, 1104);
const instant = Date.UTC(2026, 0, 1) + actor.phase * 1000;

// The reported memory class decides the starting pace, not the machine that runs the test.
async function open(page: Page, memory: number) {
  await page.addInitScript((value) => {
    Object.defineProperty(Navigator.prototype, "deviceMemory", { get: () => value });
  }, memory);
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await page.goto(`/?view=${actor.x},${actor.y},6`);
  const car = page.locator(`[data-vehicle="${actor.id}"]:visible`);
  await expect(car).toBeInViewport();
  return {
    pane: page.locator(".leaflet-traffic-pane"),
    position: () => car.evaluate((node) => (node as HTMLElement).style.transform),
  };
}

test("a slow drag on a device that keeps up stays at the display rate", async ({ page }) => {
  const clock = page.clock;
  await clock.install({ time: new Date(instant - 1000) });
  await clock.pauseAt(new Date(instant));
  await page.addInitScript(() => {
    Object.defineProperty(Navigator.prototype, "deviceMemory", { get: () => 8 });
  });
  await page.emulateMedia({ reducedMotion: "no-preference" });
  // Only display-rate scenes are in view here, so their own frames cull a drag.
  await page.goto(`/?view=${actor.x},${actor.y},0`);
  const pane = page.locator(".leaflet-traffic-pane");
  await expect(pane.locator("canvas:visible").first()).toBeAttached();
  await expect(pane).toHaveAttribute("data-pace", "display");
  const box = await page.locator(".map-canvas").boundingBox();
  if (!box) throw Error("Missing map");
  const [x, y] = [box.x + box.width / 2, box.y + box.height / 2];
  await page.mouse.move(x, y);
  await page.mouse.down();
  // The pointer reports every third 60 Hz frame for five seconds.
  for (let frame = 0; frame < 312; frame++) {
    if (frame % 3 === 0) await page.mouse.move(x + 10 + (frame % 60), y);
    await clock.runFor(16);
  }
  await expect(pane).toHaveAttribute("data-pace", "display");
  await page.mouse.up();
});

test("a low-memory phone steps road traffic at 30 Hz on the shared clock", async ({
  context,
  page,
}) => {
  // Both tabs share the context clock, so one step advances both by one frame.
  const clock = context.clock;
  await clock.install({ time: new Date(instant - 1000) });
  await clock.pauseAt(new Date(instant));
  const slow = await open(page, 1);
  const referencePage = await context.newPage();
  const reference = await open(referencePage, 8);
  await expect(slow.pane).toHaveAttribute("data-pace", "reduced");
  await expect(reference.pane).toHaveAttribute("data-pace", "display");

  const expected = [await reference.position()];
  const seen = [await slow.position()];
  for (let frame = 0; frame < 24; frame++) {
    await clock.runFor(16);
    expected.push(await reference.position());
    seen.push(await slow.position());
  }
  // Every display frame moves the reference car. The slow phone repaints every second one.
  expect(new Set(expected).size).toBe(expected.length);
  // The first frame after loading can add one repaint from the camera pass.
  const distinct = new Set(seen).size;
  expect(distinct).toBeGreaterThanOrEqual(12);
  expect(distinct).toBeLessThanOrEqual(14);
  // Each repaint shows the pose of the map clock, never a pose of its own.
  for (let frame = 1; frame < seen.length; frame++)
    expect([expected[frame], expected[frame - 1]], `frame ${frame}`).toContain(seen[frame]);

  // Pausing and resuming returns both phones to the same live pose.
  for (const tab of [page, referencePage]) {
    await tab.getByRole("button", { name: "Optionen", exact: true }).click();
    await tab.getByRole("switch", { name: "Leben auf der Karte" }).click();
  }
  const paused = await slow.position();
  await clock.runFor(800);
  expect(await slow.position()).toBe(paused);
  for (const tab of [page, referencePage])
    await tab.getByRole("switch", { name: "Leben auf der Karte" }).click();
  await clock.runFor(32);
  const live = await reference.position();
  expect(live).not.toBe(expected.at(-1));
  await clock.runFor(16);
  expect([live, await reference.position()]).toContain(await slow.position());
});
