import { moveDistance, trafficPose, visit, worksPose } from "./fibre-timeline";

type Paint = CanvasRenderingContext2D;
type Point = [number, number];
const tau = 2 * Math.PI;
const ink = "#313b40",
  steel = "#637074",
  white = "#fff5db",
  orange = "#fa671e",
  gold = "#e9a324",
  sun = "#ffcd47",
  skin = "#edb281";

// Metres along the Löhleweg and towards the house. Ground slope fitted
// to the town DGM along the 38 m strip, including the raised verge.
export function ground(x: number, y: number): Point {
  return [3514.585 + 3.277 * x + 1.924 * y, 1430.745 + 1.15 * x - 2.13 * y];
}
function shape(c: Paint, fill: string, ...p: Point[]) {
  c.beginPath();
  for (const [x, y] of p) c.lineTo(x, y);
  c.closePath();
  c.fillStyle = fill;
  c.fill();
}
function line(c: Paint, color: string, w: number, ...points: Point[]) {
  c.beginPath();
  for (const [x, y] of points) c.lineTo(x, y);
  c.lineWidth = w;
  c.strokeStyle = color;
  c.stroke();
}
function oval(c: Paint, fill: string, x: number, y: number, w: number, h = w, angle = 0) {
  c.fillStyle = fill;
  c.beginPath();
  c.ellipse(x, y, w, h, angle, 0, tau);
  c.fill();
}
// Screen-aligned miniatures use projected upright metres.
function at(c: Paint, x: number, y: number, draw: () => void) {
  c.save();
  c.translate(...ground(x, y));
  c.scale(3, 3);
  draw();
  c.restore();
}
function shade(c: Paint, x: number, y: number, length: number, width: number, h: number) {
  c.save();
  c.translate(...ground(x, y));
  c.transform(3.277, 1.15, 1.924, -2.13, 0.66 * h, -0.64 * h);
  oval(c, "#302b2636", 0, 0, length / 2, width / 2);
  c.restore();
}
function block(
  c: Paint,
  x: number,
  y: number,
  z: number,
  w: number,
  d: number,
  h: number,
  front: string,
  top: string,
  side: string,
) {
  const [u, v] = ground(x, y);
  c.save();
  c.translate(u, v - 3 * z);
  const a: Point = [0, 0],
    b: Point = [3.277 * w, 1.15 * w],
    f: Point = [1.924 * d, -2.13 * d];
  const up = ([x, y]: Point): Point => [x, y - 3 * h];
  shape(c, side, a, f, up(f), up(a));
  shape(c, front, a, b, up(b), up(a));
  shape(c, top, up(a), up(b), up([b[0] + f[0], b[1] + f[1]]), up(f));
  c.restore();
}

function barrier(c: Paint, x: number, y: number) {
  shade(c, x, y, 2.1, 0.5, 0.9);
  for (const dx of [-0.84, 0.84]) {
    block(c, x + dx - 0.1, y - 0.21, 0, 0.2, 0.42, 0.09, ink, steel, ink);
    block(c, x + dx - 0.04, y, 0, 0.08, 0.08, 1.05, steel, white, ink);
  }
  block(c, x - 1, y - 0.02, 0.53, 2, 0.1, 0.36, white, "#fffdf2", "#cbbeaa");
  for (let i = 0; i < 4; i++)
    block(c, x - 0.95 + i * 0.5, y - 0.03, 0.53, 0.26, 0.1, 0.36, "#cf392c", "#f86548", "#aa2b22");
  at(c, x, y, () => {
    for (const dx of [-0.92, 0.92]) oval(c, gold, dx, -1.12 + 0.35 * dx, 0.09, 0.13);
  });
}

function wheel(c: Paint, x: number, y: number, r: number) {
  oval(c, ink, x, y, r * 0.9, r, 0.25);
  oval(c, "#adb0a7", x, y, r * 0.55, r * 0.61, 0.25);
  oval(c, steel, x, y, r * 0.25);
}

