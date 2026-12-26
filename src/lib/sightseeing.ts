import { groundMetres, shadowReach } from "./cast-shadow";
import { flightCourse } from "./flight-course";
import { worldPhase } from "./map-clock";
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
const greeting = 680.45;
const greetingSeconds = 5;
const height = 72;
export const flightRise = height * 3.8 * Math.cos((38 * Math.PI) / 180);
const [dx, dy] = shadowReach(height);
export const flightShadow = { x: dx, y: dy + flightRise };

const { segment, cruise } = flightCourse(course, 24);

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
  let bank = Math.atan2((east * ay - north * ax) * cruise ** 2, 9.81 * speed ** 3);
  // Answer the wave on the schoolyard with one gentle rock of the wings.
  // The rolls cancel, with zero roll rate at entry and exit. The pilot,
  // projected shadow and the follow camera stay on the same flight path.
  const age = worldPhase(seconds * 1000) - greeting;
  if (age > 0 && age < greetingSeconds) {
    const t = (Math.PI * age) / greetingSeconds;
    bank += 0.27 * Math.sin(t) * Math.sin(2 * t);
  }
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
  const time = worldPhase(seconds * 1000);
  if (time >= greeting - 1 && time < greeting + greetingSeconds) return "Flügelgruß am Pausenhof";
  if (time >= 694 && time < 699.25) return "Storchennest am Neuen Schloss";
  const { i, t } = segment(seconds);
  return course[(i + Math.round(t)) % course.length][2];
}
