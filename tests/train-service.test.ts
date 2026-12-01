import { expect, test } from "vitest";
import { trainService } from "../src/lib/train-service";

test("the entire consist brakes to rest, dwells, then accelerates and wraps at zero opacity", () => {
  // At 10 m/s the seven-second ramp covers 35 m. Beginning 100 m
  // before the platform leaves 6.5 seconds of cruising on the approach.
  const at = trainService(25, 125, 225, 10, 12, -13.5);
  expect(at(0)).toEqual({ center: 25, opacity: 0 });
  expect(at(6.5).center).toBeCloseTo(90);
  expect(at(12.5).center).toBeCloseTo(125 - 5 / 7);
  expect(at(13.5).center).toBe(125);
  expect(at(25.5).center).toBe(125);
  expect(at(26.5).center).toBeCloseTo(125 + 5 / 7);
  expect(at(38.99).opacity).toBeLessThan(0.01);
  expect(at(39)).toEqual(at(0));
});