function van(c: Paint) {
  shade(c, -8, 1.43, 5.9, 2.6, 2.2);
  block(c, -10.3, 0.52, 0.25, 4.4, 1.84, 0.91, "#dbd8cb", "#f4efe1", "#b2b1ab");
  block(c, -10.02, 0.52, 1.13, 4.14, 1.84, 1.1, "#e8e4d8", "#fffcef", "#bebbb0");
  block(c, -10.04, 0.5, 1.23, 1.04, 1.86, 0.8, "#4c6874", "#8fa4a7", "#374e57");
  block(c, -10.29, 0.49, 0.79, 4.36, 0.06, 0.19, orange, "#ffaf56", "#ae4523");
  block(c, -10.36, 0.45, 0.28, 4.5, 0.1, 0.15, ink, steel, ink);
  for (const x of [-9.55, -6.69]) at(c, x, 0.47, () => wheel(c, 0, -0.31, 0.34));
  // Open rear doors, tool chest and a ladder on the roof rack.
  for (const y of [0.51, 2.29]) block(c, -5.91, y, 0.36, 0.83, 0.09, 1.87, "#e2dfd3", white, steel);
  for (const y of [1.1, 1.69]) block(c, -9.6, y, 2.28, 3.38, 0.074, 0.1, steel, "#bec8c4", ink);
  for (let i = 0; i < 10; i++)
    block(c, -9.52 + i * 0.34, 1.11, 2.28, 0.074, 0.58, 0.08, steel, "#bec8c4", ink);
  block(c, -5.67, 1, 0.05, 0.69, 0.52, 0.38, "#a43424", "#ec6141", "#862519");
  block(c, -5.68, 0.99, 0.31, 0.71, 0.54, 0.055, ink, steel, ink);
}

function reel(c: Paint, x: number, y: number) {
  shade(c, x, y, 1.65, 1.63, 1.42);
  at(c, x, y, () => {
    for (let i = 0; i <= 12; i++) {
      const rim = i === 0 || i === 12;
      const u = 0.4 - i / 15,
        v = -1.18 + i * 0.068;
      oval(c, rim ? "#8e5c36" : "#b84415", u, v, rim ? 0.74 : 0.63, rim ? 0.81 : 0.69, 0.5);
      oval(
        c,
        rim ? "#dda760" : "#ff7626",
        u - 0.02,
        v + 0.035,
        rim ? 0.7 : 0.6,
        rim ? 0.76 : 0.64,
        0.5,
      );
    }
    oval(c, "#ae7646", -0.42, -0.33, 0.39, 0.45, 0.5);
    oval(c, ink, -0.42, -0.33, 0.16, 0.19);
    for (let i = 0; i < 6; i++)
      oval(
        c,
        "#784b30",
        -0.42 + 0.51 * Math.cos((tau * i) / 6),
        -0.33 + 0.55 * Math.sin((tau * i) / 6),
        0.037,
      );
  });
}

