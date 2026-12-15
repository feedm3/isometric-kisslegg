import { expect, test } from "@playwright/test";
import { WORLD_LOOP_SECONDS } from "../../src/lib/map-clock";
import { roadPosition } from "../../src/lib/traffic";
import { readRoadAssets, witness } from "../road-assets";

const roads = readRoadAssets();

// The selected phase witnesses a clear straight in a known close-up view.
for (const [street, x, y, select] of [
  ["town L 265", 3292, 1104, "L 265"],
  ["Wangener Straße", 8228, 5323, "Wangener Straße"],
] as const) {
  test(`a car moves smoothly along its lane at zoom 6 on ${street}`, async ({ page }) => {
    const actor = witness(
      roads,
      (section) => section.ref === select || section.name === select,
      x,
      y,
    );
    // The step limits below hold at the display rate. A small memory class would
    // start the tab at 30 Hz and double every step.
    await page.addInitScript(() => {
      Object.defineProperty(Navigator.prototype, "deviceMemory", { get: () => 8 });
    });
    await page.emulateMedia({ reducedMotion: "no-preference" });
    const cycle = Date.UTC(2026, 0, 1);
    const instant = cycle + actor.phase * 1000;
    await page.clock.install({ time: new Date(instant - 1000) });
    await page.clock.pauseAt(new Date(instant));
    await page.goto(`/?view=${actor.x},${actor.y},6`);
    const car = page.locator(`[data-vehicle="${actor.id}"]:visible`);
    await expect(car).toBeInViewport();
    await expect(car).toHaveCount(1);
    await expect(page.locator(".leaflet-traffic-pane")).toHaveAttribute("data-pace", "display");
    const centre = () =>
      car.evaluate((node) => {
        const rect = node.getBoundingClientRect();
        return { x: rect.x + rect.width / 2, y: rect.y + rect.height / 2 };
      });
    const points = [await centre()];
    for (let frame = 0; frame < 24; frame++) {
      await page.clock.runFor(16);
      points.push(await centre());
    }
    const first = points[0];
    const last = points[points.length - 1];
    const dx = last.x - first.x;
    const dy = last.y - first.y;
    const path = Math.hypot(dx, dy);
    expect(path).toBeGreaterThan(30);
    const progress = (point: (typeof points)[number]) =>
      ((point.x - first.x) * dx + (point.y - first.y) * dy) / path;
    for (let i = 1; i < points.length; i++) {
      const { x, y } = points[i];
      const advance = progress(points[i]) - progress(points[i - 1]);
      expect(advance, `no backward jump at frame ${i}`).toBeGreaterThanOrEqual(-0.5);
      expect(advance, `no forward jump at frame ${i}`).toBeLessThan(9);
      // Subpixel steps are valid. A sustained stall is not.
      if (i >= 3)
        expect(
          progress(points[i]) - progress(points[i - 3]),
          `travel ending at frame ${i}`,
        ).toBeGreaterThan(1);
      expect(Math.abs((x - first.x) * dy - (y - first.y) * dx) / path).toBeLessThan(2);
    }
  });
}

function townRoadBoundary() {
  const { schedules, sections } = roads;
  const found = sections.flatMap((outbound) => {
    const course = schedules[outbound.course];
    if (!course.wideView || !outbound.town) return [];
    const boundary = outbound.first + outbound.length - 1;
    const inbound = sections.find(
      (part) =>
        part.course === outbound.course &&
        part.first === boundary &&
        !part.town &&
        part.patch !== outbound.patch,
    );
    if (!inbound || !outbound.sample(boundary - 1).frame || !inbound.sample(boundary + 1).frame)
      return [];
    const point = inbound.sample(boundary);
    if (point.x <= 0 || point.x >= 4096 || point.y <= 0 || point.y >= 3072) return [];
    const lap = WORLD_LOOP_SECONDS / course.laps;
    let left = 0;
    let right = lap;
    for (let i = 0; i < 32; i++) {
      const middle = (left + right) / 2;
      if (roadPosition(course, middle, 0) >= boundary) right = middle;
      else left = middle;
    }
    if (right < 0.3 || right > lap - 0.3) return [];
    const before = roadPosition(course, right - 0.2, 0);
    const after = roadPosition(course, right + 0.25, 0);
    if (
      before < outbound.first ||
      !outbound.sample(before).frame ||
      after >= inbound.first + inbound.length - 1 ||
      !inbound.sample(after).frame
    )
      return [];
    const [vehicle, offset] = course.phases[0];
    const start = (right - offset - 0.2 + lap * 2) % lap;
    return [{ point, start, id: `road-${outbound.course}-${vehicle}` }];
  })[0];
  if (!found) throw new Error("Missing unobstructed town-to-region pack witness");
  return found;
}

