import { worksPose } from "./fibre-timeline";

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

// Metres from the junction down the residential arm of Herrenstraße.
// The second axis runs across the lane, towards the timber garage.
export function ground(x: number, y: number): Point {
  return [2365.48 + 1.879 * (x - 24) + 3.303 * y, 1272.92 + 2.08 * (x - 24) - 1.18 * y];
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
  c.transform(1.879, 2.08, 3.303, -1.18, 0.66 * h, -0.64 * h);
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
    b: Point = [1.879 * w, 2.08 * w],
    f: Point = [3.303 * d, -1.18 * d];
  const up = ([x, y]: Point): Point => [x, y - 3 * h];
  const far: Point = [b[0] + f[0], b[1] + f[1]];
  shape(c, side, b, far, up(far), up(b));
  shape(c, front, a, b, up(b), up(a));
  shape(c, top, up(a), up(b), up(far), up(f));
  c.restore();
}

function reel(c: Paint, x: number, y: number) {
  shade(c, x, y, 1.65, 1.63, 1.42);
  at(c, x, y, () => {
    c.translate(0, -0.5);
    for (let i = 0; i <= 12; i++) {
      const rim = i === 0 || i === 12;
      const u = 0.59 - i * 0.098,
        v = -1.03 + i * 0.035;
      oval(c, rim ? "#8e5c36" : "#b84415", u, v, rim ? 0.57 : 0.46, rim ? 0.81 : 0.69, 0.5);
      oval(
        c,
        rim ? "#dda760" : "#ff7626",
        u - 0.02,
        v + 0.035,
        rim ? 0.54 : 0.44,
        rim ? 0.76 : 0.64,
        0.5,
      );
    }
    oval(c, "#ae7646", -0.59, -0.61, 0.39, 0.45, 0.5);
    oval(c, ink, -0.59, -0.61, 0.16, 0.19);
    for (let i = 0; i < 6; i++)
      oval(
        c,
        "#784b30",
        -0.59 + 0.4 * Math.cos((tau * i) / 6),
        -0.61 + 0.55 * Math.sin((tau * i) / 6),
        0.037,
      );
  });
}

type Pose = ReturnType<typeof worksPose>;

