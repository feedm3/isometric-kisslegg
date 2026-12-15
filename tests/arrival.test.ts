import { expect, test } from "vitest";
import { arrival, arrivalLabel } from "../src/lib/arrival";
import { WORLD_LOOP_SECONDS } from "../src/lib/map-clock";
import { trains } from "../src/lib/train-routes";

test("every train link counts down to the moment the camera can follow", () => {
  for (const train of trains) {
    const wait = arrival(train.followPoint);
    let longest = 0;
    let waits = 0;
    for (let seconds = 0; seconds < WORLD_LOOP_SECONDS; seconds += 0.25) {
      const left = wait(seconds);
      const label = `${train.id} at ${seconds} s`;
      if (train.followPoint(seconds)) {
        expect(left, label).toBe(0);
        continue;
      }
      waits++;
      longest = Math.max(longest, left);
      expect(left, label).toBeGreaterThan(0);
      // The countdown ends when the whole train is clear of the mist, not before.
      expect(train.followPoint(seconds + left - 0.05), label).toBeUndefined();
      expect(train.followPoint(seconds + left + 0.05), label).toBeDefined();
      // It runs at one second per second.
      if (left > 1) expect(wait(seconds + 1), label).toBeCloseTo(left - 1, 6);
    }
    // Each formation leaves the map twice per loop and is back within 2:30.
    expect(waits).toBeGreaterThan(0);
    expect(longest).toBeLessThan(150);
  }
});

test("a wait across the twelve-minute seam keeps counting", () => {
  // Away from second 700 to second 30 of the next loop.
  const wait = arrival((elapsed) => {
    const seconds = ((elapsed % WORLD_LOOP_SECONDS) + WORLD_LOOP_SECONDS) % WORLD_LOOP_SECONDS;
    return seconds >= 700 || seconds < 30 ? undefined : [0, 0];
  });
  expect(wait(699)).toBe(0);
  expect(wait(710)).toBeCloseTo(40, 1);
  expect(wait(719.99)).toBeCloseTo(30.01, 1);
  expect(wait(0.01)).toBeCloseTo(29.99, 1);
  expect(wait(720 + 12)).toBeCloseTo(18, 1);
  expect(wait(30)).toBe(0);
});

test("the countdown reads like a station display", () => {
  expect(arrivalLabel(80)).toBe("Kommt in 1:20");
  expect(arrivalLabel(79.2)).toBe("Kommt in 1:20");
  expect(arrivalLabel(59.01)).toBe("Kommt in 1:00");
  expect(arrivalLabel(9)).toBe("Kommt in 0:09");
  expect(arrivalLabel(0.02)).toBe("Kommt in 0:01");
});
