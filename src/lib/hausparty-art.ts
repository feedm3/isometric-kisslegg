import site from "../data/achweg.json";
import { fitWorldPeriod } from "./map-clock";

const tau = Math.PI * 2;
const period = fitWorldPeriod(12);
const shirts = ["#407c82", "#c95c40", "#e9ab4d", "#527595", "#955d77", "#69a793"];
type Point = readonly number[];

function tween(from: number, to: number, amount: number) {
  return from + (to - from) * amount;
}

function path(ctx: CanvasRenderingContext2D, points: readonly Point[]) {
  ctx.beginPath();
  points.forEach(([x, y], i) => {
    if (i) ctx.lineTo(x, y);
    else ctx.moveTo(x, y);
  });
}

function polygon(ctx: CanvasRenderingContext2D, fill: string, ...points: Point[]) {
  path(ctx, points);
  ctx.closePath();
  ctx.fillStyle = fill;
  ctx.fill();
}

function line(ctx: CanvasRenderingContext2D, colour: string, width: number, ...points: Point[]) {
  path(ctx, points);
  ctx.strokeStyle = colour;
  ctx.lineWidth = width;
  ctx.stroke();
}

function dot(ctx: CanvasRenderingContext2D, x: number, y: number, radius: number, fill: string) {
  ctx.beginPath();
  ctx.arc(x, y, radius, 0, tau);
  ctx.fillStyle = fill;
  ctx.fill();
}

function deck(u: number, v: number, z = 0): Point {
  const [a, b, c, d] = site.deck;
  return [
    tween(tween(a[0], b[0], u), tween(d[0], c[0], u), v),
    tween(tween(a[1], b[1], u), tween(d[1], c[1], u), v) - z * 2.995,
  ];
}

function railing(
  ctx: CanvasRenderingContext2D,
  edge: (t: number, z: number) => Point,
  count: number,
) {
  for (let i = 0; i <= count; i++) {
    line(ctx, "#484643", i % 4 ? 0.083 : 0.16, edge(i / count, 0), edge(i / count, 1));
  }
  line(ctx, "#494946", 0.19, edge(0, 1), edge(1, 1));
  line(ctx, "#e4d3b5", 0.065, edge(0, 1.04), edge(1, 1.04));
}

function guest(
  ctx: CanvasRenderingContext2D,
  at: Point,
  i: number,
  facing: number,
  angle: number,
  lift: number,
) {
  ctx.save();
  ctx.translate(at[0], at[1]);
  ctx.scale(facing, 1);
  const shirt = shirts[i];
  const skin = i === 2 || i === 4 ? "#b97750" : "#f0b37f";
  const hair = ["#52392e", "#733d27", "#382d27", "#ab7741", "#463329", "#804d36"][i];
  const lean = 0.16 * Math.sin(angle);
  const inside = i >= 4;
  if (!inside) {
    ctx.beginPath();
    ctx.ellipse(0.08, 0, 1.07, 0.42, -0.22, 0, tau);
    ctx.fillStyle = "#3c302c66";
    ctx.fill();
    for (const side of [-1, 1]) {
      line(ctx, "#383d46", 0.48, [side * 0.47, -0.17], [side * 0.31, -2.16]);
      line(ctx, "#eee2cb", 0.26, [side * 0.47, -0.14], [side * 0.47 + 0.23, -0.14]);
    }
  }
  ctx.translate(lean, inside ? 2.45 + 0.22 * Math.cos(angle) : 0.09 * Math.cos(angle * 2));
  polygon(ctx, shirt, [-0.72, -3.95], [0.61, -3.95], [0.56 - lean, -1.92], [-0.61 - lean, -1.92]);
  line(ctx, shirt, 0.51, [-0.52, -3.7], [-0.9, -2.98], [-0.56, -2.41]);
  dot(ctx, -0.56, -2.41, 0.23, skin);
  const wave = i === 0 || inside;
  const hand: Point = wave
    ? [1.12 + 0.32 * Math.sin(angle * 5), -2.65 - 2.46 * lift]
    : [1.02 + (0.83 - lean) * lift, -2.82 - 1.08 * lift];
  line(ctx, shirt, 0.49, [0.46, -3.7], [0.95, -3.03 - lift * 0.89]);
  line(ctx, skin, 0.34, [0.95, -3.03 - lift * 0.89], hand);
  dot(ctx, hand[0], hand[1], 0.22, skin);
  if (!wave) {
    const [x, y] = hand;
    polygon(
      ctx,
      "#ffe5b8",
      [x - 0.23, y - 0.68],
      [x + 0.23, y - 0.68],
      [x + 0.15, y + 0.03],
      [x - 0.15, y + 0.03],
    );
    line(ctx, "#cf7730", 0.26, [x, y - 0.39], [x, y - 0.11]);
  }
  dot(ctx, 0.04, -4.58, 0.72, hair);
  if (i === 1 || i === 5) dot(ctx, -0.56, -4.77, 0.41, hair);
  dot(ctx, 0.21, -4.43, 0.57, skin);
  dot(ctx, 0.67, -4.4, 0.15, skin);
  dot(ctx, 0.46, -4.54, 0.072, "#43342f");
  line(ctx, hair, 0.38, [-0.41, -4.34], [-0.29, -4.87], [0.12, -4.98], [0.55, -4.9]);
  ctx.restore();
}

