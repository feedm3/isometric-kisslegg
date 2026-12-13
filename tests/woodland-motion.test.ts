import { readFileSync } from "node:fs";
import { gunzipSync } from "node:zlib";
import { expect, test } from "vitest";
import { WORLD_LOOP_SECONDS } from "../src/lib/map-clock";
import { type Itinerary, woodlandMotion } from "../src/lib/woodland-motion";

type Walk = Itinerary & { id: string; track: number[][]; samplesPerMetre: number };
const { routes }: { routes: Walk[] } = JSON.parse(
  gunzipSync(readFileSync("public/map/encounters/wald-dinos/herd.pack")).toString(),
);

test("each animal walks and rests independently across the full twelve minutes", () => {
  const hz = 24;
  const walking = new Uint8Array(WORLD_LOOP_SECONDS * hz);
  for (const route of routes) {
    const n = route.track.length;
    const at = (seconds: number) => woodlandMotion(route, n, seconds);
    const before = at(WORLD_LOOP_SECONDS - 0.01);
    const after = at(0.01);
    const gap = Math.abs(before.cursor - after.cursor);
    expect(Math.min(gap, n - gap) / route.samplesPerMetre).toBeLessThan(0.12);
    expect(Math.abs(before.pitch - after.pitch)).toBeLessThan(0.02);
    expect(Math.abs(before.yaw - after.yaw)).toBeLessThan(0.02);
    let farthest = 0,
      travelled = 0,
      stationary = 0;
    let previous = at(0);
    for (let frame = 1; frame <= walking.length; frame++) {
      const current = at(frame / hz);
      const delta = current.cursor - previous.cursor;
      const metres = (delta < -n / 2 ? delta + n : delta) / route.samplesPerMetre;
      if (metres < -1e-6) throw Error(`${route.id} reversed`);
      if (metres > 0) walking[frame - 1]++;
      else stationary++;
      travelled += metres;
      farthest = Math.max(farthest, metres);
      previous = current;
    }
    expect(farthest * hz, route.id).toBeLessThan(6);
    expect(stationary / walking.length).toBeGreaterThan(0.3);
    expect(stationary / walking.length).toBeLessThan(0.7);
    expect(travelled).toBeGreaterThan(200);
    expect(previous.cursor).toBeCloseTo(at(0).cursor, 8);
    expect(previous.pitch).toBeCloseTo(at(0).pitch, 8);
    expect(previous.yaw).toBeCloseTo(at(0).yaw, 8);
  }
  expect(Math.min(...walking)).toBeGreaterThan(0);
  expect(Math.max(...walking)).toBeLessThan(routes.length);
});

test("both sauropods plant their feet to browse at several places, then leave", () => {
  for (const route of routes.filter((r) => r.id.startsWith("sauropod"))) {
    const feeding = new Set<number>();
    const at = (seconds: number) =>
      woodlandMotion(
        route,
        route.track.length,
        (seconds + WORLD_LOOP_SECONDS - route.offset) % WORLD_LOOP_SECONDS,
      );
    for (const [arrival, departure] of route.stops) {
      const pose = at(arrival + 2.2);
      if (pose.bite < 0.4) continue;
      feeding.add(pose.cursor);
      expect(at(arrival - 1).cursor).not.toBe(pose.cursor);
      expect(at(arrival + 4).cursor).toBe(pose.cursor);
      expect(at(arrival + 4).pitch).toBeLessThan(pose.pitch);
      expect(at(departure + 1).cursor).not.toBe(pose.cursor);
    }
    expect(feeding.size).toBeGreaterThanOrEqual(2);
  }
});
