import { expect, test } from "vitest";
import pasture from "../src/data/rail-pasture.json";
import dressing from "../src/data/scene-dressing.json";
import { WORLD_LOOP_SECONDS } from "../src/lib/map-clock";
import { pastureFrame } from "../src/lib/rail-pasture";
import { trains } from "../src/lib/train-routes";

const shuttle = trains.find((train) => train.id === "bodo");
if (!shuttle) throw Error("Missing shuttle");

test("the pasture references the original cattle sheet offsets and crops at every tier", () => {
  const source = dressing.hatschi;
  expect(pasture).toEqual({
    "kuh-schreck": source["kuh-schreck"],
    kalb: source.kalb,
    "kuh-liegt": source["kuh-liegt"],
  });
});

test("the calf jumps once per real passage, landing before the second coach", () => {
  let takeoff: number | undefined;
  const passes: number[] = [];
  for (let tick = 0; tick < WORLD_LOOP_SECONDS * 24; tick++) {
    const time = tick / 24;
    // On the pasture sheet all four hooves clear the grass in poses 29–32.
    const pose = Math.round(pastureFrame(time, 0.32, shuttle));
    if (pose >= 29 && pose <= 32) {
      takeoff ??= time;
    } else if (takeoff !== undefined) {
      const direction = Math.sign(shuttle.position(time) - shuttle.position(takeoff));
      const nose = shuttle.railPose(shuttle.position(takeoff) + direction * shuttle.halfLength);
      // The leading cab is beside the trees above the herd, in either direction.
      expect(Math.hypot(nose.x + 2032, nose.y - 650)).toBeLessThan(30);
      expect(direction * (shuttle.position(time) - 1720)).toBeLessThan(0);
      expect(time - takeoff).toBeGreaterThan(0.35);
      expect(time - takeoff).toBeLessThan(0.6);
      passes.push(direction);
      takeoff = undefined;
    }
  }
  expect(passes).toEqual([1, -1, 1, -1, 1, -1, 1, -1]);
});

test("grazing continues through the loop seam and the shuttle's turnarounds", () => {
  for (const delay of [0, 0.32, 0.58]) {
    const before = pastureFrame(WORLD_LOOP_SECONDS - 0.01, delay, shuttle);
    const after = pastureFrame(0.01, delay, shuttle);
    expect(Math.abs(after - before)).toBeLessThan(0.25);
    // While the driver changes cabs, the animals remain in their calm poses.
    for (const time of [5, 103, 185, 283, 365, 463, 545, 643]) {
      expect(pastureFrame(time, delay, shuttle)).toBeLessThan(27);
    }
  }
});
