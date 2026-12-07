import { expect, test } from "vitest";
import { WORLD_LOOP_SECONDS } from "../src/lib/map-clock";
import { roadPosition } from "../src/lib/traffic";
import { readRoadAssets } from "./road-assets";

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
  let closedInView = 0;
  for (const [id, schedule] of Object.entries(schedules)) {
    const lanes = byCourse.get(id) ?? [];
    const final = schedule.pace.at(-1);
    if (!final) throw new Error(`Missing end of course ${id}`);
    const [period, end] = final;
    expect(period * schedule.laps).toBeCloseTo(WORLD_LOOP_SECONDS, 4);
    const first = lanes.find((lane) => lane.first === 0);
    const last = lanes.find((lane) => lane.first + lane.length - 1 === end);
    if (first && last) {
      const start = first.sample(0);
      const finish = last.sample(end);
      expect(Math.hypot(start.x - finish.x, start.y - finish.y)).toBeLessThan(0.13);
      closedInView++;
    }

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
  expect(ids.size).toBeGreaterThan(45);
  expect(closedInView).toBeGreaterThan(10);
  expect(movingAtSeam).toBeGreaterThan(100);
});

test("every published road drive obeys the 8 Hz motion limits, including after the loop seam", () => {
  const { schedules } = readRoadAssets();
  let checked = 0;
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
    expect(fastest, `${id} remains within the swept padding`).toBeLessThan(1.326);
    expect(hardest, `${id} longitudinal acceleration`).toBeLessThan(1.703);
    checked++;
  }
  expect(checked).toBeGreaterThan(50);
}, 15_000);