function asphalt(c: Paint, pose: Pose) {
  const { roller, t, cut } = pose;
  const strip = (a: number, b: number, y: number, w: number, color: string) =>
    shape(c, color, ground(a, y), ground(b, y), ground(b, y + w), ground(a, y + w));
  strip(20.8, 28.6, -0.83, 2.38, "#474845");
  strip(20.88, 28.52, -0.75, 2.22, "#56575a");
  // A darker, smooth band follows the rear drum.
  strip(Math.max(20.9, roller + 0.87), 28.51, -0.62, 1.96, "#383d42");
  for (let i = 0; i < 75; i++) {
    const x = 20.93 + ((i * 3.71) % 7.5);
    const y = i % 3 === 0 ? -0.75 : i % 3 === 1 ? 1.48 : ((i * 0.77) % 1.95) - 0.56;
    oval(c, i % 2 ? "#242b3045" : "#e6dfc72e", ...ground(x, y), 0.17, 0.101);
  }
  if (t < 6) {
    for (let i = 0; i < 4; i++) {
      const drift = (t * 0.62 + i / 4) % 1;
      const [x, y] = ground(roller + 1.23 + 1.62 * drift, i % 2 ? -0.35 : 0.78);
      c.save();
      c.globalAlpha = 0.22 * Math.sin(Math.PI * drift) * Math.min(1, t, 6 - t);
      oval(c, "#fff9e3", x + drift, y - 3.1 * drift, 0.31 + drift * 0.68, 0.36 + drift * 0.76);
      c.restore();
    }
  }
  if (cut) {
    // Replace the broken surface progressively at the front drum, in road coordinates.
    c.save();
    const edge = roller + 1.18;
    c.beginPath();
    for (const [x, y] of [
      [edge, -3],
      [30, -3],
      [30, 4],
      [edge, 4],
    ])
      c.lineTo(...ground(x, y));
    c.closePath();
    c.clip();
    at(c, 25, 0.36, () => {
      c.scale(cut, cut);
      shape(
        c,
        "#141a21",
        [-1, -0.37],
        [-0.33, -0.74],
        [0.14, -0.61],
        [0.6, -0.7],
        [1.01, 0.18],
        [0.42, 0.7],
        [-0.5, 0.55],
      );
      shape(
        c,
        "#8c5a35",
        [-0.86, -0.22],
        [-0.33, -0.52],
        [0.5, -0.49],
        [0.88, 0.17],
        [0.4, 0.57],
        [-0.46, 0.44],
      );
      oval(c, "#412e26", 0, 0.13, 0.59, 0.29, 0.18);
      for (let i = 0; i < 10; i++) {
        const angle = i * 2.4;
        const u = Math.cos(angle) * (1.02 + i * 0.043);
        const v = Math.sin(angle) * 0.81 - (t < 14 ? 2.7 * (1 - cut) * cut : 0);
        shape(c, ink, [u - 0.15, v], [u, v - 0.17], [u + 0.18, v + 0.07], [u - 0.08, v + 0.09]);
        line(c, steel, 0.05, [u - 0.15, v], [u, v - 0.17]);
      }
    });
    c.restore();
  }
  for (const x of [20.4, 28.95])
    for (const y of [-0.98, 1.73]) {
      at(c, x, y, () => {
        oval(c, ink, 0, 0, 0.26, 0.14);
        shape(c, orange, [-0.17, 0], [0, -0.63], [0.17, 0]);
        shape(c, white, [-0.107, -0.19], [-0.071, -0.33], [0.071, -0.33], [0.107, -0.19]);
      });
    }
}

function worker(c: Paint, hat: string, look: number, left: Point, right: Point, bend = 0) {
  const neck = -1.28 + 0.6 * bend,
    lean = 0.44 * bend;
  line(c, orange, 0.43, [0, -0.78], [lean, neck]);
  for (const y of [-0.82, -0.99]) line(c, white, 0.06, [-0.21, y], [0.21, y]);
  const face = neck - 0.29;
  oval(c, skin, lean, face, 0.214, 0.23);
  oval(c, ink, lean - 0.16 * look, face - 0.035, 0.079, 0.14);
  oval(c, skin, lean + 0.19 * look, face + 0.03, 0.061, 0.047);
  oval(c, ink, lean + 0.132 * look, face, 0.027, 0.035);
  oval(c, hat, lean, face - 0.16, 0.25, 0.16);
  line(c, hat, 0.071, [lean - 0.27, face - 0.1], [lean + 0.27, face - 0.1]);
  for (const side of [-1, 1]) {
    const hand = side < 0 ? left : right;
    const shoulder = lean + 0.17 * side;
    line(
      c,
      orange,
      0.146,
      [shoulder, neck],
      [(shoulder + hand[0]) / 2 + 0.12 * side, (neck + hand[1]) / 2 + 0.11],
      hand,
    );
    oval(c, skin, ...hand, 0.102);
  }
}

function sweeper(c: Paint, { clap, drop, bend, pickup }: Pose) {
  shade(c, 22.85, 1.75, 0.95, 0.72, 1.8);
  at(c, 22.85, 1.75, () => {
    for (const s of [-1, 1]) {
      line(c, "#3e5164", 0.185, [s * 0.12, -0.75], [s * 0.16, -0.08]);
      line(c, ink, 0.155, [s * 0.16, -0.08], [s * 0.16 + 0.11, -0.08]);
    }
    const angle = -0.05 + drop * 1.52;
    const reach = 0.98 - 0.42 * bend;
    const grip: Point = [
      (0.49 - 0.19 * drop) * (1 - pickup) + (0.54 + reach * Math.sin(angle)) * pickup,
      (-1.03 + 0.43 * drop) * (1 - pickup) + (-0.05 - reach * Math.cos(angle)) * pickup,
    ];
    worker(c, white, 1 - 2 * clap, [-0.35 - 0.51 * clap, -0.81 - 1.08 * clap], grip, bend);
    // The brush stays on the ground while the handle falls away.
    c.translate(0.54, -0.05);
    c.rotate(angle);
    line(c, "#81542e", 0.114, [0, 0], [0, -1.73]);
    line(c, "#edbe78", 0.052, [0.025, 0], [0.025, -1.71]);
    c.rotate(-angle);
    line(c, "#b77531", 0.18, [-0.32, 0.08], [0.32, -0.08]);
    line(c, "#733e25", 0.1, [-0.33, -0.05], [0.31, -0.21]);
  });
}

