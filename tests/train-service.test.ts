import { expect, test } from "vitest";
import station from "../src/data/station.json";
import { containsPoint } from "../src/lib/map-footprint";
import { trains } from "../src/lib/train-routes";
import { servicePeriod } from "../src/lib/train-service";

type Train = (typeof trains)[number];

function ends(train: Train, center: number) {
  const half = (train.cars * train.pitch) / 2;
  return [train.railPose(center - half), train.railPose(center + half)];
}

test("the through trains each dwell at their own platform and wrap only after the tail clears the map", () => {
  for (const train of trains.filter(({ id }) => id !== "bodo")) {
    const { stop } = station.services[train.routeIndex];
    let dwell = 0;
    let resets = 0;
    for (let t = 0; t < servicePeriod; t += 0.25) {
      const center = train.position(t);
      const next = train.position(t + 0.25);
      if (center === next) {
        expect(center).toBe(stop);
        dwell += 0.25;
      } else if (next < center) {
        resets++;
        expect(center).toBeGreaterThan(train.length);
        expect(next).toBeLessThan(0);
        for (const { x, y } of [...ends(train, center), ...ends(train, next)])
          expect(containsPoint(x, y)).toBe(false);
      }
    }
    expect(dwell).toBeGreaterThan(8);
    expect(resets).toBe(1);
  }
});

test("the bodo keeps both coaches on the Reute side, stops in Kißlegg and retraces its inbound path", () => {
  const train = trains.find(({ id }) => id === "bodo");
  if (!train) throw new Error("Missing bodo service");
  const { stop } = station.services[train.routeIndex];
  const arrivals = [];
  const departures = [];
  for (let t = 0; t < servicePeriod; t += 0.25) {
    const center = train.position(t);
    const next = train.position(t + 0.25);
    expect(center).toBeGreaterThanOrEqual(stop);
    // Neither cab may jump across the platform (or any other part of the track).
    expect(Math.abs(next - center)).toBeLessThan(5);
    if (center > stop && next === stop) arrivals.push(t + 0.25);
    if (center === stop && next > stop) departures.push(t);
  }
  expect(arrivals).toHaveLength(1);
  expect(departures).toHaveLength(1);
  expect(departures[0] - arrivals[0]).toBeGreaterThan(8);
  expect(train.position(departures[0] + 60)).toBeCloseTo(train.position(arrivals[0] - 60));
  const farEnd = Math.max(...Array.from({ length: servicePeriod }, (_, t) => train.position(t)));
  for (const { x, y } of ends(train, farEnd)) expect(containsPoint(x, y)).toBe(false);
});

test("throughout a complete timetable a moving formation is fully inside the illustrated map", () => {
  for (let t = 0; t < servicePeriod; t += 0.25) {
    const visible = trains.some((train) => {
      const center = train.position(t);
      return (
        center !== train.position(t + 0.25) &&
        ends(train, center).every(({ x, y }) => containsPoint(x, y))
      );
    });
    expect(visible, `empty railway at ${t}s`).toBe(true);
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
  for (let t = 0; t < servicePeriod; t += 0.25) {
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
  expect(clearance).toBeGreaterThan(8);
});
