import { expect, test } from "vitest";
import surveyed from "../src/data/level-crossings.json";
import { groundMetres } from "../src/lib/cast-shadow";
import {
  barrierSpans,
  boomSeconds,
  closures,
  crossingMoments,
  flashSeconds,
  gateState,
  holdSeconds,
  levelCrossings,
  warningSeconds,
} from "../src/lib/level-crossing-state";
import { WORLD_LOOP_SECONDS } from "../src/lib/map-clock";
import { readRoadAssets } from "../src/lib/road-assets";
import { roadPosition } from "../src/lib/traffic";
import witness from "./fixtures/rail-crossing-windows.json";

const { fps } = witness;
const reserved = new Map(witness.windows.map(({ osm, closedTicks }) => [osm, closedTicks]));

test("barriers follow the closure windows reserved in the road bake", () => {
  // K 8008 south of Wallmusried, the example from the traffic schedule.
  const k8008 = surveyed.find(({ tracks }) => tracks[0].osm === 255328110);
  expect(k8008 && closures(k8008.tracks)).toEqual([
    [143.375, 151.375],
    [224.75, 232.75],
    [502.125, 510.875],
    [583.25, 592],
  ]);
  for (const { tracks } of surveyed) {
    const spans = barrierSpans(closures(tracks));
    const ticks = WORLD_LOOP_SECONDS * fps;
    const closed = new Uint8Array(ticks);
    const trainNear = new Uint8Array(ticks);
    // The bake keeps three seconds either side of a train on each track.
    const margin = boomSeconds * fps;
    for (const { osm } of tracks)
      for (const [from, to] of reserved.get(osm) ?? []) {
        closed.fill(1, from, to);
        trainNear.fill(1, from + margin, to - margin);
      }
    const reopensBriefly = (tick: number) =>
      [-1, 1].every((direction) =>
        Array.from({ length: holdSeconds * fps }, (_, step) => step).some(
          (step) => closed[(tick + direction * step + ticks) % ticks],
        ),
      );
    for (let tick = 0; tick < ticks; tick++) {
      const { warning, lowered } = gateState(spans, tick / fps);
      const label = `${tracks[0].osm} at ${tick / fps} s`;
      // Reserved road: the lamp warns. A train near the road: the boom is down.
      if (closed[tick]) expect(warning, label).toBe(true);
      if (trainNear[tick]) expect(lowered, label).toBe(1);
      // Open road: the boom stands upright, unless the next train is due at once.
      if (!closed[tick] && !reopensBriefly(tick)) expect(lowered, label).toBe(0);
    }
  }
});

test("a barrier stays down between two trains a second apart", () => {
  // The Arverio and the ICE pass Schloßstraße on neighbouring tracks.
  const schloss = surveyed.find(({ road }) => road.startsWith("Schloßstraße"));
  const raw = schloss ? closures(schloss.tracks) : [];
  const gaps = raw.slice(1).map(([from], i) => from - raw[i][1]);
  expect(Math.min(...gaps)).toBeLessThan(2);
  const spans = barrierSpans(raw);
  expect(spans.length).toBeLessThan(raw.length);
  for (const [i, gap] of gaps.entries()) {
    const between = gateState(spans, raw[i][1] + gap / 2).lowered;
    expect(between).toBe(gap < holdSeconds ? 1 : 0);
  }
  // Joining also works where the short gap spans the end of the loop.
  expect(
    barrierSpans([
      [2, 12],
      [300, 310],
      [709, 718],
    ]),
  ).toEqual([
    [300, 310],
    [709, 732],
  ]);
});

test("the lamp warns before the boom moves and flashes on the world clock", () => {
  const spans = [[100, 112]];
  expect(gateState(spans, 100 - warningSeconds - 0.01).warning).toBe(false);
  expect(gateState(spans, 100 - warningSeconds + 0.01)).toMatchObject({
    warning: true,
    lowered: 0,
  });
  // Amber while cars may still clear the crossing, red from the closure on.
  expect(gateState(spans, 99.9).amber).toBe(true);
  expect(gateState(spans, 100).amber).toBe(false);
  expect(gateState(spans, 111.9).amber).toBe(false);
  // Lowering and raising are monotonic and finish inside the reserved span.
  let previous = 0;
  for (let time = 100; time <= 100 + boomSeconds; time += 0.05) {
    const { lowered } = gateState(spans, time);
    expect(lowered).toBeGreaterThanOrEqual(previous);
    previous = lowered;
  }
  expect(previous).toBeCloseTo(1, 6);
  for (let time = 112 - boomSeconds; time <= 112; time += 0.05) {
    const { lowered } = gateState(spans, time);
    expect(lowered).toBeLessThanOrEqual(previous + 1e-9);
    previous = lowered;
  }
  expect(gateState(spans, 112)).toMatchObject({ lowered: 0, warning: false, lit: false });
  // A whole number of flashes fits the loop: half lit, half dark, never lit when open.
  expect(WORLD_LOOP_SECONDS % flashSeconds).toBe(0);
  expect(gateState(spans, 105 + flashSeconds * 0.25).lit).toBe(true);
  expect(gateState(spans, 105 + flashSeconds * 0.75).lit).toBe(false);
  expect(gateState(spans, 50 + flashSeconds * 0.25).lit).toBe(false);
});