function drum(c: Paint, x: number) {
  const [u, v] = ground(x, -0.46);
  const [a, b] = ground(x, 1.18);
  // Cylinder axis follows the road crossfall. Mark the rolling hub.
  line(c, "#4c575c", 2.64, [u, v - 1.35], [a, b - 1.35]);
  line(c, "#a4b0b0", 2.1, [u, v - 1.48], [a, b - 1.48]);
  line(c, "#dbe1d8", 0.47, [u, v - 2.13], [a, b - 2.13]);
  oval(c, ink, u, v - 1.35, 1.04, 1.37, -0.39);
  oval(c, "#899699", u, v - 1.35, 0.85, 1.19, -0.39);
  oval(c, "#bc3e27", u, v - 1.35, 0.53, 0.71, -0.39);
  oval(c, white, u + 0.33 * Math.cos(x / 0.45), v - 1.35 + 0.48 * Math.sin(x / 0.45), 0.105);
}

function roadRoller(c: Paint, { roller: x, clap, wipe, turn, t }: Pose) {
  shade(c, x, 0.36, 3.55, 2.03, 1.2);
  for (const axle of [x - 0.97, x + 0.97]) drum(c, axle);
  block(c, x - 1.3, -0.52, 0.73, 2.6, 1.74, 0.32, "#b73424", "#f67443", "#94291f");
  block(c, x - 0.56, -0.41, 1.05, 1.12, 1.45, 0.28, ink, steel, "#465058");
  block(c, x - 1.12, -0.29, 1.05, 0.47, 1.29, 0.38, "#b73424", "#f67443", "#94291f");
  at(c, x, 0.36, () => {
    c.translate(0, -0.53);
    const look = 2 * turn - 1;
    line(c, ink, 0.24, [-0.05, -0.83], [0.32 * look, -0.62], [0.36 * look, -0.44]);
    line(c, ink, 0.085, [-0.48, -0.39], [-0.48, -0.98]);
    oval(c, ink, -0.48, -0.98, 0.25, 0.11, 0.26);
    oval(c, steel, -0.48, -0.98, 0.15, 0.054, 0.26);
    line(c, ink, 0.064, [0.36, -0.55], [0.36, -0.97]);
    worker(
      c,
      sun,
      look,
      [-0.46 + wipe * (0.6 + 0.16 * Math.sin(t * 7)), -1.03 - 0.61 * wipe],
      [0.35 + 0.57 * clap, -0.97 - 0.65 * clap],
    );
    if (clap > 0.94)
      for (const dx of [-0.25, 0, 0.25])
        line(
          c,
          "#fff9ce",
          0.07,
          [0.92 + dx * 0.52, -1.85],
          [0.92 + dx, -2.08 + Math.abs(dx) * 0.35],
        );
  });
}

