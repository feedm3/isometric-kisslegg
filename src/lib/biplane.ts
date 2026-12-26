import { type Aircraft, aircraftCanvas, aircraftPainter, type Vector } from "./aircraft";
import { groundPixels, shadowReach } from "./cast-shadow";
import { bindActor } from "./map-actor";
import { flightShadow, sightseeingAttitude, sightseeingPoint } from "./sightseeing";
import type { StreetScene, View } from "./street-sprites";

// Original open-cockpit single-seater. Local axes in metres: nose, port, up.
// Two staggered 9.8 / 9.2 m wings, a 7.4 m fuselage and a 2.2 m propeller.
const red = "#d33624",
  scarlet = "#ed4b2d",
  shade = "#982923";
const ivory = "#fff4d0",
  gold = "#ffc449",
  charcoal = "#29343a";
function touringPlane() {
  const model: Aircraft = { name: "Doppeldecker", vertices: [], faces: [] };
  function face(color: string, ...points: Vector[]) {
    const start = model.vertices.length;
    model.vertices.push(...points);
    model.faces.push([color, points.map((_, i) => start + i)]);
  }
  // Join two rings in the mesh, including the side walls of the tyres
  // and helmet that become visible in a steep turn.
  function join(a: Vector[], b: Vector[], paint: string | string[]) {
    for (let i = 0; i < a.length; i++) {
      const j = (i + 1) % a.length;
      face(typeof paint === "string" ? paint : paint[i], a[i], b[i], b[j], a[j]);
    }
  }
  // Oblong fuselage sections, from the keel up the port side to the spine.
  const bodyPaint = [
    "#76292a",
    shade,
    red,
    ivory,
    scarlet,
    "#fb6541",
    "#ff7750",
    scarlet,
    ivory,
    red,
    shade,
    "#76292a",
  ];
  function ring(x: number, radius: number, centre = 0): Vector[] {
    return bodyPaint.map((_, i) => {
      const theta = (i * Math.PI) / 6;
      return [x, radius * Math.sin(theta), centre - radius * 1.14 * Math.cos(theta)];
    });
  }
  const rings = [
    ring(-3.94, 0.07, 0.14),
    ring(-3.1, 0.19, 0.09),
    ring(-2.87, 0.21, 0.08),
    ring(-1.2, 0.43),
    ring(-0.2, 0.5),
    ring(1.35, 0.53),
    ring(2.07, 0.48),
    ring(2.18, 0.5),
    ring(2.81, 0.5),
    ring(2.95, 0.39),
  ];
  const cowl = bodyPaint.map((_, i) => (i >= 4 && i < 8 ? "#515d63" : charcoal));
  for (let k = 1; k < rings.length; k++) {
    const paint = k === 2 || k === 7 ? gold : k === 8 ? cowl : k === 9 ? "#263239" : bodyPaint;
    join(rings[k - 1], rings[k], paint);
  }
  face("#17222a", ...rings[rings.length - 1]);
  // The wings are split at the struts and stripes so that near and far
  // panels sort independently as the pilot banks towards the viewer.
  for (const sign of [-1, 1]) {
    for (const upper of [false, true]) {
      const z = upper ? 1.18 : -0.45;
      const front = upper ? 1.57 : 1.04;
      const tip = upper ? 4.9 : 4.6;
      const stations = [0, 0.63, 1.52, 2.52, 3.18, 3.35, 3.67, 4.04, tip - 0.18, tip];
      const stripe = [red, scarlet, red, scarlet, ivory, red, ivory, red, gold];
      function wing(station: number, chord: number): Vector {
        const y = stations[station];
        const round = station === stations.length - 1 ? 0.34 : 0;
        return [
          front - 0.055 * y - round - chord * (1.55 - 0.03 * y - 2 * round),
          sign * y,
          z + 0.026 * y - 0.085 * chord,
        ];
      }
      for (let j = 0; j < stations.length - 1; j++) {
        const color = stripe[j];
        face(
          upper ? color : color === ivory ? "#efce9a" : shade,
          wing(j, 0),
          wing(j + 1, 0),
          wing(j + 1, 1),
          wing(j, 1),
        );
        face(upper ? "#ff8c53" : red, wing(j, 0), wing(j + 1, 0), wing(j + 1, 0.09), wing(j, 0.09));
        face(
          upper ? "#af2d21" : "#782226",
          wing(j, 0.94),
          wing(j + 1, 0.94),
          wing(j + 1, 1),
          wing(j, 1),
        );
      }
    }
    // Interplane struts, cabanes and main gear.
    function strut(a: Vector, b: Vector, r: number) {
      const offset = ([x, y, z]: Vector): Vector => [x + r, y + r * sign, z];
      const side = ([x, y, z]: Vector): Vector => [x - r, y + r * sign, z];
      face(charcoal, a, b, offset(b), offset(a));
      face("#4b4134", a, b, side(b), side(a));
    }
    for (const x of [-0.31, 0.75]) {
      strut([x, sign * 2.85, -0.39], [x + 0.54, sign * 2.85, 1.23], 0.07);
      strut([x, sign * 0.34, 0.29], [x + 0.47, sign * 0.71, 1.15], 0.055);
    }
    strut([1.5, sign * 0.25, -0.4], [0.92, sign * 0.9, -1.23], 0.1);
    strut([-0.15, sign * 0.22, -0.4], [0.92, sign * 0.9, -1.23], 0.09);
    const wheel = (depth: number, radius: number) =>
      Array.from(
        { length: 12 },
        (_, i): Vector => [
          0.92 + Math.cos((i * Math.PI) / 6) * radius,
          sign * depth,
          -1.23 + Math.sin((i * Math.PI) / 6) * radius,
        ],
      );
    const inner = wheel(0.82, 0.35),
      outer = wheel(1.02, 0.35);
    face("#161d24", ...inner);
    join(inner, outer, "#22282c");
    face(charcoal, ...outer);
    face(ivory, ...wheel(1.04, 0.18));
    face(red, ...wheel(1.05, 0.07));
    face(
      scarlet,
      [-2.8, 0, 0.16],
      [-3.13, sign * 1.46, 0.16],
      [-3.52, sign * 1.85, 0.16],
      [-3.98, sign * 1.6, 0.16],
      [-4.02, 0, 0.16],
    );
    face(
      ivory,
      [-3.15, sign * 1.47, 0.18],
      [-3.35, sign * 1.67, 0.18],
      [-4, sign * 1.46, 0.18],
      [-4, sign * 1.19, 0.18],
    );
  }
  face(red, [-2.65, 0, 0.23], [-3.52, 0, 1.28], [-3.94, 0, 1.21], [-4.03, 0, 0.18]);
  face(gold, [-3.31, 0, 1.04], [-3.52, 0, 1.28], [-3.94, 0, 1.21], [-3.96, 0, 1.01]);
  face(ivory, [-3.1, 0, 0.8], [-3.31, 0, 1.04], [-3.96, 0, 1.01], [-3.97, 0, 0.77]);
  // Leather cockpit rim, pilot and a trailing silk scarf.
  const oval = (x: number, z: number, r: number) =>
    Array.from(
      { length: 10 },
      (_, i): Vector => [
        x + r * 1.16 * Math.cos((i * Math.PI) / 5),
        r * Math.sin((i * Math.PI) / 5),
        z,
      ],
    );
  face("#623424", ...oval(-0.95, 0.53, 0.41));
  face("#252427", ...oval(-0.95, 0.57, 0.33));
  const shoulders = oval(-1.04, 0.61, 0.24),
    collar = oval(-1.02, 0.74, 0.16);
  join(shoulders, collar, "#704024");
  const visor = oval(-0.97, 0.84, 0.19),
    cap = oval(-1, 0.94, 0.15);
  join(collar, visor, "#eeae70");
  join(visor, cap, "#392728");
  face("#73452b", ...cap);
  for (const s of [-1, 1]) {
    face(
      "#96d2db",
      [-0.74, s * 0.015, 0.78],
      [-0.83, s * 0.15, 0.78],
      [-0.83, s * 0.15, 0.87],
      [-0.74, s * 0.015, 0.87],
    );
  }
  face(
    "#bce7e6",
    [-0.65, -0.22, 0.52],
    [-0.65, 0.22, 0.52],
    [-0.6, 0.18, 0.83],
    [-0.6, -0.18, 0.83],
  );
  face(
    gold,
    [-1.1, -0.12, 0.7],
    [-1.52, -0.19, 0.74],
    [-2.24, -0.06, 0.64],
    [-1.54, 0.04, 0.9],
    [-1.1, 0.1, 0.72],
  );
  // The propeller is a translucent swept disc, with warm tips and a brass boss.
  const blade = (x: number, r: number, i: number): Vector => [
    x,
    r * Math.sin((i * Math.PI) / 16),
    r * Math.cos((i * Math.PI) / 16),
  ];
  face("#ffeedc57", ...Array.from({ length: 32 }, (_, i) => blade(3.13, 1.1, i)));
  for (const start of [2, 18]) {
    face(
      "#fff2c3b0",
      ...[0, 1, 2, 3, 4].map((i) => blade(3.13, 1.11, start + i)),
      ...[4, 3, 2, 1, 0].map((i) => blade(3.13, 1.03, start + i)),
    );
  }
  for (let i = 0; i < 8; i++)
    face(
      i < 2 || i >= 6 ? gold : "#e67927",
      blade(3.05, 0.24, 4 * i),
      blade(3.05, 0.24, 4 * i + 4),
      [3.37, 0, 0],
    );
  return model;
}

