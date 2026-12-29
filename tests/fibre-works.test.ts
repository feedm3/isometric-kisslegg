import { expect, test } from "vitest";
import { ground } from "../src/lib/fibre-art";
import { trafficPose, worksPose } from "../src/lib/fibre-timeline";

test("the neighbourhood follows the excavator only after the discovery and plan check", () => {
  const before = worksPose(17);
  expect(before.pipe).toBe(0);
  const reading = worksPose(29);
  expect(reading.pipe).toBe(1);
  expect(reading.driver).toBe(1);
  expect(reading.plan).toBe(1);
  expect(worksPose(34).turn - reading.turn).toBeCloseTo(Math.PI);
  const moving = worksPose(42.5);
  expect(moving.driver).toBe(0);
  expect(moving.tracks).toBeGreaterThan(moving.crowd);
  expect(worksPose(53).crowd).toBeGreaterThan(3);
  expect(worksPose(53).crowd).toBe(worksPose(53).tracks);
  // Projected cab and track envelopes must finish before the pile and front board.
  const [machine] = ground(worksPose(53).tracks, 1.35);
  expect(machine + 2.03 * 3).toBeLessThan(ground(5.53, 1.7)[0] - 0.79 * 0.66 * 3);
  expect(machine + 1.16 * 3).toBeLessThan(ground(5.05, 0.1)[0]);
});

test("the parked car stays put at both handovers and clears the lights, trench and reel throughout both turns", () => {
  let clearance = Infinity;
  let last = trafficPose(89.99);
  let speed = 0;
  for (let i = 0; i < 9000; i++) {
    const car = trafficPose(i / 100);
    const { x, y, angle } = car;
    const dx = x - last.x,
      dy = y - last.y;
    speed = Math.max(speed, Math.hypot(dx, dy) * 100);
    const a = Math.cos(angle),
      b = Math.sin(angle);
    // Nearest distance to the oriented 4 x 1.76 m footprint.
    for (const [u, v, r] of [
      [-11.6, 0.53, 0.24],
      [7.62, 0.53, 0.24],
      [6.65, 1.53, 0.81],
      [6.89, 0.12, 0.235],
      [-10.62, 0.04, 0.2],
      [-6.69, 0.04, 0.24],
      [-9.1, 0.12, 0.235],
      [-8.26, 0.12, 0.18],
      [-7.42, 0.12, 0.235],
    ]) {
      const along = Math.abs((u - x) * a + (v - y) * b);
      const across = Math.abs((v - y) * a - (u - x) * b);
      clearance = Math.min(
        clearance,
        Math.hypot(Math.max(0, along - 2), Math.max(0, across - 0.88)) - r,
      );
    }
    if (x >= -5.9 && x <= 5.5)
      clearance = Math.min(clearance, -y - 2 * Math.abs(b) - 0.88 * Math.abs(a));
    if (i === 0 || i === 4500) {
      // Paved drive extents at the parked car, sampled from the town tiles.
      const [west, east] = i === 0 ? [-12.6, -9.95] : [8.4, 10.8];
      expect(x - 0.88).toBeGreaterThan(west);
      expect(x + 0.88).toBeLessThan(east);
      expect(Math.abs(y)).toBeGreaterThan(4.65);
      expect(Math.hypot(dx, dy)).toBeLessThan(0.0001);
    }
    if (i % 4500 === 1200) {
      expect(car.green).toBe(false);
      expect(speed).toBeGreaterThan(0.1);
      expect(Math.hypot(dx, dy)).toBeLessThan(0.0001);
    }
    last = car;
  }
  expect(speed).toBeLessThan(5);
  expect(clearance).toBeGreaterThan(0.05);
});

test("the cut follows the projected Löhleweg survey and the actors stay continuous at the world seam", () => {
  const [x, y] = ground(-15, 0);
  expect(Math.hypot(x - 3465.433, y - 1413.61)).toBeLessThan(0.15);
  const [u, v] = ground(10, 5);
  expect(Math.hypot(u - 3556.975, v - 1431.855)).toBeLessThan(0.5);
  const before = worksPose(719.99),
    after = worksPose(0.01);
  expect(before.tracks).toEqual(after.tracks);
  expect(before.crowd).toEqual(after.crowd);
  expect(before.dig).toBeCloseTo(after.dig, 5);
});