function excavator(c: Paint, { excavator: x, dig, load }: Pose) {
  shade(c, x, 0.36, 3.8, 2.1, 2.3);
  for (const y of [0.83, -0.62]) {
    block(c, x - 1.42, y, 0.02, 2.84, 0.48, 0.52, ink, steel, ink);
    for (let i = 0; i < 5; i++) {
      const [u, v] = ground(x - 1.12 + i * 0.56, y);
      oval(c, "#536064", u, v - 0.8, 0.49, 0.6, -0.43);
      oval(c, ink, u, v - 0.8, 0.22, 0.28);
    }
  }
  block(c, x - 1.25, -0.51, 0.54, 2.55, 1.68, 0.39, "#b8721d", gold, "#d59122");
  block(c, x + 0.29, -0.53, 0.93, 1.17, 1.76, 0.79, gold, sun, "#d59122");
  for (let i = 0; i < 4; i++)
    block(c, x + 0.53 + i * 0.21, -0.54, 1.15, 0.084, 0.02, 0.42, ink, ink, ink);
  block(c, x - 1.04, -0.32, 0.93, 1.29, 1.31, 1.64, "#456067", "#628387", "#36515b");
  block(c, x - 0.94, -0.34, 1.24, 1.08, 0.01, 1.21, "#82a8aa", "#9cc0bf", steel);
  at(c, x - 0.37, -0.37, () => {
    oval(c, orange, 0, -1.58, 0.24, 0.31);
    oval(c, skin, -0.08, -2.05, 0.19, 0.21);
    oval(c, sun, -0.09, -2.21, 0.24, 0.13);
    line(c, orange, 0.13, [-0.09, -1.64], [-0.35, -1.71]);
  });
  block(c, x + 0.25, -0.24, 1.86, 0.018, 1.14, 0.61, "#739498", "#739498", "#65868c");
  block(c, x - 1.14, -0.41, 2.57, 1.48, 1.49, 0.14, "#d28a24", sun, gold);
  // The orange fibre drum rides on a short trailer.
  block(c, x + 1.15, 0.24, 0.39, 1.3, 0.24, 0.13, steel, ink, steel);
  block(c, x + 1.95, -0.5, 0.35, 1.85, 1.66, 0.21, ink, steel, ink);
  at(c, x + 2.86, -0.51, () => {
    oval(c, ink, 0, -0.31, 0.23, 0.33, -0.4);
    oval(c, steel, 0, -0.31, 0.13, 0.18, -0.4);
  });
  reel(c, x + 2.97, 0.38);
  // Pin the bucket to the centre of the asphalt at full reach.
  at(c, x, 0.36, () => {
    const folded = (x - 28.55) / 1.65;
    const pin: Point = [-0.93, -1.24];
    const elbow: Point = [-2.2 - dig * 0.59 + folded * 1.77, -4.76 + dig * 0.51 + folded * 0.41];
    const bucket: Point = [-2.67 + dig * 0.44 + folded * 1.05, -4.09 + dig * 1.1 + folded * 2.19];
    for (const [a, b] of [
      [pin, elbow],
      [elbow, bucket],
    ]) {
      line(c, "#a66417", 0.37, a, b);
      line(c, sun, 0.26, a, b);
      line(c, ink, 0.067, [a[0] + 0.16, a[1] - 0.06], [b[0] + 0.16, b[1] - 0.06]);
      oval(c, ink, ...a, 0.123);
      oval(c, steel, ...a, 0.063);
    }
    c.translate(...bucket);
    c.rotate(-0.49 * dig);
    shape(
      c,
      ink,
      [-0.11, -0.14],
      [-0.61, 0],
      [-0.73, 0.46],
      [-0.44, 0.75],
      [0.49, 0.66],
      [0.08, 0.25],
    );
    shape(
      c,
      steel,
      [-0.09, -0.09],
      [-0.4, 0.05],
      [-0.49, 0.36],
      [-0.1, 0.62],
      [0.49, 0.66],
      [0.08, 0.27],
    );
    if (load) oval(c, "#765034", 0.22, 0.44, 0.35 * load, 0.22 * load);
  });
}

export function paintWorks(c: Paint, seconds: number) {
  const pose = worksPose(seconds);
  asphalt(c, pose);
  sweeper(c, pose);
  roadRoller(c, pose);
  excavator(c, pose);
}
