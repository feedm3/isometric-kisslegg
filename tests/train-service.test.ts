import { expect, test } from "vitest";
import station from "../src/data/station.json";
import { containsPoint } from "../src/lib/map-footprint";
import { trains } from "../src/lib/train-routes";
import { servicePeriod } from "../src/lib/train-service";

test("each through service calls at its platform, clears both edges and re-enters on its own track", () => {
  for (const train of trains) {
    const { stop } = station.services[train.routeIndex];
    expect(train.position(10)).toBeCloseTo(stop);
    expect(train.position(10.5)).toEqual(train.position(10));
    let inside = false,
      entries = 0,
      exits = 0,
      resets = 0;
    let previous = -Infinity;
    for (let t = -245; t <= servicePeriod - 245; t += 0.25) {
      const center = train.position(t);
      const visible = [-1, 0, 1].some((sign) => {
        const { x, y } = train.railPose(center + (sign * train.cars * train.pitch) / 2);
        return containsPoint(x, y);
      });
      if (visible && !inside) entries++;
      if (!visible && inside) exits++;
      if (center < previous) {
        resets++;
        expect(inside || visible).toBe(false);
      }
      inside = visible;
      previous = center;
    }
    expect([entries, exits, resets]).toEqual([1, 1, 1]);
  }
});

test("coach bodies keep clearance on the shared single-track approaches", () => {
  type Point = { x: number; y: number };
  function distanceToSegment(p: Point, a: Point, b: Point) {
    const dx = b.x - a.x,
      dy = b.y - a.y;
    const length = dx * dx + dy * dy;
    const t = length ? Math.min(1, Math.max(0, ((p.x - a.x) * dx + (p.y - a.y) * dy) / length)) : 0;
    return Math.hypot(p.x - a.x - t * dx, p.y - a.y - t * dy);
  }
  let clearance = Infinity;
  for (let t = -245; t < servicePeriod - 245; t += 0.25) {
    const coaches = trains.map((train) =>
      Array.from({ length: train.cars }, (_, i) => {
        const center = train.position(t) + (i - (train.cars - 1) / 2) * train.pitch;
        return [
          train.railPose(center - train.pitch * 0.49),
          train.railPose(center + train.pitch * 0.49),
        ];
      }).filter(([a, b]) => containsPoint(a.x, a.y) || containsPoint(b.x, b.y)),
    );
    for (let a = 0; a < coaches.length; a++)
      for (let b = a + 1; b < coaches.length; b++) {
        for (const [front, rear] of coaches[a])
          for (const [p, q] of coaches[b]) {
            clearance = Math.min(
              clearance,
              distanceToSegment(front, p, q),
              distanceToSegment(rear, p, q),
              distanceToSegment(p, front, rear),
              distanceToSegment(q, front, rear),
            );
          }
      }
  }
  // An overlap on the same rail makes this zero even when the centres are far apart.
  expect(clearance).toBeGreaterThan(3);
});
