import { readFileSync } from "node:fs";
import { gunzipSync } from "node:zlib";
import { expect, test } from "vitest";
import index from "../public/map/road-life/index.json";
import { WORLD_LOOP_SECONDS } from "../src/lib/map-clock";
import { decodeRoadSchedules } from "../src/lib/road-schedules";
import { roadCamera, roadPatchPosition, roadPosition } from "../src/lib/traffic";
import { readRoadAssets } from "./road-assets";

test("the shared road timetable preserves the exact time after a home stop", () => {
  const pack = readFileSync(`public/map/road-life/${index.schedule}`);
  // The old JSON pack was 231,732 bytes. One of its departure samples
  // needs more than ten decimal places after adding the parking interval.
  expect(pack.byteLength).toBeLessThan(170_000);
  const rows = gunzipSync(pack);
  const schedules = decodeRoadSchedules(rows);
  expect(schedules["25102cf80eh"].pace[597]).toEqual([515.4198643586001, 3937, 10.4179640273]);
  expect(() => decodeRoadSchedules(rows.subarray(0, -1))).toThrow(/pace length/);
});

test("a parked car at a patch boundary survives clock jumps and a second lap", () => {
  const position = roadPatchPosition(
    {
      purpose: "home",
      laps: 2,
      wideView: true,
      step: 1,
      phases: [[0, 25]],
      pace: [
        [0, 0, 1],
        [10, 10, 1],
        [20, 20, 0],
        [90, 20, 0],
        [100, 30, 1],
        [120, 50, 0],
        [360, 50, 0],
      ],
    },
    20,
    29,
  );
  expect(position(719.99, 25)).toBe(20);
  expect(position(0.01, 25)).toBe(20);
  expect(position(180, 25)).toBeUndefined();
  expect(position(70 + 360, 25)).toBe(23.75);
  expect(position(70 - 3600, 25)).toBe(23.75);
  expect(position(0, 0)).toBeUndefined();
  // The preceding knot is at 10 s. A car offset by 9.125 s can arrive late
  // in the first second, including on the second lap.
  expect(position.visits(0, 9.125)).toBe(true);
  expect(position.visits(360, 9.125)).toBe(true);
  expect(position.visits(180, 25)).toBe(false);
  expect(position.visits(719, 25)).toBe(true);
  expect(position.visits(0, 25)).toBe(true);
});

test("a car can enter a patch just after its own lap wraps within a world second", () => {
  const position = roadPatchPosition(
    {
      purpose: "through",
      laps: 2,
      wideView: false,
      step: 1,
      phases: [[1, 0.75]],
      pace: [
        [0, 0, 4],
        [0.25, 1, 4],
        [0.5, 2, 4],
        [1.5, 6, 4],
        [360, 1440, 4],
      ],
    },
    2,
    5,
  );
  expect(position(359, 0.75)).toBeUndefined();
  expect(position.visits(359, 0.75)).toBe(true);
  expect(position(359.875, 0.75)).toBe(2.5);
  expect(position.visits(358, 0.75)).toBe(false);
  expect(position.visits(719, 0.75)).toBe(true);
});

test("patch windows skip distant cars and retain every passing and occluded pose", () => {
  const { schedules, sections } = readRoadAssets();
  const groups = new Map<string, typeof sections>();
  for (const lane of sections) {
    const key = `${lane.course}/${lane.patch}`;
    const group = groups.get(key);
    if (group) group.push(lane);
    else groups.set(key, [lane]);
  }
  let candidates = 0;
  let dispatched = 0;
  let total = 0;
  let occluded = 0;
  for (const [key, lanes] of groups) {
    const schedule = schedules[lanes[0].course];
    const first = Math.min(...lanes.map((lane) => lane.first));
    const last = Math.max(...lanes.map((lane) => lane.first + lane.length - 1));
    const position = roadPatchPosition(schedule, first, last);
    const [, phase] = schedule.phases[0];
    for (let t = 0; t < WORLD_LOOP_SECONDS; t += 0.25) {
      const pose = roadPosition(schedule, t, phase);
      const candidate = position(t, phase);
      if (position.visits(Math.floor(t), phase)) dispatched++;
      else if (candidate !== undefined) throw Error(`Skipped ${key} at ${t}s (pose ${pose})`);
      total++;
      if (candidate !== undefined) candidates++;
      if (pose < first || pose >= last) continue;
      if (candidate !== pose) throw Error(`Lost ${key} at ${t}s (pose ${pose})`);
      const lane = lanes.find((l) => l.first <= pose && pose < l.first + l.length - 1);
      if (lane && !lane.sample(pose).frame) occluded++;
    }
  }
  expect(occluded).toBeGreaterThan(0);
  expect(candidates).toBeLessThan(total / 4);
  expect(dispatched).toBeLessThan(total / 4);
});