export function paintSite(c: Paint) {
  // Low garden boundary with an opening towards the work.
  for (let i = 0; i < 8; i++) {
    const x = -9.2 + i * 0.55;
    shade(c, x, 5, 0.9, 0.98, 0.85);
    block(
      c,
      x,
      4.63,
      0,
      0.57,
      0.72,
      0.79 + 0.06 * Math.sin(i * 4),
      "#6b883f",
      i % 3 ? "#94ab54" : "#a1b85e",
      "#526e39",
    );
  }
  for (let i = 0; i < 4; i++) {
    const x = 3.2 + i * 0.7;
    block(c, x, 2.97, 0, 0.09, 0.1, 0.87, "#94694a", "#e0b988", "#795236");
  }
  for (const z of [0.28, 0.65])
    block(c, 3.2, 3, z, 2.21, 0.07, 0.095, "#b28358", "#dfbb8c", "#96704a");
  van(c);
  // Broken asphalt, gravel and a cut with exposed walls.
  const cut = (a: number, b: number, y: number, w: number, color: string) =>
    shape(c, color, ground(a, y), ground(b, y), ground(b, y + w), ground(a, y + w));
  cut(-4.84, 3.5, 0.63, 1.5, "#938275");
  cut(-4.66, 3.3, 0.83, 1.09, "#5a4135");
  cut(-4.64, 3.28, 0.84, 0.64, "#372e2d");
  for (let i = 0; i < 65; i++) {
    const x = -4.85 + ((i * 3.71) % 8.28),
      y = i % 2 ? 0.62 : 2.08;
    at(c, x, y, () => oval(c, i % 3 ? "#867260" : "#aea18e", 0, 0, 0.04 + (i % 5) * 0.021, 0.067));
  }
  for (let i = 0; i < 3; i++) {
    const y = 0.97 + 0.18 * i;
    line(
      c,
      i === 1 ? "#eeaf39" : orange,
      0.38,
      ground(-4.55, y),
      ground(-2.2, y),
      ground(-1.6, y + 0.08),
    );
  }
  for (let i = 0; i < 5; i++) {
    const x = 5.53 + i * 0.093,
      y = 1.92 + 0.22 * Math.cos(i * 4);
    shade(c, x, y, 1.6, 1.2, 0.7);
    at(c, x, y, () => {
      c.scale(0.66, 1);
      const h = 0.68 + 0.22 * Math.sin(i * 2);
      shape(c, "#946141", [-0.79, 0], [-0.2, -h], [0.29, -h + 0.09], [0.78, 0.14], [0.05, 0.48]);
      shape(c, "#bd8a56", [-0.79, 0], [-0.2, -h], [0.04, -0.2], [0.05, 0.48]);
      shape(c, "#d1a26d", [-0.2, -h], [0.29, -h + 0.09], [0.43, -0.26], [0.04, -0.2]);
    });
  }
  reel(c, 6.65, 1.53);
  line(
    c,
    orange,
    0.39,
    ground(6.72, 1.14),
    ground(6.74, 0.55),
    ground(6.7, 0.26),
    ground(5.3, 0.38),
  );
  for (const x of [-8.26, -4.75, 6.05]) barrier(c, x, 0.12);
  for (const x of [-10.62, -6.69, -2.84, -0.9, 1, 2.95]) {
    shade(c, x, 0.04, 0.45, 0.42, 0.52);
    at(c, x, 0.04, () => {
      oval(c, ink, 0, 0, 0.26, 0.14);
      shape(c, orange, [-0.17, 0], [0, -0.6], [0.17, 0]);
      shape(c, white, [-0.107, -0.19], [-0.071, -0.33], [0.071, -0.33], [0.107, -0.19]);
    });
  }
}

type Neighbour = {
  shirt: string;
  hair: string;
  hat?: string;
  step?: number;
  sit?: number;
  lean?: number;
  left?: Point;
  right?: Point;
  vest?: boolean;
  look?: number;
};

function person(
  c: Paint,
  { shirt, hair, hat, step = 0, sit = 0, lean = 0, left, right, vest, look = 1 }: Neighbour,
) {
  const hip = -0.83 + sit * 0.32 - Math.abs(step) * 0.04;
  const neck = hip - 0.54;
  for (const side of [-1, 1]) {
    const foot = side * (0.14 + step * 0.18);
    const knee = side * (0.13 + step * 0.1);
    const shoe = -0.06 - Math.max(0, side * step) * 0.13;
    line(
      c,
      side < 0 ? "#334352" : "#435567",
      0.17,
      [0.115 * side, hip],
      [knee, hip * 0.52 - 0.13 * sit],
      [foot, shoe],
    );
    line(c, ink, 0.14, [foot, shoe], [foot + 0.085 * look, shoe]);
  }
  line(c, shirt, 0.43, [0, hip], [lean, neck + 0.12]);
  if (vest)
    for (const y of [0.04, 0.21])
      line(c, white, 0.056, [lean * 0.4 - 0.2, hip - y], [lean * 0.4 + 0.2, hip - y]);
  for (const side of [-1, 1]) {
    const hand = (side < 0 ? left : right) ?? [lean + side * (0.32 - step * 0.12), hip + 0.04];
    const shoulder = lean + 0.18 * side;
    line(
      c,
      shirt,
      0.137,
      [shoulder, neck + 0.09],
      [(shoulder + hand[0]) / 2 + 0.056 * side, (neck + hand[1]) / 2 + 0.11],
      hand,
    );
    oval(c, skin, ...hand, 0.085);
  }
  const face = neck - 0.18;
  oval(c, skin, lean, face, 0.214, 0.24);
  oval(c, hair, lean - look * 0.05, face - 0.1, 0.222, 0.17);
  oval(c, skin, lean + 0.197 * look, face + 0.03, 0.062, 0.047);
  oval(c, ink, lean + 0.137 * look, face, 0.022, 0.03);
  if (hat) {
    oval(c, hat, lean, face - 0.16, 0.25, 0.16);
    line(c, hat, 0.065, [lean - 0.25, face - 0.1], [lean + 0.25, face - 0.1]);
    oval(c, "#ffffff76", lean - 0.08, face - 0.24, 0.08, 0.037);
  }
}

