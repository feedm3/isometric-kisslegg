import { expect, test } from "vitest";
import { groundMetres } from "../src/lib/cast-shadow";
import { WORLD_LOOP_SECONDS } from "../src/lib/map-clock";
import { containsPoint, limitToLand } from "../src/lib/map-footprint";
import {
  flightShadow,
  planeApproaching,
  sightseeingAttitude,
  sightseeingBounds,
  sightseeingPoint,
} from "../src/lib/sightseeing";

test("the entire flight stays followable and both silhouettes stay in the scheduled area", () => {
  const gaps: number[] = [];
  let slowest = Infinity,
    fastest = 0,
    steepest = 0;
  let previous = sightseeingPoint(-0.1);
  for (let tick = 0; tick < WORLD_LOOP_SECONDS * 10; tick++) {
    const time = tick / 10;
    const [x, y] = sightseeingPoint(time);
    const land = limitToLand(x, y);
    const sx = x + flightShadow.x,
      sy = y + flightShadow.y;
    const covered = sightseeingBounds.some(
      ([l, t, r, b]) => x - 24 >= l && y - 24 >= t && sx + 24 <= r && sy + 24 <= b,
    );
    // A stationary viewer can see each object independently at close zoom.
    const expected = (left: number, top: number) =>
      planeApproaching(time - 3, { left, top, right: left + 10, bottom: top + 10 });
    if (
      !covered ||
      !containsPoint(x, y) ||
      land.x !== x ||
      land.y !== y ||
      !expected(x, y) ||
      !expected(sx, sy)
    )
      gaps.push(time);
    const speed = 10 * Math.hypot(...groundMetres(x - previous[0], y - previous[1]));
    slowest = Math.min(slowest, speed);
    fastest = Math.max(fastest, speed);
    steepest = Math.max(steepest, Math.abs(sightseeingAttitude(time).bank));
    previous = [x, y];
  }
  expect(gaps.slice(0, 5)).toEqual([]);
  expect(slowest).toBeGreaterThan(20);
  expect(fastest).toBeLessThan(23);
  expect(steepest).toBeLessThan((22 * Math.PI) / 180);
});

test("position, direction and roll stay continuous across midnight and the spline join", () => {
  for (const join of [720, 696]) {
    const before = join - 0.01;
    const after = (join + 0.01) % 720;
    const [x, y] = sightseeingPoint(before);
    const [u, v] = sightseeingPoint(after);
    const { heading, bank } = sightseeingAttitude(before);
    const next = sightseeingAttitude(after);
    const [east, north] = groundMetres(u - x, v - y);
    // 20 milliseconds of forward travel at cruising speed.
    expect(east * Math.cos(heading) + north * Math.sin(heading)).toBeCloseTo(0.43, 1);
    expect(Math.abs(next.heading - heading)).toBeLessThan(0.01);
    expect(Math.abs(next.bank - bank)).toBeLessThan(0.01);
  }
});
