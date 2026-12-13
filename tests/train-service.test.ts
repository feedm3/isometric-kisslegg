import { expect, test } from "vitest";
import crossings from "../data/osm/rail-crossings.json";
import turnbacks from "../src/data/railway-turnbacks.json";
import station from "../src/data/station.json";
import { WORLD_LOOP_SECONDS } from "../src/lib/map-clock";
import { containsPoint } from "../src/lib/map-footprint";
import { trains } from "../src/lib/train-routes";
import witness from "./fixtures/rail-crossing-windows.json";

type Train = (typeof trains)[number];

function ends(train: Train, center: number) {
  const half = train.halfLength;
  return [train.railPose(center - half), train.railPose(center + half)];
}

test("the physical couplings line up from the first cab to the last", () => {
  for (const train of trains) {
    const expected = { ice: 106.7, arverio: 74.7, bodo: 51 }[train.id];
    let edge = -expected / 2;
    for (const { length, shift } of train.coaches) {
      expect(shift - length / 2, train.id).toBeCloseTo(edge);
      edge = shift + length / 2;
    }
    expect(edge, train.id).toBeCloseTo(expected / 2);
    expect(train.halfLength, train.id).toBeCloseTo(expected / 2);
  }
});

test("the rendered coaches meet at their shared coupler on bends", () => {
  const { azimuth, foreshortening } = turnbacks.camera;
  for (const train of trains) {
    let worst = 0;
    for (let tick = 0; tick < WORLD_LOOP_SECONDS * 8; tick++) {
      const centre = train.position(tick / 8);
      let previous: number[] | undefined;
      for (const [i, coach] of train.coaches.entries()) {
        const d = centre + coach.shift;
        if (d >= 0 && d <= train.length) {
          previous = undefined; // station poses have a separate artwork sheet
          continue;
        }
        const { x, y, heading } = train.coachPose(d, i);
        const angle = (heading * Math.PI) / 128 + azimuth;
        const dx = (3.8 * coach.length * Math.cos(angle)) / 2;
        const dy = (-3.8 * coach.length * Math.sin(angle) * foreshortening) / 2;
        if (previous)
          worst = Math.max(worst, Math.hypot(x - dx - previous[0], y - dy - previous[1]));
        previous = [x + dx, y + dy];
      }
    }
    // Discrete headings and the gradient leave some projected error.
    expect(worst, train.id).toBeLessThan(3);
  }
});

test("the through trains change cabs beyond both edges and use the same platforms in return", () => {
  expect(turnbacks.period).toBe(WORLD_LOOP_SECONDS);
  for (const train of trains.filter(({ id }) => id !== "bodo")) {
    const { stop } = station.services[train.routeIndex];
    const limits = turnbacks.services[train.id];
    const terminals = train.id === "ice" ? [limits.far, limits.near] : [limits.near, limits.far];
    for (const [i, terminal] of terminals.entries()) {
      if (terminal === null) throw new Error("Missing through-train turnback");
      const arrival = (i * WORLD_LOOP_SECONDS) / 2;
      expect(train.position(arrival)).toBe(stop);
      expect(train.position(arrival + 10)).toBe(stop);
      for (const delta of [184, 188, 192]) expect(train.position(arrival + delta)).toBe(terminal);
      for (const { x, y } of ends(train, terminal)) expect(containsPoint(x, y)).toBe(false);
      const direction = Math.sign(terminal - stop);
      expect(
        direction * (train.position(arrival + 150) - train.position(arrival + 149)),
      ).toBeGreaterThan(0);
      expect(
        direction * (train.position(arrival + 230) - train.position(arrival + 229)),
      ).toBeLessThan(0);
      expect(train.position(arrival + 359.9)).toBeCloseTo(stop, 1);
    }
  }
});

test("the bodo stops in Kißlegg and retraces its inbound path on the Reute branch", () => {
  const train = trains.find(({ id }) => id === "bodo");
  if (!train) throw new Error("Missing bodo service");
  const { stop } = station.services[train.routeIndex];
  for (const time of [16, 376]) {
    expect(train.position(time - 30)).toBeGreaterThan(stop);
    expect(train.position(time)).toBe(stop);
    expect(train.position(time + 18)).toBe(stop);
    expect(train.position(time + 48)).toBeCloseTo(train.position(time - 30));
    expect(train.position(time + 187)).toBe(turnbacks.services.bodo.far);
  }
});

test("each coach advances continuously through the world boundary, including the moving shuttle", () => {
  for (const train of trains) {
    for (let t = -0.125; t < WORLD_LOOP_SECONDS; t += 0.125) {
      const before = train.position(t);
      const after = train.position(t + 0.125);
      // 160 km/h is the atlas service speed bound. A wrap to the other edge
      // would move the entire consist several kilometres in this interval.
      expect(Math.abs(after - before)).toBeLessThan((160 / 3.6) * 0.125);
    }
  }
  const shuttle = trains.find(({ id }) => id === "bodo");
  expect(shuttle?.position(WORLD_LOOP_SECONDS - 0.125)).toBeGreaterThan(shuttle?.position(0) ?? 0);
  expect(shuttle?.position(0)).toBeGreaterThan(shuttle?.position(0.125) ?? Infinity);
});