function chair(c: Paint, lift: number, color: string) {
  c.save();
  c.translate(-lift * 0.57, -lift * 0.46);
  const spread = 0.34 - lift * 0.22;
  for (const side of [-1, 1])
    line(c, ink, 0.048, [side * spread, 0], [-side * spread, -0.54], [-side * 0.32, -0.96]);
  line(c, color, 0.12, [-0.3, -0.48], [0.3, -0.48]);
  shape(c, color, [-0.43, -1.13], [0.43, -1.13], [0.4, -0.54], [-0.4, -0.54]);
  c.restore();
}

function parasol(c: Paint, open: number) {
  line(c, steel, 0.055, [0, 0], [0, -2.36]);
  for (let i = 0; i < 10; i++) {
    const edge = (a: number): Point => [
      (0.12 + open * 1.25) * Math.cos(a),
      -1.21 + open * (-0.85 + 0.71 * Math.sin(a)),
    ];
    shape(
      c,
      i % 2 ? "#ffedc7" : "#d94c3e",
      [0, -2.56],
      edge((i * tau) / 10),
      edge(((i + 1) * tau) / 10),
    );
  }
  oval(c, "#c69860", 0, -2.57, 0.078);
}

function neighbours(c: Paint, t: number, shift: number) {
  const pointing = visit(t, 20, 22, 25, 26) + visit(t, 51, 53, 57, 58);
  // Walk down from the house, then carry the entire row along the apron.
  const seating = visit(t, 12, 15, 41, 43) + visit(t, 50, 52, 66, 68);
  const arrival = visit(t, 3, 12, 76, 85);
  const x = -1.75 + shift + (1 - arrival) * 2.03,
    y = 6.04 + 4.4 * (1 - arrival);
  const carry = 1 - seating;
  const movingRow = shift > 0 && shift < moveDistance;
  const walking = (arrival > 0 && arrival < 1) || movingRow;
  // Two neighbours carry the parasol and the table from behind.
  for (const [i, colour] of ["#b96c2d", "#655788"].entries()) {
    const px = x - 0.95 + i * 2.35,
      py = y + 1.4;
    shade(c, px, py, 0.81, 0.7, 1.58);
    at(c, px, py, () =>
      person(c, {
        shirt: colour,
        hair: i ? "#ddd4c7" : "#553929",
        step: walking ? carry * Math.sin(t * tau + i) : 0,
        left: [-0.36, -0.9],
        right: [0.35 + pointing * 0.32, -0.8 - pointing * 0.72],
      }),
    );
  }
  const open = visit(t, 13, 16, 40, 43) + visit(t, 50, 53, 65, 68);
  shade(c, x - 0.35, y + 1.92, 1 + open * 2, 1 + open * 2, 2);
  at(c, x - 0.35, y + 1.92, () => parasol(c, open));
  shade(c, x + 1.07, y, 0.99, 0.92, 0.75);
  at(c, x + 1.07, y, () => {
    c.translate(0, -carry * 0.36);
    for (const side of [-1, 1]) line(c, ink, 0.05, [0.32 * side, 0], [-0.32 * side, -0.69]);
    oval(c, "#885336", 0, -0.7, 0.56, 0.27);
    oval(c, "#d1a26d", 0, -0.77, 0.56, 0.27);
    line(c, "#276a70", 0.19, [0.08, -0.83], [0.08, -1.16]);
    oval(c, ink, 0.08, -1.18, 0.1, 0.047);
    for (const dx of [-0.25, 0.31]) {
      line(c, white, 0.159, [dx, -0.81], [dx, -0.92]);
      oval(c, "#68402d", dx, -0.93, 0.077, 0.035);
    }
  });
  for (const [i, shirt] of ["#346991", "#bc4745"].entries()) {
    const px = x + i * 2.18;
    shade(c, px, y, 0.83, 0.68, 1.5);
    at(c, px, y, () => {
      chair(c, carry, i ? "#207563" : "#bd4832");
      const sip = visit(t, 15, 17, 18, 19) + visit(t, 57, 59, 61, 63);
      const hand: Point = [0.28 - sip * 0.16, -0.95 - sip * 0.18];
      person(c, {
        shirt,
        hair: i ? "#693d27" : "#ede2c9",
        look: i ? -1 : 1,
        sit: seating,
        step: walking ? carry * Math.sin(t * 7 + i) : 0,
        left: i ? [-0.32 - 0.46 * pointing, -0.66 - 0.62 * pointing] : undefined,
        right: i ? undefined : hand,
      });
      if (!i) {
        oval(c, white, hand[0] + 0.06, hand[1] - 0.06, 0.108, 0.115);
        oval(c, "#563425", hand[0] + 0.06, hand[1] - 0.14, 0.094, 0.04);
      }
    });
  }
  const host = visit(t, 9, 16, 64, 71);
  const hx = 2.16 + shift + (1 - host) * 1.71,
    hy = 5.65 + (1 - host) * 5.1;
  shade(c, hx, hy, 0.8, 0.75, 1.5);
  at(c, hx, hy, () => {
    person(c, {
      shirt: "#67844a",
      hair: "#57352b",
      step: movingRow || (host > 0 && host < 1) ? Math.sin(7 * t) : 0,
      left: [-0.34, -1.02],
      right: [0.35 + pointing * 0.48, -0.77 - pointing * 0.72],
    });
    oval(c, "#eab670", -0.44, -1.08, 0.46, 0.12);
    for (const u of [-0.64, -0.32]) oval(c, white, u, -1.19, 0.11, 0.14);
  });
}

