import { type GoosePose, gooseBill, paintGoose } from "./balloon-goose";
import { balloonHeading, balloonTilt, DUET_PERIOD } from "./balloon-route";

// Native map pixels from the basket floor. The two birds face one another.
type Brush = CanvasRenderingContext2D;
const tau = 2 * Math.PI;
const { sin, cos } = Math;
function ease(t: number, from: number, to: number) {
  const f = Math.max(0, Math.min(1, (t - from) / (to - from)));
  return f * f * (3 - 2 * f);
}

// Seconds, breast position, pitch. Short beats around the catch and
// long glides over the two approaches let the tiny gift lead the eye.
const flight = [
  [0, 24.7, -3.2, 0],
  [3, 21.3, -5.9, 0.06],
  [4.5, 22.7, -6.8, 0.21],
  [6.8, 19.8, -5.7, 0],
  [8.4, 19.2, -4.7, -0.35],
  [10, 20.7, -6.5, 0.17],
  [12.4, 21.5, -4.9, 0],
  [14.5, 21.6, -6.2, 0.12],
  [17.95, 20.65, -5.6, 0.03],
  [18.8, 18, -4.9, -0.32],
  [20.4, 22.1, -2.1, 0.08],
  [21.5, 23.7, -1.6, 0],
  [22.8, 24.2, -2, -0.42],
  [24, 24.5, -0.4, -0.91],
  [25, 23.25, 2.4, -1],
  [25.7, 21.85, 3.2, -0.14],
  [27, 20.8, 0.5, 0.53],
  [29.5, 20.8, -5.6, 0.28],
  [32, 19.1, -6.8, 0.15],
  [33.7, 20.6, -6, 0.03],
  [35.3, 19.6, -4.7, -0.35],
  [36.8, 20.5, -6.4, 0.09],
  [38, 19.1, -5.8, 0],
  [39.7, 19.8, -6.5, 0.13],
  [42.3, 21.4, -5.1, 0],
  [45, 24.7, -3.2, 0],
];

function pose(seconds: number) {
  const t = seconds % DUET_PERIOD;
  const heading = balloonHeading(seconds);
  // The passenger holds the string to the right of the wicker basket.
  // The foil duck turns to face the bird flying in the balloon's wake.
  const ax = -heading.forwardX,
    ay = -heading.forwardY;
  const depth = ay * balloonTilt;
  const pulse = (a: number, b: number, c: number, d: number) => ease(t, a, b) - ease(t, c, d);
  const gust = pulse(17.94, 18.42, 18.62, 20.1);
  const rebound = pulse(19.5, 20.25, 20.5, 21.8);
  const kiss = pulse(36.8, 37.85, 38.05, 38.9);
  const sway = sin((t * tau) / 5);
  const dx = 16.9 - 4.3 * ax + 0.34 * sway - 2.3 * gust + 0.7 * rebound + 0.25 * kiss;
  const dy = -5.85 + 0.6 * ay + 0.3 * sin((t * tau) / 3) - 2.1 * gust + 0.65 * rebound;
  const da = ax * (-0.05 + 0.09 * sway - 0.24 * gust + 0.17 * rebound + 0.19 * kiss);

  let i = 0;
  while (flight[i + 1][0] < t) i++;
  const left = flight[i],
    right = flight[i + 1];
  const span = right[0] - left[0];
  const u = (t - left[0]) / span;
  const slope = (j: number, k: number) => {
    const a = flight[j - 1],
      b = flight[j + 1];
    return a && b ? (span * (b[k] - a[k])) / (b[0] - a[0]) : 0;
  };
  const at = (k: number) =>
    left[k] +
    (right[k] - left[k]) * u * u * (3 - 2 * u) +
    u * (1 - u) * ((1 - u) * slope(i, k) - u * slope(i + 1, k));
  const beat = sin(tau * (2 * t + 0.24 * sway));
  const glide = pulse(22.7, 23.7, 25.2, 26.4);
  const flap = beat * (1 - 0.92 * glide);
  const bow = pulse(7.1, 8.22, 8.51, 9.65) + pulse(34, 35.17, 35.43, 36.5);
  const tuck = pulse(11.25, 12.22, 12.65, 13.79) + pulse(41.25, 42.14, 42.5, 43.68);
  const bird: GoosePose = {
    ...heading,
    pitch: at(3) * 0.36 + 0.16 * gust,
    flap,
    tuck,
    bow,
    surprise: pulse(3, 3.8, 4.65, 5.7),
    closed: bow > 0.72 || kiss > 0.71 || cos((t * tau) / 3 + 0.7) > 0.993,
  };
  const [billX, billY] = gooseBill(bird);

  // The ground separation turns with the course. Height is independent:
  // a falling blossom and the bird's dive remain vertical in every view.
  const trail = at(1) - 11.4 + 2.2 * ay * ay;
  // Slip to one side to dive past the duck, especially on the stretches
  // coming straight towards the viewer. Keep that side through the catch.
  const dive = pulse(16.2, 18.5, 26.3, 29.8);
  let x = dx + trail * ax;
  let y = at(2) + 0.15 * flap + trail * depth;
  if (dive && ay < 0) {
    const side = -Math.sign(balloonHeading(seconds - t + catchTime).forwardX);
    const room = 7.8 * Math.min(1, -2 * ay);
    x += side * dive * Math.max(0, room - side * trail * ax);
    y += 3.3 * ay * ay * pulse(22.8, 25.25, 25.8, 28.6);
  }
  const duckPoint = (length: number, Y: number) => {
    const u = length * ax,
      v = Y + length * depth;
    return [dx + u * cos(da) - v * sin(da), dy + u * sin(da) + v * cos(da)];
  };
  const [beakX, beakY] = duckPoint(3.66, -1.61);
  const slip = ease(t, 38.4, 39.7);
  const [cx, cy] = duckPoint(0.9 + 1.85 * slip, -3.3 + 0.12 * slip - 0.18 * sin(Math.PI * slip));
  const flower = da + Math.atan2(-depth - 0.18 - 0.32 * slip, -ax);
  const stemX = cx - 1.55 * cos(flower),
    stemY = cy - 1.55 * sin(flower);
  const meet = pulse(29.6, 31.85, 32.18, 33.65) + pulse(38.56, 39.7, 39.77, 41.19);
  x += meet * (stemX - billX - x) + kiss * (beakX - billX - x);
  y += meet * (stemY - billY - y) + kiss * (beakY - billY - y);
  y -= 1.25 * pulse(29.35, 30.65, 31.05, 31.85);

  const stored = t < 12.4 || t >= 42.3;
  const pinned = t >= 32 && t < 39.7;
  const turn = Math.atan2(-depth - 0.48, -ax) - Math.PI * (stored ? 1 : tuck);
  const change = Math.atan2(sin(flower - turn), cos(flower - turn));
  return {
    dx,
    dy,
    da,
    ax,
    ay,
    x,
    y,
    bird,
    fx: pinned ? stemX : x + (stored ? 0.32 * ax : billX),
    fy: pinned ? stemY : y + (stored ? 0.32 * depth - 0.57 : billY),
    fa: pinned ? flower : turn + change * meet,
  };
}

