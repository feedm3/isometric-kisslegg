import { expect, test } from "vitest";
import { partyPose } from "../src/lib/hausparty-art";

test("the toast crosses midnight without a jump and a window guest waves back", () => {
  const before = partyPose(719.99);
  const after = partyPose(0.01);
  expect(before.toast).toBeGreaterThan(0.99);
  expect(after.toast).toBeCloseTo(before.toast);
  expect(Math.abs(after.wave - before.wave)).toBeLessThan(0.01);
  expect(partyPose(3).toast).toBeLessThan(0.01);
  expect(partyPose(3).wave).toBeGreaterThan(0.99);
  expect(partyPose(723)).toEqual(partyPose(3));
});
