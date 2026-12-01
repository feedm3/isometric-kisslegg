import { expect, test } from "vitest";
import atlas from "../src/data/atlas.json";
import { Traffic } from "../src/lib/traffic";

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