const drop = 18.55,
  catchTime = 25;

function poly(c: Brush, color: string, ...p: number[]) {
  c.fillStyle = color;
  c.beginPath();
  for (let i = 0; i < p.length; i += 2) c.lineTo(p[i], p[i + 1]);
  c.closePath();
  c.fill();
}

function oval(c: Brush, color: string, x: number, y: number, w: number, h = w, angle = 0) {
  c.fillStyle = color;
  c.beginPath();
  c.ellipse(x, y, w, h, angle, 0, tau);
  c.fill();
}

const cream = "#fff8de",
  eye = "#302e3a",
  orange = "#f78133";

function duck(c: Brush, ax: number, ay: number, angle: number) {
  const lemon = "#ffdf43",
    gold = "#efa126";
  const de = ay * balloonTilt;
  const point = (length: number, y: number, side = 0) =>
    [length * ax - side * ay, y + length * de + side * ax * balloonTilt] as const;
  const head = point(1.14, -1.52);
  function tail() {
    poly(
      c,
      gold,
      ...point(-3.22, -1.57),
      ...point(-1.38, -0.87, -0.75),
      ...point(-1.67, 0.68, 0.75),
      ...point(-2.91, -0.06),
    );
    poly(c, lemon, ...point(-3.22, -1.57), ...point(-1.28, -0.86, 0.65), ...point(-2.74, -0.38));
  }
  function bill() {
    const [x, y] = point(2.96, -1.58);
    oval(c, "#ce5925", x, y + 0.13, 0.76, 0.35, 0.32 * ay * ax);
    oval(c, orange, x, y - 0.09, 0.82, 0.28, 0.32 * ay * ax);
  }
  if (ay > -0.8) tail();
  const width = Math.hypot(ax * 2.48, ay * 1.78);
  const height = Math.hypot(1.58, ay * 0.99);
  oval(c, gold, -0.13 * ax, 0, width, height, 0.43 * ax * ay);
  oval(c, lemon, -0.18 * ax, -0.24, width - 0.02, height - 0.12, 0.43 * ax * ay);
  if (ay <= -0.8) tail();
  if (ay < 0) bill();
  oval(c, gold, head[0], head[1], 1.61);
  oval(c, lemon, head[0] - 0.07, head[1] - 0.14, 1.55, 1.49);
  for (const side of [-1, 1]) {
    const facing = side * ax;
    if (facing > -0.5) {
      const [x, y] = point(-0.88, -0.14, side * 1.2);
      const w = 0.76 + 0.59 * Math.abs(ax);
      oval(c, "#ffbd2d", x, y, w, 0.62, 0.32 * ax * ay);
      oval(c, "#ffef83", x - 0.12, y - 0.34, w * 0.79, 0.18, 0.32 * ax * ay);
    }
    if (facing + 0.68 * ay > -0.2) {
      const [x, y] = point(1.77, -2.36, side);
      oval(c, eye, x, y, 0.22, 0.27);
      oval(c, cream, x - 0.05, y - 0.08, 0.08);
      oval(c, "#ff9b50", x - 0.31 * ax, y + 0.53, 0.3, 0.14);
    }
  }
  if (ay >= 0) bill();
  oval(c, cream, head[0] - 0.56 - angle, head[1] - 1.1, 0.55, 0.16, -0.42);
  poly(
    c,
    gold,
    -0.11,
    height - 0.13,
    -0.43,
    height + 0.39,
    0.34,
    height + 0.3,
    0.04,
    height - 0.17,
  );
}