function cyclist(c: Paint, t: number) {
  const ride = visit(t, 0, 10, 69, 79);
  const x = -8.14 + 2.8 * ride,
    y = 8.35 - 1.22 * ride;
  shade(c, x, y, 2, 0.75, 1.55);
  at(c, x, y, () => {
    c.scale(t < 67 || t > 83 ? -1 : 1, 1);
    for (const a of [-0.69, 0.69]) {
      oval(c, ink, a, -0.31 + a * 0.35, 0.357, 0.374);
      oval(c, "#cbcab9", a, -0.31 + a * 0.35, 0.306, 0.32);
      line(
        c,
        "#39777c",
        0.06,
        [a, -0.31 + a * 0.35],
        [0, -0.31],
        [-0.12, -0.91],
        [a, -0.31 + a * 0.35],
      );
    }
    line(c, ink, 0.058, [-0.69, -0.55], [-0.53, -1.23], [-0.4, -1.19]);
    const pedal = Math.sin(ride * 23) * 0.12;
    line(c, "#3d4558", 0.15, [0.1, -0.9], [-0.23, -0.64], [0.03, -0.33 + pedal]);
    line(c, "#83518b", 0.34, [0.08, -0.95], [-0.1, -1.29]);
    line(c, "#83518b", 0.128, [-0.1, -1.28], [-0.31, -1.08], [-0.5, -1.19]);
    oval(c, skin, -0.17, -1.55, 0.19, 0.23);
    oval(c, "#eed169", -0.16, -1.72, 0.24, 0.14);
  });
}