test("a closure right after the seam is announced before it", () => {
  const spans = [[1, 10]];
  expect(gateState(spans, WORLD_LOOP_SECONDS + 1 - warningSeconds - 0.01).warning).toBe(false);
  expect(gateState(spans, WORLD_LOOP_SECONDS + 1 - warningSeconds + 0.01)).toMatchObject({
    warning: true,
    lowered: 0,
  });
  expect(gateState(spans, 0.01).warning).toBe(true);
});

test("a closure running through the end of the loop stays closed across the seam", () => {
  // A span reported by `closures` may end after second 720.
  const spans = [[714, 724]];
  const before = gateState(spans, WORLD_LOOP_SECONDS - 0.01);
  const after = gateState(spans, 0.01);
  expect(before).toMatchObject({ lowered: 1, warning: true });
  expect(after).toMatchObject({ lowered: 1, warning: true });
  expect(gateState(spans, 3.5).lowered).toBeGreaterThan(0);
  expect(gateState(spans, 3.5).lowered).toBeLessThan(0.1);
  expect(gateState(spans, 4.01)).toMatchObject({ lowered: 0, warning: false, lit: false });
  // The surveyed crossings neither jump nor flash differently either side of it.
  for (const { spans: surveyedSpans } of levelCrossings) {
    const last = gateState(surveyedSpans, WORLD_LOOP_SECONDS - 1 / 240);
    const first = gateState(surveyedSpans, 1 / 240);
    expect(Math.abs(last.lowered - first.lowered)).toBeLessThan(0.01);
    expect(first.warning).toBe(last.warning);
  }
});

test("no scheduled car stands between barriers that are more than half lowered", () => {
  expect(levelCrossings.map(({ road }) => road)).toContain("Schloßstraße · L 265");
  for (const { point, along, width, gates, spans, road } of levelCrossings) {
    const [x, y] = point;
    const { schedules, sections } = readRoadAssets(
      (l, t, r, b) => l <= x + 60 && t <= y + 60 && r >= x - 60 && b >= y - 60,
    );
    const [first, second] = gates.map((gate) => gate.at);
    expect(first).toBeLessThan(0);
    expect(second).toBeGreaterThan(0);
    for (let tick = 0; tick < WORLD_LOOP_SECONDS * fps; tick++) {
      const time = tick / fps;
      if (gateState(spans, time).lowered < 0.5) continue;
      for (const lane of sections) {
        const schedule = schedules[lane.course];
        for (const [, phase] of schedule.phases) {
          const pose = roadPosition(schedule, time, phase);
          if (pose < lane.first || pose >= lane.first + lane.length - 1) continue;
          const car = lane.sample(pose);
          if (!car.frame) continue;
          const [east, north] = groundMetres(car.x - x, car.y - y);
          if (Math.abs(north * along[0] - east * along[1]) > width / 2 + 1) continue;
          const at = east * along[0] + north * along[1];
          // Half a vehicle length keeps the bonnet behind the boom.
          expect(at < first - 2.2 || at > second + 2.2, `${road} at ${time} s`).toBe(true);
        }
      }
    }
  }
});

test("the dice only visit the crossing while its barriers warn or are down", () => {
  const [crossing] = levelCrossings.filter(({ road }) => road.startsWith("Schloßstraße"));
  const moments = crossingMoments(crossing.spans);
  expect(moments).toHaveLength(WORLD_LOOP_SECONDS);
  // The Arverio leaves its platform at second 16 and reaches the road at about second 31.
  expect(moments[30]).toBe("1");
  expect(moments[100]).toBe("0");
  for (let second = 0; second < WORLD_LOOP_SECONDS; second++) {
    if (moments[second] !== "1") continue;
    // A visitor arriving within four seconds still sees the lamp or the boom.
    expect(
      [0.5, 4].some((delay) => gateState(crossing.spans, second + delay).warning),
      `second ${second}`,
    ).toBe(true);
  }
});
