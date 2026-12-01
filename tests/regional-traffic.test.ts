import { expect, test } from "vitest";
import { laneFlow } from "../src/lib/regional-traffic";

test("a vehicle moves between local sections at full opacity and constant speed", () => {
  const lane = { total: 1301, phase: 0, ref: "L 265", kind: "car" };
  const step = 0.8;
  const left = laneFlow({ ...lane, first: 0, length: 451 }, step);
  const right = laneFlow({ ...lane, first: 450, length: 451 }, step);
  function visible(flow: typeof left, time: number) {
    return Array.from({ length: flow.slots }, (_, slot) => flow.position(time, slot)).filter(
      (pose) => pose < 450,
    );
  }
  const time = (450 * step) / 8.3;
  const approaching = Math.max(...visible(left, time - 0.02));
  const arriving = Math.min(...visible(right, time + 0.02));
  expect(approaching).toBeGreaterThan(449);
  expect(arriving).toBeLessThan(1);
  expect((450 + arriving - approaching) * step).toBeCloseTo(8.3 * 0.04);
  expect(left.opacity(approaching)).toBe(1);
  expect(right.opacity(arriving)).toBe(1);
  expect(left.opacity(0)).toBe(0);
});
