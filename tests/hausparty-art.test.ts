import { expect, test } from "vitest";
import { partyPose } from "../src/lib/hausparty-art";

test("the duck finishes a beat and sways through the UTC seam without a jump", () => {
  const before = partyPose(719.99);
  const after = partyPose(0.01);
  expect(before.lean).toBeLessThan(0);
  expect(after.lean).toBeGreaterThan(0);
  expect(after.lean - before.lean).toBeLessThan(0.13);
  expect(before.bounce).toBeCloseTo(after.bounce);
  expect(Math.abs(after.wave - before.wave)).toBeLessThan(0.07);
  expect(partyPose(720.25)).toEqual(partyPose(0.25));
  expect(partyPose(0.25).bounce).toBeGreaterThan(0.95);
});