test("a wide-view car remains visible across the boundary between two road packs", async ({
  page,
}) => {
  const found = townRoadBoundary();
  await page.emulateMedia({ reducedMotion: "no-preference" });
  const start = Date.UTC(2026, 0, 1) + Math.round(found.start * 1000);
  await page.clock.install({ time: new Date(start - 1000) });
  await page.clock.pauseAt(new Date(start));
  await page.goto(`/?view=${found.point.x},${found.point.y},1.25`);
  const car = page.locator(`[data-vehicle="${found.id}"]:visible`);
  await expect(car).toBeInViewport();
  await expect(car).toHaveClass(/(^|\s)vehicle(\s|$)/);
  await page.clock.runFor(450);
  await expect(car).toBeInViewport();
  await expect(car).toHaveCount(1);
  await expect(car).not.toHaveClass(/(^|\s)vehicle(\s|$)/);
});

test("following a car keeps it centred when a new road pack replaces its canvas", async ({
  page,
}) => {
  const { point, start, id } = townRoadBoundary();
  await page.emulateMedia({ reducedMotion: "no-preference" });
  const instant = Date.UTC(2026, 0, 1) + Math.round(start * 1000);
  await page.clock.install({ time: new Date(instant - 1000) });
  await page.clock.pauseAt(new Date(instant));
  await page.goto(`/?view=${point.x},${point.y},5`);
  const car = page.locator(`[data-vehicle="${id}"]:visible`);
  await expect(car).toBeInViewport();
  await expect(car).toHaveClass(/(^|\s)vehicle(\s|$)/);
  await car.focus();
  await expect(car).toBeFocused();
  await page.keyboard.press("Enter");
  await page.clock.runFor(64);
  const caption = page.locator(".drive-follow strong");
  await expect(caption).toHaveText(/^(Kleinwagen|Kombi|Betonmischer)$/);
  const title = (await caption.textContent()) ?? "";
  const before = await car.evaluate((node) => (node as HTMLElement).style.transform);
  await page.clock.runFor(384);
  await expect(car).toHaveClass("road-vehicle");
  await expect(car).toBeInViewport();
  expect(await car.evaluate((node) => (node as HTMLElement).style.transform)).not.toBe(before);
  const error = await car.evaluate((node) => {
    const box = node.getBoundingClientRect();
    const map = node.closest(".map-canvas")?.getBoundingClientRect();
    if (!map) throw new Error("Missing map canvas");
    return Math.hypot(
      box.x + box.width / 2 - map.x - map.width / 2,
      box.y + box.height / 2 - map.y - map.height / 2,
    );
  });
  expect(error).toBeLessThan(3);
  await expect(caption).toHaveText(title);
});

test("a parked car in Gartenstraße pulls away from its home", async ({ page }) => {
  const street = "Gartenstraße";
  const home = roads.sections.flatMap((lane) => {
    const schedule = roads.schedules[lane.course];
    if (schedule.purpose !== "home" || lane.name !== street) return [];
    const stop = schedule.pace.find(
      ([, pose], i) =>
        schedule.pace[i - 1]?.[1] === pose &&
        pose >= lane.first &&
        pose < lane.first + lane.length - 1,
    );
    if (!stop) return [];
    const [vehicle, offset] = schedule.phases[0];
    const elapsed = (stop[0] - offset - 2 + WORLD_LOOP_SECONDS) % WORLD_LOOP_SECONDS;
    return [{ ...lane.sample(stop[1]), elapsed, vehicle: `road-${lane.course}-${vehicle}` }];
  })[0];
  if (!home) throw new Error("Missing parked vehicle in Gartenstraße");
  await page.emulateMedia({ reducedMotion: "no-preference" });
  const start = Date.UTC(2026, 0, 1) + Math.round(home.elapsed * 1000);
  await page.clock.install({ time: new Date(start - 1000) });
  await page.clock.pauseAt(new Date(start));
  await page.goto(`/?view=${home.x},${home.y},5`);
  const car = page.locator(`[data-vehicle="${home.vehicle}"]:visible`);
  await expect(car).toBeInViewport();
  const position = () => car.evaluate((node) => (node as HTMLElement).style.transform);
  const parked = await position();
  await page.clock.runFor(1500);
  expect(await position()).toBe(parked);
  await page.clock.runFor(2500);
  await expect(car).toBeInViewport();
  expect(await position()).not.toBe(parked);
});
