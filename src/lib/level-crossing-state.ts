import surveyed from "../data/level-crossings.json";
import { groundMetres, groundPixels } from "./cast-shadow";
import { WORLD_LOOP_SECONDS } from "./map-clock";
import { containsPoint } from "./map-footprint";
import { trains } from "./train-routes";

// scripts/map/rail_crossings.py keeps road traffic off a crossing from three
// seconds before a train comes within eight metres until three seconds after
// it has left, sampled eight times a second.
const rate = 8;
const gateMargin = 3 * rate;
const trackMargin = 8;
// The lamp warns before the boom moves. The boom is down before the
// reserved three seconds end and up again when the road reopens.
export const warningSeconds = 2.5;
export const boomSeconds = 3;
// Half a second lit, half a second dark: 720 flashes in a world loop.
export const flashSeconds = 1;

type Track = { osm: number; along: number; distances: Partial<Record<string, number>> };

// Seconds [from, to) during which the road is reserved. A span that runs
// through the end of the loop ends later than 720.
export function closures(tracks: Track[]) {
  const ticks = WORLD_LOOP_SECONDS * rate;
  const occupied = new Uint8Array(ticks);
  for (const train of trains) {
    const clearance = train.halfLength + trackMargin;
    for (const { distances } of tracks) {
      const distance = distances[train.id];
      if (distance === undefined) continue;
      for (let tick = 0; tick < ticks; tick++)
        if (Math.abs(train.position(tick / rate) - distance) <= clearance) occupied[tick] = 1;
    }
  }
  const closed = new Uint8Array(ticks);
  for (let tick = 0; tick < ticks; tick++) {
    if (!occupied[tick]) continue;
    for (let delta = -gateMargin; delta <= gateMargin; delta++)
      closed[(tick + delta + ticks) % ticks] = 1;
  }
  const spans: number[][] = [];
  for (let tick = 0; tick < ticks; tick++) {
    if (!closed[tick] || closed[(tick + ticks - 1) % ticks]) continue;
    let end = tick;
    while (closed[end % ticks] && end < tick + ticks) end++;
    spans.push([tick / rate, end / rate]);
  }
  return spans;
}

// A second train within this many seconds finds the barrier still down.
// Otherwise the boom would start to rise and drop straight back.
export const holdSeconds = 10;

// The spans a barrier follows: road closures joined across short gaps.
export function barrierSpans(spans: number[][]) {
  const joined: number[][] = [];
  for (const [from, to] of spans) {
    const last = joined.at(-1);
    if (last && from - last[1] < holdSeconds) last[1] = to;
    else joined.push([from, to]);
  }
  const [first] = joined;
  const last = joined.at(-1);
  if (last && first !== last && first[0] + WORLD_LOOP_SECONDS - last[1] < holdSeconds) {
    last[1] = first[1] + WORLD_LOOP_SECONDS;
    joined.shift();
  }
  return joined;
}

const ease = (t: number) => {
  const clamped = Math.min(1, Math.max(0, t));
  return clamped * clamped * (3 - 2 * clamped);
};

// How far the boom is lowered, from 0 to 1, and whether the lamp is warning.
export function gateState(spans: number[][], seconds: number) {
  let lowered = 0;
  let warning = false;
  let closed = false;
  for (const [from, to] of spans) {
    // The previous lap covers a warning that starts before the seam.
    for (const lap of [-WORLD_LOOP_SECONDS, 0, WORLD_LOOP_SECONDS]) {
      const time = seconds + lap;
      if (time < from - warningSeconds || time >= to) continue;
      warning = true;
      closed ||= time >= from;
      lowered = Math.max(
        lowered,
        Math.min(ease((time - from) / boomSeconds), ease((to - time) / boomSeconds)),
      );
    }
  }
  const lit = warning && seconds % flashSeconds < flashSeconds / 2;
  // Cars may still clear the crossing on amber. Red starts with the closure.
  return { lowered, warning, lit, amber: warning && !closed };
}

export type Gate = {
  // Ground point of the drive post in native pixels.
  x: number;
  y: number;
  // Painting depth. A train is one long sprite sorted by its centre, so a
  // barrier beyond the track sorts behind it and one in front sorts ahead.
  order: number;
  // Unit vectors in metres east and north: towards the middle of the road and away from the track.
  inward: number[];
  away: number[];
  length: number;
  // Metres along the road from the first rail axis.
  at: number;
};

