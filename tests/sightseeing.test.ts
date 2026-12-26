import { expect, test } from "vitest";
import encounters from "../src/data/encounter-loops.json";
import schoolyard from "../src/data/schoolyard.json";
import { groundMetres } from "../src/lib/cast-shadow";
import { WORLD_LOOP_SECONDS } from "../src/lib/map-clock";
import { containsPoint, limitToLand } from "../src/lib/map-footprint";
import {
  flightShadow,
  planeApproaching,
  sightseeingAttitude,
  sightseeingBounds,
  sightseeingLandmark,
  sightseeingPoint,
} from "../src/lib/sightseeing";
import { loopRoute } from "./loop-poses";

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

test("the moving shadow crosses the three waving children in order, then the pilot levels out", () => {
  const children = schoolyard.routes.filter((r) => r.flyby && !r.id.startsWith("teacher"));
  const passes = children.map((child) => {
    const { x, y } = loopRoute(schoolyard, "schoolyard", child.id).pose(0);
    let closest = Infinity;
    let time = 0;
    for (let tick = 0; tick < WORLD_LOOP_SECONDS * 60; tick++) {
      const [u, v] = sightseeingPoint(tick / 60);
      const metres = Math.hypot(...groundMetres(u + flightShadow.x - x, v + flightShadow.y - y));
      if (metres < closest) {
        closest = metres;
        time = tick / 60;
      }
    }
    expect(closest, child.id).toBeLessThan(3);
    const cue = child.flyby;
    if (!cue) throw Error("Missing school gesture");
    expect(time - cue.start).toBeGreaterThan(1);
    expect(time - cue.start).toBeLessThan(cue.duration);
    return { time, id: child.id };
  });
  passes.sort((a, b) => a.time - b.time);
  expect(passes.map(({ id }) => id)).toEqual(["hop-6", "play-8", "hop-5"]);
  const teacher = schoolyard.routes.find((r) => r.id.startsWith("teacher") && r.flyby);
  if (!teacher?.flyby) throw Error("Nobody points to the aircraft");
  expect(teacher.flyby.start).toBeLessThan(Math.min(...children.map((c) => c.flyby?.start ?? 0)));
  const { time } = passes[0];
  expect(sightseeingLandmark(time)).toContain("Pausenhof");
  for (const lap of [-WORLD_LOOP_SECONDS, WORLD_LOOP_SECONDS]) {
    expect(sightseeingLandmark(time + lap)).toBe(sightseeingLandmark(time));
    expect(sightseeingAttitude(time + lap).bank).toBeCloseTo(sightseeingAttitude(time).bank, 8);
  }
  // Two opposing banks are perceptible from the follow camera, without
  // snapping into or out of the salute or rerouting the plane.
  const roll = Array.from(
    { length: 420 },
    (_, tick) => (sightseeingAttitude(time - 2 + tick / 60).bank * 180) / Math.PI,
  );
  expect(Math.max(...roll)).toBeGreaterThan(13);
  expect(Math.min(...roll)).toBeLessThan(-7);
  expect(roll.at(-1)).toBeCloseTo(roll[0], 0);
  expect(Math.max(...roll.slice(1).map((deg, i) => Math.abs(deg - roll[i]) * 60))).toBeLessThan(21);
});

test("the pilot passes in front of the castle nest while the adult is watching", () => {
  const [{ point, flyby }] = encounters.schlossstoerche.routes;
  const closest = Math.min(
    ...flyby.poses.map((_, i) => {
      const time = flyby.start + (flyby.duration * i) / (flyby.poses.length - 1);
      const [x, y] = sightseeingPoint(time);
      return Math.hypot(x - point[0], y - point[1]);
    }),
  );
  expect(closest).toBeLessThan(1.5);
  expect(sightseeingLandmark(flyby.start + flyby.duration / 2)).toContain("Storchennest");
});