function gardener(c: Paint, t: number) {
  const { spade, strike, pipe } = worksPose(t);
  const walk = visit(t, 8, 11, 14, 18) + visit(t, 62, 66, 67, 70);
  const follow = visit(t, 44, 52, 56, 61);
  const x = -4.33 - walk * 1.76 + spade * 0.35 + follow * 3.1,
    y = 4.16 + walk * 0.04;
  const wave = visit(t, 1, 2, 7, 8) + visit(t, 22, 23, 37, 39) + visit(t, 51, 52, 57, 58);
  const arms = visit(t, 38, 40, 49, 51);
  // A second duct, in the grass, separate from the open cut.
  if (pipe > 0)
    at(c, -3.1, 3.68, () => {
      c.scale(pipe, pipe);
      oval(c, "#614736", 0, 0, 1.22, 0.5, 0.28);
      oval(c, "#392b23", 0, -0.06, 1.05, 0.36, 0.28);
      for (const v of [-0.08, 0.13]) {
        line(c, "#bc4516", 0.18, [-0.86, v - 0.22], [0.55, 0.18 + v], [0.86, 0.04 + v]);
        line(c, "#ff8b29", 0.105, [-0.86, v - 0.25], [0.52, 0.12 + v], [0.85, v]);
        oval(c, ink, -0.86, v - 0.21, 0.086, 0.102);
      }
    });
  shade(c, x, y, 0.85, 0.67, 1.6);
  at(c, x, y, () => {
    const grip: Point = [0.51 + strike * 0.12, -1.19 + 0.57 * strike];
    const handle = t >= 11 && t < 66;
    const dx = 0.31 + 0.56 * wave + 0.15 * Math.sin(t * 7) * wave;
    person(c, {
      shirt: "#32796c",
      hair: "#f5f0d7",
      step: (walk > 0 && walk < 1) || (follow > 0 && follow < 1) ? Math.sin(6 * t) : 0,
      lean: strike * 0.28,
      look: walk > 0.1 ? -1 : 1 - 0.95 * follow * (1 + Math.sin(t * 5)),
      left: arms ? [0.26, -1.04] : [-0.31 - wave * 0.44, -0.82 - wave * 0.62],
      right: arms
        ? [-0.25, -1]
        : handle
          ? grip
          : [dx, -0.85 - wave * (0.48 + 0.23 * Math.sin(t * 6))],
    });
    if (handle) {
      c.translate(grip[0], grip[1] + 0.45 * arms);
      c.rotate(-0.53 * (1 - strike) * (1 - arms) - 0.16);
      line(c, "#82522f", 0.069, [0, -0.36], [0, 0.66]);
      line(c, ink, 0.078, [-0.119, -0.36], [0.119, -0.36]);
      shape(c, steel, [-0.16, 0.52], [0.16, 0.52], [0.14, 0.79], [0, 0.86], [-0.14, 0.79]);
    }
  });
}