function rose(c: Brush) {
  poly(c, "#286a51", -0.18, -0.1, 1.54, -0.09, 1.5, 0.09, -0.16, 0.1);
  poly(c, "#63a649", 0.35, 0, 0.49, -0.47, 0.94, -0.62, 0.83, -0.18);
  for (let i = 0; i < 5; i++) {
    const a = (i * tau) / 5;
    oval(c, i < 3 ? "#d82d40" : "#ff5660", 1.55 + 0.4 * cos(a), 0.4 * sin(a), 0.4);
  }
  oval(c, "#ffcd3c", 1.55, 0, 0.25);
}

function heart(c: Brush, t: number, x: number, y: number) {
  if (t <= 0 || t >= 1) return;
  c.save();
  c.translate(x + 0.22 * sin(t * tau), y - 1.6 * t);
  const scale = Math.min(1, t * 5, (1 - t) * 4);
  c.scale(scale, scale);
  poly(
    c,
    "#e13751",
    0,
    0.78,
    -0.88,
    -0.1,
    -0.84,
    -0.56,
    -0.41,
    -0.79,
    0,
    -0.49,
    0.41,
    -0.79,
    0.84,
    -0.56,
    0.88,
    -0.1,
  );
  oval(c, "#ff9e95", -0.45, -0.42, 0.19, 0.1, -0.4);
  c.restore();
}

export function duetPose(seconds: number) {
  const t = seconds % DUET_PERIOD;
  const p = pose(seconds);
  // Wind carries the loose stem between the two exact bill positions.
  if (t > drop && t < catchTime) {
    const start = seconds - t;
    const release = pose(start + drop),
      caught = pose(start + catchTime);
    const u = (t - drop) / (catchTime - drop);
    p.fx = release.fx + (caught.fx - release.fx) * u + 0.57 * sin(2 * tau * u);
    p.fy = release.fy + (caught.fy - release.fy) * u + 0.26 * sin(2 * tau * u);
    const angle = caught.fa - release.fa;
    p.fa = release.fa + (Math.atan2(sin(angle), cos(angle)) + tau) * u;
  }
  return p;
}

export function paintDuet(c: Brush, seconds: number) {
  const t = seconds % DUET_PERIOD;
  const p = duetPose(seconds);
  c.save();
  c.beginPath();
  c.moveTo(3, -4);
  c.quadraticCurveTo(
    6.7,
    -2.6 + 0.35 * sin((t * tau) / 3),
    p.dx - 1.57 * sin(p.da),
    p.dy + 1.57 * cos(p.da),
  );
  c.strokeStyle = "#645362";
  c.lineWidth = 0.12;
  c.stroke();
  c.save();
  c.translate(p.dx, p.dy);
  c.rotate(p.da);
  duck(c, p.ax, p.ay, p.da);
  c.restore();
  c.save();
  c.translate(p.x, p.y);
  paintGoose(c, p.bird);
  c.restore();

  c.save();
  c.translate(p.fx, p.fy);
  c.rotate(p.fa);
  rose(c);
  c.restore();
  const hx = (p.x + p.dx) / 2;
  const hy = Math.min(p.dy - 3.7, p.y - 2.9);
  heart(c, (t - 3.45) / 1.9, hx, hy);
  heart(c, (t - 32.45) / 2.3, hx - 1, hy);
  heart(c, (t - 33.45) / 2, hx + 1, hy - 0.6);
  c.restore();
}
