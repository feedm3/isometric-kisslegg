import { expect, test } from "vitest";
import { ground } from "../src/lib/fibre-art";
import { worksPose } from "../src/lib/fibre-timeline";

test("the asphalt is intact at the high five and the broom falls after the first cut", () => {
  const proud = worksPose(5);
  expect(proud.clap).toBe(1);
  expect(proud.cut).toBe(0);
  const strike = worksPose(13.3);
  expect(strike.dig).toBe(1);
  expect(strike.cut).toBeGreaterThan(0);
  expect(strike.drop).toBe(0);
  const reaction = worksPose(14.5);
  expect(reaction.drop).toBe(1);
  expect(reaction.cut).toBe(1);
  expect(worksPose(19).roller).toBeGreaterThan(reaction.roller);
  expect(reaction.load).toBeGreaterThan(0);
  expect(worksPose(19).load).toBe(0);
});

test("the roller clears the extended boom and gestures stay smooth between frames", () => {
  const gestures = ["turn", "clap", "wipe", "drop", "bend", "pickup", "dig"] as const;
  let previous = worksPose(719.99);
  let largestStep = 0;
  let gap = Infinity;
  for (let i = 0; i < 2400; i++) {
    const pose = worksPose(i / 100);
    gap = Math.min(gap, pose.excavator - pose.roller);
    for (const key of gestures) {
      largestStep = Math.max(largestStep, Math.abs(pose[key] - previous[key]));
    }
    previous = pose;
  }
  // Sample every 10 ms. Even the fast palm and head turns take several frames.
  expect(largestStep).toBeLessThan(0.05);
  const rollerHalfLength = 1.42,
    boomReach = 3.55;
  expect(gap).toBeGreaterThan(rollerHalfLength + boomReach);
});

test("the patch follows the surveyed side street and all actions wrap together", () => {
  const [u, v] = ground(18, 0),
    [x, y] = ground(32, 0);
  expect(Math.hypot(u - 2354.21, v - 1260.63)).toBeLessThan(0.3);
  expect(Math.hypot(x - 2380.51, y - 1289.75)).toBeLessThan(0.3);
  const before = worksPose(719.99),
    after = worksPose(0.01);
  for (const key of Object.keys(before) as (keyof typeof before)[]) {
    if (key !== "t") expect(before[key]).toBeCloseTo(after[key], 3);
  }
});