function excavator(c: Paint, t: number) {
  const { tracks: x, dig: cycle, driver, plan, turn } = worksPose(t);
  const rest = visit(t, 17, 19, 39, 41);
  const dig = cycle * (1 - rest);
  const moving = (t > 41 && t < 48) || (t > 78 && t < 86);
  if (driver >= 0.3) {
    const px = -0.28 - driver * 2.98,
      py = 1.1 + driver * 4.32;
    shade(c, px, py, 0.85, 0.65, 1.7);
    at(c, px, py, () => {
      c.translate(0, -1.18 * (1 - driver));
      person(c, {
        shirt: orange,
        hair: ink,
        hat: sun,
        vest: true,
        look: -1,
        step: driver < 1 ? Math.sin(t * 7) : 0,
        left: [-0.4, -1],
        right: [0.43, -1],
      });
      if (plan) {
        c.translate(0, -0.87);
        c.rotate(turn - 0.14);
        c.scale(plan, plan);
        shape(c, white, [-0.55, -0.4], [0.56, -0.4], [0.56, 0.4], [-0.55, 0.4]);
        line(
          c,
          "#6299b5",
          0.05,
          [-0.43, -0.29],
          [-0.43, 0.2],
          [0.13, 0.2],
          [0.13, -0.25],
          [0.43, -0.25],
        );
        line(c, orange, 0.07, [-0.52, -0.11], [0.44, -0.11]);
        shape(c, "#b73720", [0.24, 0.31], [0.45, 0.31], [0.34, 0.04]);
      }
    });
  }
  shade(c, x, 1.35, 3.3, 1.94, 1.93);
  at(c, x, 1.35, () => {
    // Far track, counterweight and cab glazing.
    line(c, ink, 0.53, [-0.73, -1.22], [1.56, -0.39]);
    line(c, steel, 0.43, [-0.94, -0.83], [1.28, -0.04]);
    shape(c, "#b56b18", [-1.28, -1.14], [1.34, -0.29], [1.34, -1.13], [-1.28, -2.06]);
    shape(c, sun, [-1.28, -2.06], [-0.39, -2.64], [2.03, -1.74], [1.34, -1.13]);
    shape(c, gold, [1.34, -0.29], [2.03, -0.87], [2.03, -1.74], [1.34, -1.13]);
    for (let i = 0; i < 4; i++)
      line(
        c,
        "#61451e",
        0.068,
        [0.48 + i * 0.16, -1.3 + i * 0.06],
        [0.48 + i * 0.16, -0.88 + i * 0.06],
      );
    line(c, ink, 0.61, [-1.46, -0.69], [0.85, 0.13]);
    for (let i = 0; i < 5; i++)
      oval(c, "#525b59", -1.45 + i * 0.57, -0.69 + i * 0.204, 0.201, 0.21);
    for (let i = 0; i < 12; i++) {
      const u = -1.49 + (i * 0.21 + (moving ? x % 0.21 : 0));
      line(c, "#787f77", 0.05, [u, u * 0.36 + 0.09], [u + 0.1, u * 0.36 + 0.13]);
    }
    shape(c, "#2f4249", [-1.02, -1.75], [-0.86, -3.48], [0.53, -3.02], [0.53, -1.23]);
    shape(c, "#71989a", [-0.89, -1.89], [-0.74, -3.29], [0.36, -2.92], [0.36, -1.42]);
    shape(c, "#476267", [0.53, -3.02], [1.17, -3.58], [1.19, -1.86], [0.53, -1.23]);
    line(c, "#bdd8cb", 0.052, [-0.6, -3.12], [-0.75, -2.49]);
    shape(c, sun, [-1, -3.45], [-0.29, -4.01], [1.29, -3.47], [0.53, -2.89]);
    line(c, gold, 0.12, [-1, -3.45], [0.53, -2.89]);
    oval(c, orange, 0.39, -3.84, 0.12, 0.17);
    if (driver < 0.3) {
      oval(c, orange, -0.19, -2, 0.29, 0.39);
      oval(c, skin, -0.28, -2.58, 0.207, 0.22);
      oval(c, sun, -0.3, -2.73, 0.26, 0.13);
      line(c, orange, 0.139, [-0.28, -2.14], [-0.71, -2.04]);
    }
    // Hydraulic boom and stick pivot independently around their pins.
    const pin: Point = [-1.03, -1.49],
      elbow: Point = [-2.37 - 0.58 * dig + rest * 0.49, -4.08 + dig * 1.21 + rest * 1.73];
    const bucket: Point = [-3.98 + 0.45 * dig, -2.56 + dig * 1.21 + rest * 0.97];
    for (const [a, b] of [
      [pin, elbow],
      [elbow, bucket],
    ]) {
      line(c, "#a66417", 0.38, a, b);
      line(c, sun, 0.265, a, b);
      line(c, ink, 0.071, [a[0] + 0.14, a[1] - 0.14], [b[0] + 0.14, b[1] - 0.14]);
      oval(c, ink, ...a, 0.113);
      oval(c, steel, ...a, 0.066);
    }
    c.translate(...bucket);
    c.rotate(-dig * 0.84);
    shape(
      c,
      ink,
      [-0.09, -0.14],
      [-0.54, -0.05],
      [-0.72, 0.37],
      [-0.4, 0.74],
      [0.51, 0.71],
      [0.08, 0.27],
    );
    shape(
      c,
      steel,
      [-0.09, -0.14],
      [-0.39, 0],
      [-0.45, 0.38],
      [-0.14, 0.62],
      [0.51, 0.71],
      [0.08, 0.27],
    );
    if (dig < 0.8) oval(c, "#8c5a35", 0.32, 0.37, 0.31 * (1 - dig), 0.21 * (1 - dig));
  });
}