// Native pixels each barrier canvas covers around the foot of its drive post.
export const gateBox = { left: 20, top: 17, width: 40, height: 24 };

// Barriers stand this far from the outer rail axes and from the carriageway.
const setback = 3.2;
const verge = 0.5;

// Every crossing a train reaches inside the illustrated area, with a half
// barrier on the right of each approach.
const sites: { road: string; bearing: number; width: number; tracks: Track[] }[] = surveyed;
export const levelCrossings = sites.flatMap(({ road, bearing, width, tracks }) => {
  const spans = barrierSpans(closures(tracks));
  const train = trains.find((entry) => tracks[0].distances[entry.id] !== undefined);
  const distance = train && tracks[0].distances[train.id];
  if (!spans.length || !train || distance === undefined) return [];
  const point = train.railPose(distance);
  if (!containsPoint(point.x, point.y)) return [];
  const angle = (bearing * Math.PI) / 180;
  const along = [Math.cos(angle), Math.sin(angle)];
  // To the right of a driver heading along the road.
  const right = [Math.sin(angle), -Math.cos(angle)];
  const offsets = tracks.map((track) => track.along);
  // Roads often cross at an angle. Step each barrier back along the road
  // until both ends of its boom keep the setback from every rail axis.
  const ahead = train.railPose(distance + 4);
  const behind = train.railPose(distance - 4);
  const [railEast, railNorth] = groundMetres(ahead.x - behind.x, ahead.y - behind.y);
  const railLength = Math.hypot(railEast, railNorth);
  const normal = [-railNorth / railLength, railEast / railLength];
  const acrossRail = (at: number, reach: number) =>
    Math.min(
      ...offsets.map((track) =>
        Math.abs(
          ((at - track) * along[0] + reach * right[0]) * normal[0] +
            ((at - track) * along[1] + reach * right[1]) * normal[1],
        ),
      ),
    );
  const clear = (start: number, step: number, side: number) => {
    let at = start;
    const pivot = side * (width / 2 + verge);
    while (
      Math.abs(at - start) < 12 &&
      Math.min(acrossRail(at, pivot), acrossRail(at, side * 0.2)) < setback
    )
      at += step;
    return at;
  };
  const gates = [
    { at: clear(Math.min(...offsets) - setback, -0.25, 1), side: 1 },
    { at: clear(Math.max(...offsets) + setback, 0.25, -1), side: -1 },
  ].map(({ at, side }): Gate => {
    const reach = side * (width / 2 + verge);
    const [dx, dy] = groundPixels(
      along[0] * at + right[0] * reach,
      along[1] * at + right[1] * reach,
    );
    // The foot of the nearest rail axis decides which side the camera sees.
    const nearest = offsets.reduce((a, b) => (Math.abs(at - a) < Math.abs(at - b) ? a : b));
    const [, railY] = groundPixels(along[0] * nearest, along[1] * nearest);
    return {
      x: point.x + dx,
      y: point.y + dy,
      order: point.y + dy + (dy > railY ? 24 : -24),
      inward: [-side * right[0], -side * right[1]],
      away: [-side * along[0], -side * along[1]],
      // A half barrier closes its own lane.
      length: width / 2 + verge - 0.2,
      at,
    };
  });
  return [
    {
      id: tracks.map((track) => track.osm).join("-"),
      road,
      point: [point.x, point.y],
      // Metres east and north of one metre along the road, and the carriageway width.
      along,
      width,
      spans,
      gates,
      bounds: [
        Math.min(...gates.map((gate) => gate.x)) - gateBox.left,
        Math.min(...gates.map((gate) => gate.y)) - gateBox.top,
        Math.max(...gates.map((gate) => gate.x)) + gateBox.width - gateBox.left,
        Math.max(...gates.map((gate) => gate.y)) + gateBox.height - gateBox.top,
      ],
    },
  ];
});

// One character per world second, set while a barrier warns or is down.
export function crossingMoments(spans: number[][]) {
  return Array.from({ length: WORLD_LOOP_SECONDS }, (_, second) =>
    gateState(spans, second + 0.5).warning || gateState(spans, second + 4).warning ? "1" : "0",
  ).join("");
}
