import site from "../data/achweg.json";
import { WORLD_LOOP_SECONDS } from "./map-clock";

const tau = Math.PI * 2;
const colours = ["#895b55", "#58747a", "#a68a62", "#5d7762"];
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
  facing: number,
  toast: number,
  step: number,
  skin: string,
) {
  const [x, y] = deck(u, v);
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(0.94, 0.94);
  ctx.lineCap = "round";
  ctx.beginPath();
  ctx.ellipse(0.24, 0.04, 0.8, 0.25, 0, 0, tau);
  ctx.fillStyle = "#45383045";
  ctx.fill();
  const shift = step * 0.12;
  const shoulder = facing * 0.16;
  line(ctx, "#473e42", 0.44, [-0.44 - shift, -0.02], [-0.24, -1.68]);
  line(ctx, "#473e42", 0.45, [0.42 + shift, -0.01], [0.21, -1.68]);
  polygon(
    ctx,
    colour,
    [-0.59 + shoulder, -3.49],
    [0.57 + shoulder, -3.49],
    [0.43, -1.65],
    [-0.46, -1.65],
  );
  const hand: Point = [0.83 + facing * toast * 0.4, -2.13 - toast * 1.05];
  line(ctx, colour, 0.35, [-0.49 + shoulder, -3.09], [-0.8, -2.62], [-0.74 - shift, -2.18]);
  line(ctx, colour, 0.37, [0.44 + shoulder, -3.12], [0.84 + facing * 0.13, -2.64], hand);
  dot(ctx, -0.74 - shift, -2.18, 0.19, skin);
  dot(ctx, hand[0], hand[1], 0.19, skin);
  line(ctx, "#e1caa4", 0.15, [hand[0], hand[1] - 0.03], [hand[0] - 0.05, hand[1] - 0.33]);
  dot(ctx, shoulder + facing * 0.1, -3.99 + Math.abs(shift) * 0.22, 0.49, skin);
  line(
    ctx,
    "#48403c",
    0.42,
    [-0.29 + shoulder, -4.25],
    [0.03 + shoulder, -4.43],
    [0.32 + shoulder, -4.25],
  );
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
    dot(ctx, x, y, 0.28, i % 3 ? "#ffdc98" : "#ebbe84");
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

  // Two regular guests stay near the railing; two step out briefly to join them.
  // Sort on the deck's projected depth so talking pairs overlap correctly.
  const positions = [0, 1, 2, 3].map((i) => {
    const entry = i < 2 ? 1 : timing(activity, 0.17 * i, 0.17 * i + 0.25);
    const pace = tau * (t / 36 + i * 0.13);
    const approach = i >= 2 ? entry : 1;
    const u = tween(0.35 + i * 0.09, [0.28, 0.48, 0.67, 0.57][i], approach);
    const v = tween(0.23, [0.77, 0.71, 0.78, 0.51][i], approach);
    const sway = i >= 2 ? 0.054 : 0.024;
    const x = u + Math.sin(pace) * sway;
    const y = v + Math.cos(pace) * 0.025;
    return { i, entry, x, y, pace };
  });
  positions.sort((p, q) => deck(p.x, p.y)[1] - deck(q.x, q.y)[1]);
  for (const { i, entry, x, y, pace } of positions) {
    if (!entry) continue;
    const turn = (i % 2 ? -1 : 1) * (0.65 + 0.28 * Math.sin(pace));
    const together = Math.max(0, Math.cos(tau * (t / 24 + Math.floor(i / 2) * 0.3)));
    const toast = together ** 5 * (0.44 + peak * 0.4);
    ctx.globalAlpha = entry;
    guest(ctx, x, y, colours[i], turn, toast, Math.sin(pace * 9), i % 3 ? "#d3a17f" : "#91634e");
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
  const [d, , b, a] = q;
  ctx.save();
  // The pane is already modelled on the surveyed façade. Leave its perimeter,
  // sill and central framing untouched; paint only isolated glass openings.
  ctx.transform(b[0] - a[0], b[1] - a[1], d[0] - a[0], d[1] - a[1], a[0], a[1]);
  for (const [x, y, width, height] of [
    [0.11, 0.11, 0.34, 0.48],
    [0.54, 0.11, 0.34, 0.48],
    [0.11, 0.67, 0.34, 0.21],
    [0.54, 0.67, 0.34, 0.21],
  ]) {
    ctx.save();
    ctx.beginPath();
    ctx.rect(x, y, width, height);
    ctx.clip();
    ctx.fillStyle = "#725b449c";
    ctx.fillRect(x, y, width, height);
    polygon(ctx, "#d0a26b49", [0.3, 0.53], [1, 0.22], [1, 1], [0.44, 1]);
    polygon(ctx, "#e1bc8240", [0.57, 0.82], [1, 0.59], [1, 1], [0.64, 1]);
    const people = i % 3 === 0 ? 2 : 1;
    for (let j = 0; j < people; j++) {
      const sway = tau * (t / (j ? 24 : 18) + (i + j) / 7);
      const px = (people === 2 ? 0.26 + j * 0.42 : 0.49) + 0.19 * Math.sin(sway);
      const head = 0.49 + 0.028 * Math.cos(sway);
      const opacity = 0.34 + 0.14 * energy + 0.08 * Math.cos(sway);
      ctx.globalAlpha = opacity;
      const shadow = "#45372f";
      dot(ctx, px, head, 0.063, shadow);
      polygon(
        ctx,
        shadow,
        [px - 0.08, head + 0.08],
        [px + 0.08, head + 0.09],
        [px + 0.12, 0.94],
        [px - 0.11, 0.94],
      );
      line(
        ctx,
        shadow,
        0.045,
        [px + 0.07, head + 0.12],
        [px + 0.13, head + 0.19],
        [px + 0.16, head + 0.14 + 0.05 * Math.sin(sway * 3)],
      );
    }
    ctx.globalAlpha = 1;
    line(ctx, "#f7e1b624", 0.07, [-0.1, 0.44], [1.04, 0.18]);
    ctx.restore();
  }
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
