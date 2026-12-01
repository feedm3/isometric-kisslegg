import { expect, test } from "vitest";
import { trainService } from "../src/lib/train-service";

test("the train brakes and dwells at each end and calls at the platform in both directions", () => {
  // A 100 m leg at 10 m/s has two 7 s ramps and 3 s of cruising.
  const at = trainService(25, 125, 225, 10, 12, -17);
  expect(at(0)).toBe(25);
  expect(at(7)).toBeCloseTo(60);
  expect(at(16)).toBeCloseTo(125 - 5 / 7);
  expect(at(17)).toBe(125);
  expect(at(29)).toBe(125);
  expect(at(30)).toBeCloseTo(125 + 5 / 7);
  expect(at(46)).toBe(225);
  expect(at(54)).toBe(225);
  expect(at(55)).toBeCloseTo(225 - 5 / 7);
  expect(at(71)).toBe(125);
  expect(at(83)).toBe(125);
  expect(at(100)).toBe(25);
  expect(at(108)).toBe(25);
  expect(at(108 * 10000 + 7)).toBeCloseTo(at(7));
});
