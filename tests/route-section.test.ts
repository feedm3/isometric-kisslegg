import { expect, test } from "vitest";
import { traceRoute } from "../src/lib/route-section";

test("traces both sides of a long absence and does not connect a jump or the loop seam", () => {
  const { paths, intervals } = traceRoute((t) => {
    if (t < 10) return [2400 + t, 1182];
    if (t < 650) return;
    return [t < 700 ? 2500 + t - 650 : 3100 + t - 700, 1182];
  });
  expect(paths.map((p) => [p[0].point, p.at(-1)?.point])).toEqual([
    [
      [2400, 1182],
      [2409.75, 1182],
    ],
    [
      [2500, 1182],
      [2549.75, 1182],
    ],
    [
      [3100, 1182],
      [3119.75, 1182],
    ],
    [
      [2400, 1182],
      [2400, 1182],
    ],
  ]);
  expect(intervals).toEqual([{ start: 10, end: 650, kind: "away" }]);
});

test("distinguishes a parked car from an off-map wait and retains repeat visits", () => {
  const { stops, intervals } = traceRoute((t) => {
    if (t < 30 || t >= 700) return [2400, 1182];
    if (t < 60) return [2400 + t - 30, 1182];
    return [-5000, -5000];
  });
  expect(stops.map(({ start, end }) => [start, end])).toEqual([
    [0, 30],
    [700, 720],
  ]);
  expect(intervals[1]).toEqual({ kind: "away", start: 60, end: 700 });
});