function planter(ctx: CanvasRenderingContext2D, u: number, v: number) {
  const [px, py] = deck(u, v);
  polygon(
    ctx,
    "#a2593c",
    [px - 0.75, py - 1.08],
    [px + 0.75, py - 1.08],
    [px + 0.52, py],
    [px - 0.52, py],
  );
  for (const dx of [-0.53, 0, 0.53]) {
    dot(ctx, px + dx, py - 1.28 - Math.cos(dx * 3) * 0.43, 0.57, dx === 0 ? "#677c3d" : "#485e37");
    dot(ctx, px + dx, py - 1.56, 0.19, dx < 0 ? "#fff1c9" : "#df6651");
  }
}

export function partyPose(seconds: number) {
  const phase = (((seconds % period) + period) % period) / period;
  const angle = tau * phase;
  return {
    angle,
    toast: (0.5 + 0.5 * Math.cos(angle * 2)) ** 4,
    wave: (0.5 + 0.5 * Math.sin(angle)) ** 2,
  };
}

export function paintAchwegParty(ctx: CanvasRenderingContext2D, seconds: number) {
  const { angle, toast, wave } = partyPose(seconds);
  ctx.save();
  ctx.lineCap = "round";
  ctx.lineJoin = "round";
  // A single silhouette hides the recessed part of the terrace.
  ctx.beginPath();
  const [l, t, r, b] = site.partyBounds;
  ctx.rect(l, t, r - l, b - t);
  ctx.moveTo(site.slope[0][0], site.slope[0][1]);
  for (const [x, y] of site.slope) ctx.lineTo(x, y);
  ctx.closePath();
  ctx.clip("evenodd");
  const lights = Array.from({ length: 10 }, (_, i) =>
    deck(0.96, i / 9, 2.38 - 0.42 * Math.sin((Math.PI * i) / 9)),
  );
  for (const v of [0, 1]) line(ctx, "#584b3e", 0.17, deck(0.96, v), deck(0.96, v, 2.38));
  line(ctx, "#584b3e", 0.1, ...lights);
  for (const [x, y] of lights) {
    dot(ctx, x, y + 0.16, 0.44, "#ffc54f40");
    dot(ctx, x, y + 0.16, 0.22, "#fff2b0");
  }
  railing(ctx, (v, z) => deck(1, v, z), 24);
  planter(ctx, 0.64, 0.8);
  guest(ctx, deck(0.68, 0.62), 0, 1, angle * 2, wave);
  guest(ctx, deck(0.45, 0.38), 1, 1, angle * 3, toast);
  guest(ctx, deck(0.79, 0.33), 2, -1, angle * 3 + 2, toast);
  const [x, y] = deck(0.72, 0.15);
  line(ctx, "#614737", 0.32, [x, y], [x, y - 2.12]);
  ctx.beginPath();
  ctx.ellipse(x, y - 2.15, 1.74, 1.04, -0.2, 0, tau);
  ctx.fillStyle = "#ead1a2";
  ctx.fill();
  for (const dx of [-0.61, 0.46]) {
    line(ctx, dx < 0 ? "#416552" : "#b05538", 0.44, [x + dx, y - 2.17], [x + dx, y - 2.91]);
    line(ctx, "#573f31", 0.21, [x + dx, y - 2.94], [x + dx, y - 3.18]);
  }
  guest(ctx, deck(0.32, 0.11), 3, 1, angle * 2 + 1, 0.32 + 0.24 * Math.cos(angle * 4));
  planter(ctx, 0.1, 0.025);
  railing(ctx, (u, z) => deck(u, 0, z), 12);
  ctx.restore();

  for (const [i, shape] of site.windows.entries()) {
    const [a, b] = shape;
    ctx.save();
    ctx.lineCap = "round";
    path(ctx, shape);
    ctx.closePath();
    ctx.fillStyle = "#634939";
    ctx.fill();
    ctx.clip();
    ctx.fillStyle = "#a56f3b";
    ctx.fillRect(a[0] + 0.37, a[1] - 5.5, b[0] - a[0] - 0.74, 5.5);
    line(ctx, "#fbd08c", 0.52, [a[0] + 0.73, a[1] - 4.9], [a[0] + 0.73, a[1]]);
    guest(
      ctx,
      [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2],
      4 + i,
      i ? -1 : 1,
      angle * 2 + i,
      i ? wave : 1 - wave,
    );
    ctx.restore();
    line(ctx, "#f1e5d2", 0.22, a, b);
  }
}