const size = 48;
const tilt = (38 * Math.PI) / 180;
function axis(east: number, north: number): Vector {
  const [x, y] = groundPixels(east, north);
  return [x, y, y / (3.8 * Math.tan(tilt))];
}
const camera: Vector[] = [axis(1, 0), axis(0, 1), [0, -3.8 * Math.cos(tilt), Math.sin(tilt)]];
// The shadow is the projection onto the ground along the baked sun, not
// a second copy of the aeroplane seen through the tilted map camera.
const [sx, sy] = shadowReach(1);
const sunlight: Vector[] = [camera[0], camera[1], [sx, sy, 0]];
function silhouette(): Aircraft {
  const model: Aircraft = { name: "Schatten", vertices: [], faces: [] };
  const add = (...points: Vector[]) => {
    const i = model.vertices.length;
    model.vertices.push(...points);
    model.faces.push(["#1a2830", points.map((_, j) => i + j)]);
  };
  add([-4, 0, 0.2], [-1, -0.5, 0], [3, -0.5, 0], [3, 0.5, 0], [-1, 0.5, 0]);
  add([-3.9, -1.7, 0.16], [-3.1, -1.45, 0.16], [-3.1, 1.45, 0.16], [-3.9, 1.7, 0.16]);
  add([-4, 0, 0.2], [-3.9, 0, 1.2], [-3.5, 0, 1.28], [-2.65, 0, 0.2]);
  for (const [x, y, z] of [
    [1.45, 4.85, 1.18],
    [0.92, 4.55, -0.45],
  ]) {
    add(
      [x, -y + 0.3, z],
      [x - 0.35, -y, z],
      [x - 1.42, -y, z],
      [x - 1.55, 0, z],
      [x - 1.42, y, z],
      [x - 0.35, y, z],
      [x, y - 0.3, z],
    );
  }
  return model;
}