test("the road camera waits through a home stop and tracks departure on that car's clock", () => {
  const { schedules, sections } = readRoadAssets();
  const home = sections.find(
    (lane) => lane.name === "Gartenstraße" && schedules[lane.course].purpose === "home",
  );
  if (!home) throw new Error("Missing Gartenstraße home route");
  const schedule = schedules[home.course];
  const stop = schedule.pace.find(
    ([_, pose], i) =>
      pose === schedule.pace[i - 1]?.[1] &&
      pose >= home.first &&
      pose < home.first + home.length - 1,
  );
  if (!stop) throw new Error("Missing Gartenstraße stop");
  const [leaving, parked] = stop;
  const [, phase] = schedule.phases[0];
  let ready = false;
  const camera = roadCamera(
    (course, pose) => {
      if (!ready) return;
      if (course !== home.course || pose < home.first || pose >= home.first + home.length - 1)
        return null;
      const { x, y } = home.sample(pose);
      return [x, y];
    },
    home.course,
    schedule,
    phase,
  );
  const departure = (leaving - phase + WORLD_LOOP_SECONDS) % WORLD_LOOP_SECONDS;
  expect(camera(departure - 10)).toBeUndefined();
  ready = true;
  const { x, y } = home.sample(parked);
  expect(camera(departure - 5)).toEqual([x, y]);
  expect(camera(departure - 1)).toEqual([x, y]);
  const moved = camera(departure + 2);
  if (!moved) throw new Error("Lost the departing car");
  expect(Math.hypot(moved[0] - x, moved[1] - y)).toBeGreaterThan(1);
});

test("a road follow ends at the painted boundary or a skipped trip reset", () => {
  const { schedules } = readRoadAssets();
  const [course, schedule] =
    Object.entries(schedules).find(([, s]) => s.purpose === "through") ?? [];
  if (!course || !schedule) throw new Error("Missing through route");
  let point = [2000, 1300];
  const follow = roadCamera(() => point, course, schedule, 100);
  expect(follow(710)).toEqual(point);
  expect(follow(10)).toEqual(point);
  point = [-50_000, 1300];
  expect(follow(15)).toBeNull();
  point = [2000, 1300];
  const resumed = roadCamera(() => point, course, schedule, 100);
  expect(resumed(500)).toEqual(point);
  expect(resumed(650)).toBeNull();
});

test("the exported fleet uses distinct persistent IDs and keeps moving through the world seam", () => {
  const { schedules, sections } = readRoadAssets();
  const ids = new Set<string>();
  const byCourse = new Map<string, typeof sections>();
  for (const lane of sections) {
    const same = byCourse.get(lane.course);
    if (same) same.push(lane);
    else byCourse.set(lane.course, [lane]);
  }
  let movingAtSeam = 0;

  for (const [id, schedule] of Object.entries(schedules)) {
    const lanes = byCourse.get(id) ?? [];
    const final = schedule.pace.at(-1);
    if (!final) throw new Error(`Missing end of course ${id}`);
    const [period, end] = final;
    expect(period * schedule.laps).toBeCloseTo(WORLD_LOOP_SECONDS, 4);
    const first = lanes.find((lane) => lane.first === 0);
    const last = lanes.find((lane) => lane.first + lane.length - 1 === end);
    // A repeating boundary-to-boundary trip restarts beyond the cloud mask.
    expect(first, id).toBeUndefined();
    expect(last, id).toBeUndefined();

    for (const [ordinal, phase] of schedule.phases) {
      const actorId = `${id}-${ordinal}`;
      expect(ids.has(actorId)).toBe(false);
      ids.add(actorId);
      const before = roadPosition(schedule, WORLD_LOOP_SECONDS - 0.02, phase);
      const after = roadPosition(schedule, 0.02, phase);
      const a = lanes.find((lane) => lane.first <= before && before < lane.first + lane.length - 1);
      const b = lanes.find((lane) => lane.first <= after && after < lane.first + lane.length - 1);
      if (a && b) {
        const old = a.sample(before);
        const next = b.sample(after);
        expect(Math.hypot(old.x - next.x, old.y - next.y)).toBeLessThan(3);
        movingAtSeam++;
      }
    }
  }
  expect(ids.size).toBeGreaterThanOrEqual(180);
  expect(movingAtSeam).toBeGreaterThan(100);
});

test("every published road drive obeys the 8 Hz motion limits, including after the loop seam", () => {
  const { schedules } = readRoadAssets();
  const ticks = WORLD_LOOP_SECONDS * 8;
  for (const [id, schedule] of Object.entries(schedules)) {
    const final = schedule.pace.at(-1);
    if (!final) throw new Error(`Missing end of course ${id}`);
    const [, length] = final;
    let current = roadPosition(schedule, 0, 0);
    const increments = Array.from({ length: ticks }, (_, i) => {
      const next = roadPosition(schedule, (i + 1) / 8, 0);
      const distance = ((next - current + length) % length) * schedule.step;
      current = next;
      return distance;
    });
    let fastest = 0;
    let hardest = 0;
    for (let i = 0; i < ticks; i++) {
      fastest = Math.max(fastest, increments[i]);
      hardest = Math.max(hardest, Math.abs(increments[i] - increments[(i + 1) % ticks]) * 64);
    }
    expect(fastest, `${id} remains within the swept padding`).toBeLessThan(1.701);
    expect(hardest, `${id} longitudinal acceleration`).toBeLessThan(1.703);
  }
}, 15_000);
