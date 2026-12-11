import { expect, test } from "vitest";
import { routeSection } from "../src/lib/route-section";

test("the preview covers 30 seconds in each direction across midnight on the map clock", () => {
  const moving = (t: number) => [2400 + (t > 360 ? t - 720 : t), 1182];
  expect(routeSection(moving, 0, -1).at(-1)).toEqual([2370, 1182]);
  expect(routeSection(moving, 719.75, 1).at(-1)).toEqual([2429.75, 1182]);
});
test("the preview stops at missing geometry and never joins two distant trips", () => {
  const gap = (t: number) => (t === 8 ? undefined : [2400 + t, 1182]);
  expect(routeSection(gap, 7, 1).at(-1)).toEqual([2407.75, 1182]);
  const jump = (t: number) => [t < 8 ? 2700 : 2400 + t, 1182];
  expect(routeSection(jump, 9, -1).at(-1)).toEqual([2408, 1182]);
});