export function biplane(pane: HTMLElement): StreetScene {
  const plane = aircraftCanvas(pane, "sightseeing-plane", size);
  const shadow = aircraftCanvas(pane, "sightseeing-shadow", size);
  bindActor(plane.canvas, { id: "rundflug" });
  const drawPlane = aircraftPainter(plane.canvas, plane.ctx, touringPlane(), camera, size);
  const drawShadow = aircraftPainter(shadow.canvas, shadow.ctx, silhouette(), sunlight, size);
  let pose = "",
    shadePose = "";
  function release(canvas: HTMLCanvasElement) {
    if (canvas.hidden) return;
    canvas.hidden = true;
    canvas.width = canvas.height = 1;
  }
  function hide() {
    release(plane.canvas);
    release(shadow.canvas);
    pose = shadePose = "";
  }
  function place(canvas: HTMLCanvasElement, x: number, y: number, view: View) {
    const l = x - size / 2,
      t = y - size / 2;
    if (l > view.right || t > view.bottom || l + size < view.left || t + size < view.top) {
      release(canvas);
      return false;
    }
    if (canvas.hidden) canvas.hidden = false;
    canvas.style.transform = `translate3d(${l}px,${t}px,0)`;
    return true;
  }
  function paint(seconds: number, view: View) {
    const [x, y] = sightseeingPoint(seconds);
    const visible = place(plane.canvas, x, y, view);
    const casts = place(shadow.canvas, x + flightShadow.x, y + flightShadow.y, view);
    if (!visible) pose = "";
    if (!casts) shadePose = "";
    if (!visible && !casts) return;
    const attitude = sightseeingAttitude(seconds);
    const density = Math.min(16, Math.max(2, Math.ceil(view.density ?? 1)));
    // Translation stays continuous. At a 4.9 m wingtip one degree is
    // 0.33 native pixels, so use finer angular steps in the close view.
    const steps = density <= 3 ? 1 : density <= 8 ? 2 : 4;
    const degrees = (rad: number) => Math.round(((rad * 180) / Math.PI) * steps) / steps;
    const heading = degrees(attitude.heading),
      bank = degrees(attitude.bank);
    const key = `${heading}/${bank}/${density}`;
    if (visible && pose !== key) {
      drawPlane(heading, 0, bank, density);
      pose = key;
    }
    if (casts) {
      const h = Math.round(heading),
        b = Math.round(bank);
      const shade = `${h}/${b}`;
      if (shade !== shadePose) {
        drawShadow(h, 0, b, 2);
        shadePose = shade;
      }
    }
  }
  return Object.assign(paint, { hide });
}
