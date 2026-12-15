import { expect, test } from "vitest";
import { framePace, lowEndDevice } from "../src/lib/frame-pace";

// Feed animation-frame timestamps and collect the frames that painted.
function run(pace: ReturnType<typeof framePace>, start: number, gap: number, seconds: number) {
  const painted: number[] = [];
  let now = start;
  let frames = 0;
  for (const end = start + seconds * 1000; now < end; now += gap) {
    frames++;
    if (pace.step(now)) painted.push(now);
  }
  return { painted, now, frames };
}

const steps = (painted: number[]) => painted.slice(1).map((time, i) => time - painted[i]);

test("a phone that holds 60 Hz paints every frame and never changes pace", () => {
  const changes: boolean[] = [];
  const pace = framePace(false, (reduced) => changes.push(reduced));
  const { painted, frames } = run(pace, 0, 1000 / 60, 120);
  expect(painted).toHaveLength(frames);
  expect(frames).toBeGreaterThan(7000);
  expect(changes).toEqual([]);
});

test("a single stall, a hidden tab and a 50 Hz display do not count as a slow phone", () => {
  const pace = framePace(false);
  let { now } = run(pace, 0, 1000 / 60, 2);
  // One 180 ms hitch while a scene decodes its artwork.
  now = run(pace, now + 180, 1000 / 60, 2).now;
  // The tab returns after a minute in the background.
  now = run(pace, now + 60_000, 1000 / 60, 2).now;
  run(pace, now, 20, 30);
  expect(pace.reduced()).toBe(false);
});

test("three seconds of missed frames step traffic at 30 Hz from the same timestamps", () => {
  const pace = framePace(false);
  // Every second frame is missed: the display delivers 30 callbacks per second.
  const slow = run(pace, 0, 1000 / 30, 3.5);
  expect(pace.reduced()).toBe(true);
  // At that callback rate nothing is skipped.
  expect(slow.painted).toHaveLength(slow.frames);

  // The lighter load lets callbacks arrive at 60 Hz again. Paint every second one.
  const light = run(pace, slow.now, 1000 / 60, 5);
  expect(pace.reduced()).toBe(true);
  for (const step of steps(light.painted)) expect(step).toBeCloseTo(1000 / 30, 6);
  // 90 Hz and 120 Hz displays land on the same 30 Hz cadence.
  for (const rate of [90, 120]) {
    const other = framePace(true);
    for (const step of steps(run(other, 0, 1000 / rate, 2).painted))
      expect(step).toBeCloseTo(1000 / 30, 6);
  }
});

test("the display rate returns after ten calm seconds and waits longer after a relapse", () => {
  const changes: [number, boolean][] = [];
  let clock = 0;
  const pace = framePace(false, (reduced) => changes.push([clock, reduced]));
  function feed(gap: number, seconds: number) {
    for (const end = clock + seconds * 1000; clock < end; clock += gap) pace.step(clock);
  }
  feed(1000 / 30, 4);
  expect(changes.map(([, reduced]) => reduced)).toEqual([true]);
  feed(1000 / 60, 9);
  expect(pace.reduced()).toBe(true);
  feed(1000 / 60, 2);
  expect(pace.reduced()).toBe(false);
  // The device cannot hold the display rate after all.
  feed(1000 / 30, 4);
  expect(pace.reduced()).toBe(true);
  feed(1000 / 60, 12);
  expect(pace.reduced()).toBe(true);
  feed(1000 / 60, 10);
  expect(pace.reduced()).toBe(false);
  const [firstReduced, firstRecovered, secondReduced, secondRecovered] = changes.map(
    ([time]) => time,
  );
  expect(secondRecovered - secondReduced).toBeGreaterThan(1.8 * (firstRecovered - firstReduced));
});

test("only little memory starts a device at the reduced pace", () => {
  expect(lowEndDevice({ deviceMemory: 8 })).toBe(false);
  expect(lowEndDevice({ deviceMemory: 4 })).toBe(false);
  // Safari and Firefox report no memory class.
  expect(lowEndDevice({})).toBe(false);
  expect(lowEndDevice({ deviceMemory: 2 })).toBe(true);
  // A two-core virtual machine with enough memory has to miss frames first.
  const runner = { deviceMemory: 8, hardwareConcurrency: 2 };
  expect(lowEndDevice(runner)).toBe(false);
  // A hinted device returns to the display rate after a longer proof that it keeps up.
  const pace = framePace(true);
  const { now } = run(pace, 0, 1000 / 60, 30);
  expect(pace.reduced()).toBe(true);
  run(pace, now, 1000 / 60, 31);
  expect(pace.reduced()).toBe(false);
});
