import { shadowReach } from "./cast-shadow";
import { flightAxis } from "./flight-course";
import { WORLD_LOOP_SECONDS, worldPhase } from "./map-clock";
import type { View } from "./street-sprites";

export const DUET_PERIOD = 45;
export const balloonRide = { id: "ballonfahrt", title: "Ballonfahrt" };
export const gooseStory = { id: "gans-schoen-verliebt", title: "Gans schön verliebt!" };

const chapters: [number, string][] = [
  [0, "Liebe auf den ersten Blick"],
  [6, "Darf ich bitten?"],
  [12, "Ein Blümchen für dich"],
  [18, "Huch, Gegenwind!"],
  [23, "Rettet die Blüte!"],
  [29, "Steht dir ausgezeichnet!"],
  [37, "Ein Küsschen zum Abschied"],
];

export function duetChapter(seconds: number) {
  const t = worldPhase(seconds * 1000) % DUET_PERIOD;
  return chapters.findLast(([start]) => t >= start)?.[1] ?? chapters[0][1];
}

// Ground coordinates and height of the basket in metres. A span lasts
// thirty seconds. Closer controls let the balloon linger over the town.
const course = [
  [1840, 1170, 79],
  [1540, 2180, 76],
  [30, 1990, 71],
  [-230, 840, 77],
  [-510, -680, 83],
  [-1260, -1760, 91],
  [-3070, -980, 93],
  [-3930, 220, 90],
  [-4440, 1460, 86],
  [-4700, 2810, 82],
  [-4950, 3870, 79],
  [-5015, 5070, 75],
  [-3210, 5640, 69],
  [-1310, 5710, 67],
  [900, 5980, 71],
  [2950, 6450, 78],
  [4770, 6980, 85],
  [6700, 6580, 92],
  [7670, 5670, 94],
  [7845, 4540, 91],
  [7120, 3440, 89],
  [5930, 2620, 91],
  [4720, 1930, 98],
  [3460, 1340, 92],
];
const leg = WORLD_LOOP_SECONDS / course.length;
const horizontal = flightAxis(course.map(([x]) => x));
const vertical = flightAxis(course.map(([, y]) => y));
const lift = flightAxis(course.map(([, , h]) => h));
const rise = 3.8 * Math.cos((38 * Math.PI) / 180);
export const balloonTilt = Math.sin((38 * Math.PI) / 180);
const [sunX, sunY] = shadowReach(1);
const envelopeCentre = 15;

// Undo the camera's foreshortening before orienting the goose. A change
// in altitude tilts the flight, but never changes its ground heading.
export function balloonHeading(seconds: number) {
  const position = worldPhase(seconds * 1000) / leg;
  const i = Math.floor(position);
  const t = position - i;
  const dx = horizontal[i].speed(t);
  const dy = vertical[i].speed(t) / balloonTilt;
  const speed = Math.hypot(dx, dy);
  return { forwardX: dx / speed, forwardY: dy / speed };
}

export function balloonAt(seconds: number) {
  const position = worldPhase(seconds * 1000) / leg;
  const i = Math.floor(position);
  const t = position - i;
  const x = horizontal[i].at(t);
  const ground = vertical[i].at(t);
  const height = lift[i].at(t);
  const y = ground - height * rise;
  const shadeX = x + sunX * (height + envelopeCentre);
  const shadeY = ground + sunY * (height + envelopeCentre);
  return { x, y, height, shadeX, shadeY };
}

export function balloonPoint(seconds: number) {
  const { x, y } = balloonAt(seconds);
  return [x, y - 37];
}

export function duetPoint(seconds: number) {
  const { x, y } = balloonAt(seconds);
  return [x + 13, y - 3];
}

// The two projections are linear in the three spline coordinates. Both
// stay within their respective four-point hulls throughout each span.
export const balloonBounds = course.map((_, i) => {
  const hull = [-1, 0, 1, 2].map((k) => course[(i + k + course.length) % course.length]);
  return [
    Math.min(...hull.map(([x]) => x)) - 40,
    Math.min(...hull.map(([, y, h]) => y - h * rise)) - 86,
    Math.max(...hull.map(([x, , h]) => x + sunX * (h + envelopeCentre))) + 45,
    Math.max(...hull.map(([, y, h]) => y + sunY * (h + envelopeCentre))) + 30,
  ];
});

export function balloonApproaching(seconds: number, view: View) {
  const { x, y, shadeX, shadeY } = balloonAt(seconds);
  // Four seconds at the fastest point of the circuit. Also covers the
  // quarter-second approach check at 12× in the editor.
  return (
    x - 40 < view.right + 300 &&
    shadeX + 45 > view.left - 300 &&
    y - 86 < view.bottom + 300 &&
    shadeY + 30 > view.top - 300
  );
}

const landmarks: [number, string][] = [
  [0, "Neues Schloss"],
  [9, "St. Gallus und Ulrich"],
  [18, "Zellersee"],
  [49, "Am Westufer"],
  [68, "St. Anna"],
  [90, "Richtung Strandbad"],
  [109, "Obersee"],
  [155, "Über den Wiesen"],
  [186, "Richtung Burg"],
  [213, "Burg"],
  [238, "Über der Bahnstrecke"],
  [280, "Richtung Burgermoos"],
  [307, "Burgermoos"],
  [351, "Über den Wäldern"],
  [391, "Richtung Lautersee"],
  [413, "Lautersee"],
  [432, "Über den Feldern"],
  [472, "Richtung Schurtannen"],
  [535, "Richtung Zaisenhofen"],
  [580, "Zaisenhofen"],
  [610, "Richtung Löhle"],
  [626, "Löhle"],
  [645, "Zurück nach Kißlegg"],
  [686, "Richtung Schlosspark"],
  [714, "Neues Schloss"],
];

export function balloonLandmark(seconds: number) {
  const time = worldPhase(seconds * 1000);
  return landmarks.findLast(([start]) => time >= start)?.[1] ?? landmarks[0][1];
}