function traffic(c: Paint, t: number) {
  const { x, y, angle, east, green } = trafficPose(t);
  for (const end of [-1, 1]) {
    const sx = end < 0 ? -11.6 : 7.62;
    at(c, sx, 0.53, () => {
      line(c, steel, 0.11, [0, 0], [0, -1.84]);
      oval(c, ink, 0, 0, 0.33, 0.15);
      line(c, ink, 0.44, [0, -1.65], [0, -2.16]);
      const go = green && (east ? end < 0 : end > 0);
      oval(c, go ? "#684439" : "#ff4430", 0, -2.15, 0.151);
      oval(c, go ? "#4dff86" : "#3f5747", 0, -1.66, 0.151);
    });
  }
  // Project the little estate in its own heading as it turns off the road.
  const a = Math.cos(angle),
    b = Math.sin(angle);
  function corner(u: number, v: number, h: number): Point {
    const [px, py] = ground(x + a * u - b * v, y + b * u + a * v);
    return [px, py - 3 * h];
  }
  const side = a * 2.13 + b * 1.15 > 0 ? -1 : 1;
  const end = b * 2.13 - a * 1.15 > 0 ? -1 : 1;
  const shell = (
    l: number,
    w: number,
    z: number,
    r: number,
    h: number,
    body: string,
    front: string,
    top: string,
  ) => {
    const p = (u: number, v: number) => corner(l * u, w * v, z);
    const q = (u: number, v: number) => corner(r * u, w * v * 0.92, h);
    shape(c, body, p(-1, side), p(1, side), q(1, side), q(-1, side));
    shape(c, front, p(end, -1), p(end, 1), q(end, 1), q(end, -1));
    shape(c, top, q(-1, -1), q(1, -1), q(1, 1), q(-1, 1));
  };
  oval(
    c,
    "#302b263e",
    ...ground(x, y),
    8.4,
    2.85,
    Math.atan2(1.15 * a - 2.13 * b, 3.277 * a + 1.924 * b),
  );
  shell(2, 0.88, 0.24, 1.96, 0.97, "#437585", "#375e68", "#78a3aa");
  shell(1.55, 0.8, 0.97, 1.06, 1.55, "#374952", "#547079", "#80aab0");
  line(c, "#437585", 0.47, corner(0, 0.8 * side, 0.96), corner(0, 0.73 * side, 1.56));
  for (const k of [-1, 1]) {
    oval(c, end > 0 ? white : "#c64533", ...corner(end * 1.98, k * 0.64, 0.7), 0.53, 0.32);
    const [u, v] = corner(k * 1.3, side * 0.88, 0.31);
    oval(c, ink, u, v, 0.99, 1);
    oval(c, "#bac0b8", u, v, 0.54);
  }
}

export function paintWorks(c: Paint, seconds: number) {
  const { t, crowd } = worksPose(seconds);
  neighbours(c, t, crowd);
  cyclist(c, t);
  gardener(c, t);
  excavator(c, t);
  const lift = 0.5 + 0.5 * Math.sin((t * tau) / 3);
  shade(c, 4.67, 3.86, 0.8, 0.7, 1.6);
  at(c, 4.67, 3.86, () =>
    person(c, {
      shirt: orange,
      hair: ink,
      vest: true,
      hat: white,
      look: -1,
      left: [-0.71, -1.05 - 0.38 * lift],
    }),
  );
  traffic(c, t);
  const walk = visit(t, 3, 33, 45, 75);
  const x = -7.9 + 20.9 * walk;
  const y = -3.14 - 0.45 * Math.sin(Math.PI * walk);
  shade(c, x, y, 0.81, 0.7, 1.62);
  at(c, x, y, () =>
    person(c, {
      shirt: "#a24e35",
      hair: "#5b3928",
      look: t < 40 || t > 84 ? 1 : -1,
      step: walk > 0 && walk < 1 ? Math.sin(t * 7) : 0,
    }),
  );
}
