import { groundMetres, groundPixels, shadowReach } from "./cast-shadow";
import { fitWorldPeriod, WORLD_LOOP_SECONDS } from "./map-clock";
import { containsPoint } from "./map-footprint";
import type { View } from "./street-sprites";

// Three skeins of greylag geese cross the whole map once in every world loop,
// at the 15 m/s of a commuting goose. Ground points are native pixels below
// the leader. Every flight starts and ends under the cloud fringe.
type Flight = { phase: number; duration: number; start: number[]; end: number[] };
export const flights: Flight[] = [
  // North-east over the Neues Schloss, at world second 307.
  { phase: 20, duration: 480, start: [-7555, 9272], end: [8292, -4447] },
  // West over the Zellersee, at world second 547.
  { phase: 326, duration: 434, start: [11730, -2175], end: [-9193, 5936] },
  // South over the Schlosspark, at world second 67. This flight spans the seam.
  { phase: 581, duration: 541, start: [4067, -6037], end: [-1530, 12622] },
];
// 1200 wing beats fit the world loop.
export const beatSeconds = fitWorldPeriod(0.6);
export const beatFrames = [0, 1, 2, 1];
export const altitude = 34;
// Screen rise per metre of height: 3.8 px/m at 38° camera elevation.
export const lift = 3.8 * Math.cos((38 * Math.PI) / 180);
// Painted 1.6 times life size: a true 1.6 m wingspan is two screen pixels at
// town zoom and would read as dust.
export const gooseSize = 1.6;

// Seconds since a skein entered the map.
export function flightTime({ phase }: Flight, seconds: number) {
  return (((seconds - phase) % WORLD_LOOP_SECONDS) + WORLD_LOOP_SECONDS) % WORLD_LOOP_SECONDS;
}

// The point on the ground below the leading goose, or nothing after it left.
export function flightPoint(flight: Flight, seconds: number) {
  const mix = flightTime(flight, seconds) / flight.duration;
  if (mix >= 1) return;
  const { start, end } = flight;
  return [start[0] + (end[0] - start[0]) * mix, start[1] + (end[1] - start[1]) * mix];
}

// Include the shadow, the painter's 200 px lead and three seconds in flight
// between checks during fast route playback.
export function flockApproaching(seconds: number, view: View) {
  return flights.some((flight) => {
    const point = flightPoint(flight, seconds);
    return (
      point &&
      point[0] >= view.left - 540 &&
      point[0] <= view.right + 540 &&
      point[1] >= view.top - 540 &&
      point[1] <= view.bottom + 540
    );
  });
}

// Flight direction over the ground in radians, counter-clockwise from east.
export function flightHeading({ start, end }: Flight) {
  const [east, north] = groundMetres(end[0] - start[0], end[1] - start[1]);
  return Math.atan2(north, east);
}

// Where the camera frames the geese: halfway between a skein and its shadow.
// It stays with the skein that has been over the map longest until that leaves.
export function flockView(seconds: number) {
  let longest = -1;
  let view: number[] | undefined;
  for (const flight of flights) {
    const point = flightPoint(flight, seconds);
    const time = flightTime(flight, seconds);
    if (!point || time < longest || !containsPoint(point[0], point[1])) continue;
    const [dx, dy] = shadowReach(altitude);
    longest = time;
    view = [point[0] + dx / 2, point[1] + (dy - lift * altitude) / 2];
  }
  return view;
}

export const formation = [0, 1, -1, 2, -2, 3, -3].map((slot) => ({
  // Metres behind the leader and to its left.
  back: Math.abs(slot) * 3.1,
  left: slot * 2.5,
  // Each goose beats slightly out of step with its neighbour.
  beat: Math.abs(slot) % beatFrames.length,
}));

// Native pixels from the ground point for a part of a goose: metres ahead,
// to the left and above the ground on a heading.
export function flockPixel(heading: number, ahead: number, left: number, up: number) {
  const [x, y] = groundPixels(
    ahead * Math.cos(heading) - left * Math.sin(heading),
    ahead * Math.sin(heading) + left * Math.cos(heading),
  );
  return [x, y - lift * up];
}

// One frame holds a skein and its shadow on the ground, in native pixels
// around the ground point below the leader.
export function skeinFrame(heading: number) {
  const reach = gooseSize * 1.2;
  const points = formation.flatMap(({ back, left }) =>
    [-reach, reach].flatMap((ahead) =>
      [-reach, reach].flatMap((side) => {
        const [x, y] = flockPixel(heading, ahead - back, side + left, 0);
        const [dx, dy] = shadowReach(altitude);
        return [
          [x + dx, y + dy],
          [x, y - lift * (altitude + 1)],
        ];
      }),
    ),
  );
  const left = Math.ceil(-Math.min(...points.map(([x]) => x))) + 2;
  const top = Math.ceil(-Math.min(...points.map(([, y]) => y))) + 2;
  return {
    left,
    top,
    width: left + Math.ceil(Math.max(...points.map(([x]) => x))) + 2,
    height: top + Math.ceil(Math.max(...points.map(([, y]) => y))) + 2,
  };
}

// Culling boxes along every flight, wide enough for the geese and their shadow.
export const flockBounds = flights.flatMap((flight) => {
  const frame = skeinFrame(flightHeading(flight));
  const { start, end } = flight;
  const parts = 16;
  return Array.from({ length: parts }, (_, part) => {
    const a = [0, 1].map((axis) => start[axis] + ((end[axis] - start[axis]) * part) / parts);
    const b = [0, 1].map((axis) => start[axis] + ((end[axis] - start[axis]) * (part + 1)) / parts);
    return [
      Math.min(a[0], b[0]) - frame.left,
      Math.min(a[1], b[1]) - frame.top,
      Math.max(a[0], b[0]) - frame.left + frame.width,
      Math.max(a[1], b[1]) - frame.top + frame.height,
    ];
  });
});
