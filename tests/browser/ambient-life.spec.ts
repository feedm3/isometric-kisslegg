import { expect, type Page, test } from "@playwright/test";
import {
  flightHeading,
  flightPoint,
  flights,
  flightTime,
  skeinFrame,
} from "../../src/lib/bird-flight";

const epoch = Date.parse("2026-01-01T10:00:00Z");
// Schloßstraße crosses both station approaches here.
const crossing = "/?view=183,113,5";

function gates(page: Page) {
  return page.locator('canvas.level-crossing[data-road="Schloßstraße · L 265"]');
}

// Whether a coach is on the road between the two barriers.
function trainBetweenGates(page: Page) {
  return page.evaluate(() => {
    const [first, second] = [
      ...document.querySelectorAll('canvas.level-crossing[data-road^="Schloß"]'),
    ].map((gate) => gate.getBoundingClientRect());
    const x = (first.x + first.width / 2 + second.x + second.width / 2) / 2;
    const y = (first.y + first.height / 2 + second.y + second.height / 2) / 2;
    return [...document.querySelectorAll("canvas.rural-coach")].some((coach) => {
      const box = coach.getBoundingClientRect();
      return box.left < x && box.right > x && box.top < y && box.bottom > y;
    });
  });
}

test("the Schloßstraße barriers warn, close for the bodo train and reopen", async ({ page }) => {
  // The road is free and both booms stand upright.
  await page.clock.setFixedTime(epoch + 300_250);
  await page.goto(crossing);
  await expect(gates(page)).toHaveCount(2);
  for (const gate of await gates(page).all()) {
    await expect(gate).toHaveAttribute("data-lowered", "0.00");
    await expect(gate).toHaveAttribute("data-lit", "false");
  }
  expect(await trainBetweenGates(page)).toBe(false);

  // Two seconds before the closure the lamp blinks while the boom is still up.
  await page.clock.setFixedTime(epoch + 336_750);
  await expect(gates(page).first()).toHaveAttribute("data-lit", "false");
  await page.clock.setFixedTime(epoch + 337_250);
  await expect(gates(page).first()).toHaveAttribute("data-lit", "true");
  await expect(gates(page).first()).toHaveAttribute("data-lowered", "0.00");

  // Halfway down.
  await page.clock.setFixedTime(epoch + 340_000);
  await expect
    .poll(async () => Number(await gates(page).first().getAttribute("data-lowered")))
    .toBeGreaterThan(0.2);
  expect(Number(await gates(page).first().getAttribute("data-lowered"))).toBeLessThan(0.8);

  // The train passes between two lowered booms.
  await page.clock.setFixedTime(epoch + 353_250);
  for (const gate of await gates(page).all()) {
    await expect(gate).toHaveAttribute("data-lowered", "1.00");
    await expect(gate).toHaveAttribute("data-lit", "true");
  }
  await expect.poll(() => trainBetweenGates(page)).toBe(true);
  await page.clock.setFixedTime(epoch + 353_750);
  await expect(gates(page).first()).toHaveAttribute("data-lit", "false");

  await page.clock.setFixedTime(epoch + 362_250);
  await expect(gates(page).first()).toHaveAttribute("data-lowered", "0.00");
  await expect(gates(page).first()).toHaveAttribute("data-lit", "false");
  expect(await trainBetweenGates(page)).toBe(false);
});

// Where the compositor currently shows a skein and what it is doing, with the
// page time of the same instant.
function skein(page: Page) {
  return page.locator(".bird-flock").evaluate((box) => {
    const at = new DOMMatrix(getComputedStyle(box).transform);
    return {
      x: at.e,
      y: at.f,
      now: Date.now(),
      states: box
        .getAnimations({ subtree: true })
        .map((animation) => animation.playState)
        .sort(),
    };
  });
}

function expected(flight: (typeof flights)[number], time: number) {
  const point = flightPoint(flight, (time - epoch) / 1000);
  if (!point) throw Error("The skein is not in the air");
  const frame = skeinFrame(flightHeading(flight));
  return [point[0] - frame.left, point[1] - frame.top];
}

// A skein that is on the world clock. The scene leaves up to 40 ms of drift
// alone, and the compositor advances the flight once per presented frame. A
// single sample taken late in a long frame on a busy runner therefore reads
// further behind. A flight that left the clock never returns within the limit.
async function onClock(page: Page, flight: (typeof flights)[number]) {
  let sample = await skein(page);
  await expect
    .poll(async () => {
      sample = await skein(page);
      const [x, y] = expected(flight, sample.now);
      // 15 m/s is 44 native pixels a second: two pixels are 45 ms of flight.
      return Math.hypot(sample.x - x, sample.y - y);
    })
    .toBeLessThan(2);
  return sample;
}

test("geese fly on the world clock, stop with the map and cross the seam", async ({ page }) => {
  // The first skein passes the Neues Schloss.
  const [palace, , overSeam] = flights;
  await page.clock.install({ time: epoch + 305_000 });
  await page.goto("/?view=1941,1051,4");
  await expect(page.locator(".bird-flock")).toHaveCount(1);
  await expect.poll(async () => (await skein(page)).states).toEqual(["running", "running"]);
  const first = await onClock(page, palace);
  await page.waitForTimeout(1200);
  const second = await onClock(page, palace);
  expect(second.x - first.x).toBeGreaterThan(30);

  // A paused map freezes the flight and the wing beat on the same world second.
  await page.getByRole("button", { name: "Ebenen", exact: true }).click();
  const motion = page.getByRole("switch", { name: "Leben auf der Karte" });
  await motion.click();
  await expect.poll(async () => (await skein(page)).states).toEqual(["paused", "paused"]);
  const held = await skein(page);
  await page.waitForTimeout(600);
  const still = await skein(page);
  expect([still.x, still.y]).toEqual([held.x, held.y]);
  // Resuming catches up with the clock instead of continuing from the pause.
  await motion.click();
  await expect.poll(async () => (await skein(page)).states).toEqual(["running", "running"]);
  await onClock(page, palace);

  // The third skein is over the map when the twelve minutes restart.
  const at = flightPoint(overSeam, 0);
  if (!at) throw Error("No skein spans the seam");
  expect(flightTime(overSeam, 0)).toBeGreaterThan(100);
  await page.clock.setFixedTime(epoch + 719_950);
  await page.goto(`/?view=${Math.round(at[0])},${Math.round(at[1] - 50)},4`);
  await expect(page.locator(".bird-flock")).toHaveCount(1);
  const before = await skein(page);
  expect(
    Math.hypot(...expected(overSeam, epoch + 719_950).map((v, i) => v - [before.x, before.y][i])),
  ).toBeLessThan(1);
  await page.clock.setFixedTime(epoch + 720_050);
  await expect
    .poll(async () => {
      const after = await skein(page);
      const [x, y] = expected(overSeam, epoch + 720_050);
      return Math.hypot(after.x - x, after.y - y);
    })
    .toBeLessThan(1);
  const after = await skein(page);
  const moved = Math.hypot(after.x - before.x, after.y - before.y);
  expect(moved).toBeGreaterThan(3);
  expect(moved).toBeLessThan(6);
});
