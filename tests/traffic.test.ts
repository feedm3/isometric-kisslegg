import { readFileSync } from "node:fs";
import { expect, test } from "vitest";
import atlas from "../src/data/atlas.json";
import { spritePoses } from "../src/lib/sprite-poses";
import { Traffic, vehicleOpacity } from "../src/lib/traffic";

test("moving town cars advance on every lane sample without pixel-sized steering jolts", async () => {
  const { routes } = atlas.traffic;
  const scale = atlas.traffic.positionScale;
  const file = readFileSync(new URL("../public/map/traffic.bin", import.meta.url));
  const poses = new DataView(await spritePoses(new Response(new Uint8Array(file))));
  for (const { offset, length } of routes) {
    let shortestStep = Infinity;
    let largestChange = 0;
    let lastDx = 0;
    let lastDy = 0;
    for (let i = 1; i < length; i++) {
      const at = (offset + i) * 6;
      const dx = (poses.getInt16(at, true) - poses.getInt16(at - 6, true)) / scale;
      const dy = (poses.getInt16(at + 2, true) - poses.getInt16(at - 4, true)) / scale;
      shortestStep = Math.min(shortestStep, Math.hypot(dx, dy));
      if (i > 1) largestChange = Math.max(largestChange, Math.hypot(dx - lastDx, dy - lastDy));
      lastDx = dx;
      lastDy = dy;
    }
    expect(shortestStep).toBeGreaterThan(0);
    expect(largestChange).toBeLessThan(0.65);
  }
});

test("the county road fades while the complete car still clears both L 265 lanes", async () => {
  const { routes, step } = atlas.traffic;
  const file = readFileSync(new URL("../public/map/traffic.bin", import.meta.url));
  const binary = Buffer.from(await spritePoses(new Response(new Uint8Array(file))));
  function centre(lane: number, pose: number) {
    const offset = (routes[lane].offset + pose) * 6;
    return {
      x: binary.readInt16LE(offset) / atlas.traffic.positionScale,
      y: binary.readInt16LE(offset + 2) / atlas.traffic.positionScale,
    };
  }
  const throughCars = [0, 1].flatMap((lane) =>
    Array.from({ length: routes[lane].length }, (_, pose) => centre(lane, pose)),
  );
  // All opaque pixel corners in cars.webp fit within 10 native pixels of the pose.
  // Include two extra pixels per car to allow for image resampling.
  const clearanceSquared = 24 ** 2;
  for (const lane of [3, 4]) {
    const length = routes[lane].length;
    let closestSquared = Infinity;
    let clearFade = false;
    // Sample every pose within 50 metres of the junction, including the full fade.
    for (let distance = 0; distance * step <= 50; distance++) {
      const pose = lane === 3 ? length - 1 - distance : distance;
      const opacity = vehicleOpacity(lane, pose, length, step);
      if (opacity <= 0) continue;
      if (opacity < 1) clearFade = true;
      const { x, y } = centre(lane, pose);
      for (const through of throughCars) {
        closestSquared = Math.min(closestSquared, (x - through.x) ** 2 + (y - through.y) ** 2);
      }
    }
    expect(clearFade).toBe(true);
    expect(closestSquared).toBeGreaterThan(clearanceSquared);
  }
});

test("three simultaneous approaches clear the junction, including across route wraps", () => {
  const { routes, step } = atlas.traffic;
  const traffic = new Traffic(routes, step);
  // Start one car from each lane at its stop line on the same tick.
  for (const [id, car] of traffic.cars.entries()) {
    if (routes[car.route].entry >= 0 && (id === 0 || traffic.cars[id - 1].route !== car.route))
      car.pose = routes[car.route].entry;
  }
  let longestWait = 0,
    minimumHeadway = Infinity,
    maximumOccupants = 0;
  const waiting = traffic.cars.map(() => 0);
  for (let tick = 0; tick < 36_000; tick++) {
    const dt = [1 / 30, 1 / 24, 0.08][tick % 3];
    const previous = traffic.cars.map((c) => c.pose);
    traffic.advance(dt);
    let inside = 0;
    for (const [id, car] of traffic.cars.entries()) {
      const route = routes[car.route];
      if (route.entry >= 0 && car.pose > route.entry && car.pose <= route.exit + 2.5 / step)
        inside++;
      waiting[id] =
        car.parked === 0 && Math.abs(car.pose - previous[id]) < 0.001 ? waiting[id] + dt : 0;
      longestWait = Math.max(longestWait, waiting[id]);
      for (const other of traffic.cars) {
        if (car !== other && car.route === other.route) {
          minimumHeadway = Math.min(
            minimumHeadway,
            step * ((other.pose - car.pose + route.length) % route.length),
          );
        }
      }
    }
    maximumOccupants = Math.max(maximumOccupants, inside);
  }
  expect(maximumOccupants).toBe(1);
  expect(minimumHeadway).toBeGreaterThanOrEqual(6.99);
  expect(longestWait).toBeLessThan(12);
  expect(Math.min(...traffic.cars.map((c) => c.laps))).toBeGreaterThan(5);
});
