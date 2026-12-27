import site from "../data/achweg.json";
import { WORLD_LOOP_SECONDS } from "./map-clock";

const tau = Math.PI * 2;
const colours = ["#ae4f66", "#547d92", "#bb7e3d", "#4a8670", "#78609d"];
type Point = readonly number[];

function tween(from: number, to: number, amount: number) {
  return from + (to - from) * amount;
}

function timing(t: number, a: number, b: number) {
  const x = Math.max(0, Math.min(1, (t - a) / (b - a)));
  return x * x * (3 - 2 * x);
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

function railing(ctx: CanvasRenderingContext2D, u0: number, v0: number, u1: number, v1: number) {
  line(ctx, "#5a4a40", 0.32, deck(u0, v0, 0.92), deck(u1, v1, 0.92));
  line(ctx, "#756354", 0.24, deck(u0, v0, 0.37), deck(u1, v1, 0.37));
  for (let i = 0; i <= 8; i++) {
    const u = tween(u0, u1, i / 8);
    const v = tween(v0, v1, i / 8);
    line(ctx, "#6a594b", 0.21, deck(u, v), deck(u, v, 0.93));
  }
}

function guest(
  ctx: CanvasRenderingContext2D,
  u: number,
  v: number,
  colour: string,
  swing: number,
  skin: string,
) {
  const [x, y] = deck(u, v);
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(0.94, 0.94);
  ctx.lineCap = "round";
  line(ctx, "#53414a", 0.46, [-0.48, -0.02], [-0.27, -1.65], [0.26, -1.7], [0.47, 0]);
  polygon(ctx, colour, [-0.64, -3.55], [0.53, -3.55], [0.43, -1.65], [-0.49, -1.65]);
  line(ctx, colour, 0.36, [-0.49, -3.12], [-0.93, -2.52], [-1.22, -2.19 - swing * 0.7]);
  line(ctx, colour, 0.36, [0.47, -3.14], [0.97, -2.62], [1.32, -2.62 + swing * 0.8]);
  dot(ctx, -1.22, -2.19 - swing * 0.7, 0.22, skin);
  dot(ctx, 1.32, -2.62 + swing * 0.8, 0.22, skin);
  dot(ctx, -0.03, -4.11, 0.58, skin);
  line(ctx, "#46323a", 0.44, [-0.42, -4.35], [0.02, -4.55], [0.4, -4.39]);
  ctx.restore();
}

function terrace(ctx: CanvasRenderingContext2D, t: number, activity: number, peak: number) {
  polygon(ctx, "#a58b73", ...site.deck);
  for (let i = 1; i < 9; i++) {
    line(ctx, "#745c4d", 0.14, deck(0, i / 9), deck(1, i / 9));
  }

  railing(ctx, 0, 1, 1, 1);
  railing(ctx, 0, 0, 0, 1);
  const a = deck(0.08, 0.88, 2.05);
  const b = deck(0.94, 0.85, 2.04);
  line(ctx, "#5d4b44", 0.27, deck(0.08, 0.88), a);
  line(ctx, "#5d4b44", 0.27, deck(0.94, 0.85), b);
  const bulbs = Array.from({ length: 10 }, (_, i) => {
    const f = i / 9;
    return [tween(a[0], b[0], f), tween(a[1], b[1], f) + Math.sin(Math.PI * f) * 1.03];
  });
  line(ctx, "#5d4b44", 0.16, ...bulbs);
  bulbs.forEach(([x, y], i) => {
    const shimmer = 0.5 + 0.5 * Math.sin(tau * (t / 12 + i / 10));
    dot(ctx, x, y, 0.24 + 0.11 * shimmer, i % 3 ? "#ffdc91" : "#f7b3b0");
  });

  // Bench, small table and two planted boxes sit on the surveyed roof plane.
  polygon(
    ctx,
    "#82725b",
    deck(0.06, 0.22, 0.36),
    deck(0.21, 0.22, 0.36),
    deck(0.21, 0.65, 0.36),
    deck(0.06, 0.65, 0.36),
  );
  const [tableX, tableY] = deck(0.8, 0.46, 0.66);
  dot(ctx, tableX, tableY, 1.04, "#f5cf9f");
  dot(ctx, tableX - 0.29, tableY - 0.19, 0.21, "#b15e52");
  dot(ctx, tableX + 0.28, tableY + 0.15, 0.18, "#556962");
  for (const [u, v] of [
    [0.08, 0.13],
    [0.9, 0.63],
  ]) {
    const [x, y] = deck(u, v);
    ctx.fillStyle = "#926c58";
    ctx.fillRect(x - 0.6, y - 0.6, 1.2, 0.7);
    dot(ctx, x, y - 0.82, 0.54, "#526b55");
    dot(ctx, x - 0.32, y - 0.61, 0.34, "#738260");
  }

  // At the two quiet ends of the loop, two guests are seated. Others emerge
  // near the rear wall, dance in staggered paths, then return to the same side.
  const positions = [
    { u: 0.26, v: 0.8, i: 0 },
    { u: 0.51, v: 0.73, i: 1 },
    { u: 0.7, v: 0.79, i: 2 },
    { u: 0.38, v: 0.61, i: 3 },
    { u: 0.6, v: 0.51, i: 4 },
  ];
  for (const { u, v, i } of positions) {
    const enter = i < 2 ? 1 : timing(activity, 0.14 * i, 0.14 * i + 0.22);
    if (!enter) continue;
    const wave = tau * (t / 18 + i * 0.21);
    ctx.globalAlpha = enter;
    guest(
      ctx,
      tween(0.35 + i * 0.11, u, activity) + Math.sin(wave) * (0.008 + 0.022 * peak),
      v + Math.cos(wave) * 0.035,
      colours[i],
      Math.sin((tau * t) / 4 + i) * (0.18 + 0.82 * peak),
      i % 3 ? "#d3a179" : "#966853",
    );
  }
  ctx.globalAlpha = 1;
  railing(ctx, 0, 0, 1, 0);
  railing(ctx, 1, 0, 1, 1);

  ctx.globalCompositeOperation = "destination-out";
  for (const cover of site.deckOccluders) polygon(ctx, "#000", ...cover);
  ctx.globalCompositeOperation = "source-over";
}

function windowParty(
  ctx: CanvasRenderingContext2D,
  q: Point[],
  t: number,
  energy: number,
  i: number,
) {
  const [a, b, , d] = q;
  ctx.save();
  // Draw each scene in its own façade plane. Window mullions and shutters
  // cover the dancers; their silhouettes never spill onto the plaster.
  ctx.transform(b[0] - a[0], b[1] - a[1], d[0] - a[0], d[1] - a[1], a[0], a[1]);
  ctx.fillStyle = "#ded0b4";
  ctx.fillRect(-0.12, -0.08, 1.24, 1.16);
  ctx.fillStyle = "#8b7962";
  ctx.fillRect(-0.17, -0.07, 1.34, 0.1);
  const warm = [`#dba672`, `#efb97d`, `#f2ca8b`];
  const cool = ["#81759a", "#aa7190", "#b58aa8"];
  const beat = Math.floor((t / 6 + i * 0.23) % 3);
  const lit = i % 3 !== 2 || energy > 0.24;
  ctx.fillStyle = lit ? (energy > 0.65 && i % 2 ? cool : warm)[beat] : "#635d66";
  ctx.fillRect(0, 0, 1, 1);
  ctx.beginPath();
  ctx.rect(0.04, 0.06, 0.92, 0.9);
  ctx.clip();
  if (lit) {
    for (let j = 0; j < (i % 3 === 0 ? 2 : 1); j++) {
      const sway = tau * (t / (j ? 18 : 12) + (i + j) / 7);
      const x = (j ? 0.7 : 0.33) + 0.16 * Math.sin(sway);
      const head = 0.57 + 0.07 * Math.cos(sway);
      dot(ctx, x, head, 0.076, "#584053");
      polygon(
        ctx,
        "#65505d",
        [x - 0.13, 0.05],
        [x + 0.13, 0.05],
        [x + 0.09, head - 0.1],
        [x - 0.1, head - 0.07],
      );
      line(
        ctx,
        "#584053",
        0.048,
        [x + 0.07, head - 0.2],
        [x + 0.18, head - 0.09 + 0.12 * Math.sin(sway)],
      );
    }
  }
  ctx.fillStyle = "#f4dbb8";
  ctx.fillRect(0.48, 0.02, 0.048, 0.96);
  ctx.fillRect(0.02, 0.65, 0.96, 0.04);
  ctx.restore();
}

export function paintAchwegParty(ctx: CanvasRenderingContext2D, seconds: number) {
  const t = ((seconds % WORLD_LOOP_SECONDS) + WORLD_LOOP_SECONDS) % WORLD_LOOP_SECONDS;
  const activity = timing(t, 38, 232) * (1 - timing(t, 525, 699));
  const peak = timing(t, 275, 458) * (1 - timing(t, 538, 650));
  terrace(ctx, t, activity, peak);
  site.windows.forEach((shape, i) => {
    windowParty(ctx, shape, t, peak, i);
  });
}
