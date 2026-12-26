import { groundMetres, shadowReach } from "./cast-shadow";
import { WORLD_LOOP_SECONDS } from "./map-clock";
import type { View } from "./street-sprites";

// Control polygon in the oblique image, at the height of the pilot. A
// periodic cubic B-spline joins the bends without a jump in speed or bank.
const course = [
  [1780, 860, "Neues Schloss"],
  [750, 1950, "Zellersee"],
  [1620, 3180, "Pfaffenweiler"],
  [1400, 4890, "Richtung Bärenweiler"],
  [580, 6210, "Lautersee"],
  [-1350, 5300, "Richtung Burgermoos"],
  [-3320, 4250, "Burgermoos"],
  [-3230, 2790, "Burgermoos"],
  [-3600, 1320, "Richtung Burg"],
  [-5640, -170, "Wald bei Burg"],
  [-4810, -1920, "Wald bei Burg"],
  [-2500, -2400, "Richtung Obersee"],
  [-650, -1640, "Obersee"],
  [-1000, -220, "Strandbad"],
  [1180, 100, "Bahnhof Kißlegg"],
  [3200, -480, "Richtung Emmelhofen"],
  [4360, -1700, "Emmelhofen"],
  [6330, -1290, "Richtung Solarpark"],
  [7400, -190, "Richtung Solarpark"],
  [7800, 1230, "Solarpark"],
  [8000, 2540, "Zaisenhofen"],
  [6750, 4350, "Zaisenhofen"],
  [4790, 5170, "Unterhaid"],
  [3580, 3710, "Bikepark"],
  [3770, 2260, "Richtung Schulzentrum"],
  [5430, 1050, "Schulzentrum"],
  [3890, 615, "Richtung Schlosspark"],
] as const;
const leg = WORLD_LOOP_SECONDS / course.length;
const height = 72;
const rise = height * 3.8 * Math.cos((38 * Math.PI) / 180);
const [dx, dy] = shadowReach(height);
export const flightShadow = { x: dx, y: dy + rise };

function cubic(a: number, b: number, c: number, d: number) {
  const x = (a + 4 * b + c) / 6;
  const v = (c - a) / 2;
  const q = (a - 2 * b + c) / 2;
  const r = (d - 3 * c + 3 * b - a) / 6;
  return {
    at: (t: number) => x + t * (v + t * (q + t * r)),
    speed: (t: number) => (v + t * (2 * q + 3 * t * r)) / leg,
    acceleration: (t: number) => (2 * q + 6 * t * r) / (leg * leg),
  };
}
const pieces = course.map((_, i) => {
  const at = (offset: number) => course[(i + course.length + offset) % course.length];
  const axis = (k: 0 | 1) => cubic(at(-1)[k], at(0)[k], at(1)[k], at(2)[k]);
  return { x: axis(0), y: axis(1) };
});

// Parameterise the course by ground distance. Otherwise a tight bend would
// slow the plane almost to a crawl. No pose files or per-frame integration.
const steps = 16;
const distance = [0];
for (const { x, y } of pieces) {
  for (let i = 1; i <= steps; i++) {
    const from = (i - 1) / steps,
      to = i / steps;
    const [east, north] = groundMetres(x.at(to) - x.at(from), y.at(to) - y.at(from));
    distance.push(distance[distance.length - 1] + Math.hypot(east, north));
  }
}
const cruise = distance[distance.length - 1] / WORLD_LOOP_SECONDS;

function segment(seconds: number) {
  const phase = (((seconds + 24) % WORLD_LOOP_SECONDS) + WORLD_LOOP_SECONDS) % WORLD_LOOP_SECONDS;
  const target = phase * cruise;
  let low = 0,
    high = distance.length - 1;
  while (low + 1 < high) {
    const mid = (low + high) >>> 1;
    if (distance[mid] <= target) low = mid;
    else high = mid;
  }
  const i = Math.floor(low / steps);
  const t = ((low % steps) + (target - distance[low]) / (distance[high] - distance[low])) / steps;
  return { x: pieces[i].x, y: pieces[i].y, t, i };
}
export function sightseeingPoint(seconds: number) {
  const { x, y, t } = segment(seconds);
  return [x.at(t), y.at(t)];
}

export function sightseeingAttitude(seconds: number) {
  const { x, y, t } = segment(seconds);
  const [east, north] = groundMetres(x.speed(t), y.speed(t));
  const [ax, ay] = groundMetres(x.acceleration(t), y.acceleration(t));
  const speed = Math.hypot(east, north);
  const heading = Math.atan2(north, east);
  const bank = Math.atan2((east * ay - north * ax) * cruise ** 2, 9.81 * speed ** 3);
  return { heading, bank };
}

// A spline segment stays in the hull of its four control points. Include
// the projected shadow and the complete 48-pixel aircraft canvas.
export const sightseeingBounds = course.map((_, i) => {
  const hull = [i - 1, i, i + 1, i + 2].map((n) => course[(n + course.length) % course.length]);
  const xs = hull.map((p) => p[0]),
    ys = hull.map((p) => p[1]);
  return [
    Math.min(...xs) - 24,
    Math.min(...ys) - 24,
    Math.max(...xs) + flightShadow.x + 24,
    Math.max(...ys) + flightShadow.y + 24,
  ];
});

export function planeApproaching(seconds: number, view: View) {
  const [x, y] = sightseeingPoint(seconds);
  // Over four seconds' lead at cruising speed. This also covers a quarter
  // second between checks at the editor's fastest playback rate (12x).
  return (
    x + flightShadow.x >= view.left - 370 &&
    x <= view.right + 370 &&
    y + flightShadow.y >= view.top - 370 &&
    y <= view.bottom + 370
  );
}

// Narrate the visible landscape, including the turns between landmarks.
export function sightseeingLandmark(seconds: number) {
  const { i, t } = segment(seconds);
  return course[(i + Math.round(t)) % course.length][2];
}