test("the camera waits for both ends of each returning formation to clear the clouds", () => {
  // The committed cloud raster has a clear centre but an obscured outer cab
  // at each of these approach timings. The bare formation still follows its rail.
  for (const [id, underCloud, clear] of [
    ["ice", 216, 260.375],
    ["ice", 572.25, 588.5],
    ["arverio", 213.625, 229.25],
    ["arverio", 577.875, 620.75],
    ["bodo", 230.375, 266.625],
  ] as const) {
    const train = trains.find((candidate) => candidate.id === id);
    if (!train) throw new Error(`Missing ${id}`);
    const distance = train.position(underCloud);
    const { x, y } = train.railPose(distance);
    expect(containsPoint(x, y), `${id} at ${underCloud}`).toBe(true);
    expect(train.followPoint(underCloud), `${id} at ${underCloud}`).toBeUndefined();
    expect(train.position(underCloud + 1)).not.toBe(distance);
    // The full train first clears the camera margin on this 8 Hz tick.
    expect(train.followPoint(clear - 0.125), id).toBeUndefined();
    const returned = train.railPose(train.position(clear));
    expect(train.followPoint(clear)).toEqual([returned.x, returned.y]);
  }
});

test("coach bodies keep clearance on the shared single-track approaches", () => {
  type Point = { x: number; y: number };
  function distanceToSegment(p: Point, a: Point, b: Point) {
    const dx = b.x - a.x,
      dy = b.y - a.y;
    const length = dx * dx + dy * dy;
    const t = length ? Math.min(1, Math.max(0, ((p.x - a.x) * dx + (p.y - a.y) * dy) / length)) : 0;
    return Math.hypot(p.x - a.x - t * dx, p.y - a.y - t * dy);
  }
  function orientation(a: Point, b: Point, p: Point) {
    return (b.x - a.x) * (p.y - a.y) - (b.y - a.y) * (p.x - a.x);
  }
  let clearance = Infinity;
  const step = 0.02;
  for (let frame = -1; frame < WORLD_LOOP_SECONDS / step; frame++) {
    const t = frame * step;
    const coaches = trains.map((train) =>
      train.coaches.map(({ length, shift }) => {
        const center = train.position(t) + shift;
        return [
          train.railPose(center - (length - 0.3) / 2),
          train.railPose(center + (length - 0.3) / 2),
        ];
      }),
    );
    for (let a = 0; a < coaches.length; a++)
      for (let b = a + 1; b < coaches.length; b++) {
        for (const [front, rear] of coaches[a])
          for (const [p, q] of coaches[b]) {
            const crossing =
              orientation(front, rear, p) * orientation(front, rear, q) < 0 &&
              orientation(p, q, front) * orientation(p, q, rear) < 0;
            if (crossing) throw new Error(`Two formations intersect at phase ${t}`);
            clearance = Math.min(
              clearance,
              distanceToSegment(front, p, q),
              distanceToSegment(rear, p, q),
              distanceToSegment(p, front, rear),
              distanceToSegment(q, front, rear),
            );
          }
      }
  }
  // An overlap on the same rail makes this zero even when the centres are far apart.
  expect(clearance).toBeGreaterThan(8);
});

test("the displayed trains pass the same level-crossing windows reserved in the road bake", () => {
  const { fps } = witness;
  const samples = WORLD_LOOP_SECONDS * fps;
  const margin = 3 * fps;
  const positions = trains.map((train) => ({
    id: train.id,
    clearance: train.halfLength + 8,
    at: Array.from({ length: samples }, (_, tick) => train.position(tick / fps)),
  }));
  const windows = crossings.map((crossing) => {
    const closed = new Uint8Array(samples);
    for (const train of positions) {
      const distance = crossing.distances[train.id];
      if (distance === undefined) continue;
      for (let tick = 0; tick < samples; tick++) {
        if (Math.abs(train.at[tick] - distance) > train.clearance) continue;
        for (let delta = -margin; delta <= margin; delta++) {
          closed[(tick + delta + samples) % samples] = 1;
        }
      }
    }
    const edges = Array.from({ length: samples + 1 }, (_, tick) => tick).filter(
      (tick) => (closed[tick - 1] ?? 0) !== (closed[tick] ?? 0),
    );
    const closedTicks = [];
    for (let edge = 0; edge < edges.length; edge += 2) {
      closedTicks.push([edges[edge], edges[edge + 1]]);
    }
    return { osm: crossing.osm, closedTicks };
  });
  expect(windows).toEqual(witness.windows);
});
