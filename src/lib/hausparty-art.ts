import site from "../data/achweg.json";
import { fitWorldPeriod } from "./map-clock";

type Paint = CanvasRenderingContext2D;
const tau = 2 * Math.PI;
const period = fitWorldPeriod(4);
const ink = "#222139";
const mint = "#57f4d0";
const pink = "#ff5484";

export function partyPose(seconds: number) {
  const phase = (((seconds % period) + period) % period) / period;
  const beat = tau * 8 * phase;
  return {
    phase,
    bounce: (1 - Math.cos(beat)) / 2,
    lean: Math.sin(beat / 2),
    wave: Math.sin(beat / 4),
  };
}

function oval(c: Paint, fill: string, x: number, y: number, rx: number, ry = rx, tilt = 0) {
  c.beginPath();
  c.ellipse(x, y, rx, ry, tilt, 0, tau);
  c.fillStyle = fill;
  c.fill();
}

function box(
  c: Paint,
  fill: string,
  x: number,
  y: number,
  w: number,
  h: number,
  r: number | number[] = 0,
) {
  c.fillStyle = fill;
  c.beginPath();
  c.roundRect(x, y, w, h, r);
  c.fill();
}

// The front faces run along the projected ridge. The tops recede to the left.
function cabinet(c: Paint, x: number, w: number, h: number) {
  c.save();
  c.translate(x, 0);
  c.transform(1, 0, 0.62, 1, 0, -h);
  box(c, "#605b7c", 0, -2, w, 2);
  box(c, "#343049", 0.25, -1.8, w - 0.5, 1.6);
  c.restore();
  c.save();
  c.translate(x, 0);
  c.transform(1, 1 / 0.62, 0, 1, 0, 0);
  box(c, "#18182d", -1.24, -h, 1.24, h);
  c.restore();
  box(c, ink, x, -h, w, h);
}

function booth(c: Paint, bounce: number, lean: number) {
  c.save();
  c.translate(1.05, 2.4);
  c.transform(1, -0.286, 0, 1, 0, 0);
  function speaker(side: number) {
    const x = side * 8.6;
    cabinet(c, x - 1.85, 3.7, 5.9);
    for (const [y, radius] of [
      [-1.94, 1.48],
      [-4.6, 0.73],
    ]) {
      oval(c, side < 0 ? pink : mint, x, y, radius, radius * 1.05);
      oval(c, "#141528", x, y, radius * 0.83);
      oval(c, "#57516f", x, y, radius * (0.36 + 0.24 * bounce));
    }
  }
  speaker(1);
  cabinet(c, -6.5, 13, 2.55);
  for (const side of [-1, 1]) {
    const x = side * 3.65 - 0.62;
    oval(c, "#c2bfd2", x, -3.58, 2.12, 0.86);
    oval(c, ink, x, -3.58, 1.94, 0.75);
    oval(c, side < 0 ? mint : pink, x, -3.58, 0.68, 0.32);
  }
  for (let i = -7; i <= 7; i++) {
    const height = 0.44 + (1 + Math.cos(i * 1.57 + lean * 3)) * 0.48 + 0.45 * bounce;
    box(
      c,
      [mint, "#ffda60", pink][Math.floor((i + 7) / 5)],
      i * 0.77 - 0.25,
      -0.33 - height,
      0.5,
      height,
      0.15,
    );
  }
  speaker(-1);
  c.restore();
}

function duck(c: Paint, bounce: number, lean: number) {
  c.save();
  c.translate(lean * 0.92, -7.65 - bounce * 1.15);
  c.rotate(lean * 0.19 - 0.12);
  // Padded headband and lemon-yellow inflatable head.
  oval(c, ink, 0, -1, 5.96, 5.5);
  oval(c, mint, 0, -0.88, 5.52, 5.14);
  oval(c, ink, 0, -0.55, 5.48, 5.01);
  oval(c, "#f49918", 0, 0, 5.21, 4.93);
  oval(c, "#ffda32", -0.18, -0.31, 5, 4.55);
  oval(c, "#fff39b", -1.38, -3.77, 1.28, 0.39, -0.28);
  for (const side of [-1, 1]) {
    const x = side * 5.15;
    oval(c, ink, x, 0.23, 1.36, 2.23);
    oval(c, "#24acaf", x - 0.27, 0.13, 1.05, 1.96);
    oval(c, mint, x - 0.49, 0.02, 0.72, 1.6);
  }
  // Wayfarers, bridge and reflections.
  c.translate(0.65, 0);
  box(c, ink, -4.5, -1.54, 8.94, 0.67, 0.27);
  for (const x of [-2.13, 2.13]) {
    box(c, ink, x - 1.87, -1.5, 3.74, 2.89, [0.42, 0.42, 1.32, 1.32]);
    oval(c, "#8498bf", x - 0.64, -0.26, 0.22, 0.84, 0.68);
    oval(c, "#536084", x + 0.08, -0.22, 0.12, 0.64, 0.68);
  }
  oval(c, "#c85121", 0.42, 2.43 + bounce * 0.49, 2.36, 1.02);
  oval(c, "#792d29", 0.42, 2.15 + bounce * 0.4, 2.25, 0.74);
  oval(c, "#ff8623", 0.55, 1.99, 2.87, 0.96);
  oval(c, "#ffba48", 0.34, 1.73, 2.42, 0.52);
  c.restore();
}

export function paintAchwegParty(c: Paint, seconds: number) {
  const { phase, bounce, lean, wave } = partyPose(seconds);
  c.save();
  c.translate(site.ridge[0], site.ridge[1]);
  oval(c, "#491f374d", 1.9, 2.45, 11.6, 2.41, -0.28);
  oval(c, "#ee941b", -0.63, -3, 5.75, 4.1);
  oval(c, "#ffca22", -0.85, -3.5, 5.48, 3.9);
  booth(c, bounce, lean);
  // One wing scratches the left record while the other waves above the stack.
  oval(c, "#ffbe1d", 6.27, -5.95 - wave, 1.52, 3.66, 0.87 - wave * 0.29);
  oval(c, "#ffe357", 6.5, -6.25 - wave, 1.27, 3.25, 0.87 - wave * 0.29);
  oval(c, "#f7a319", -3.92 + lean * 0.58, -1.73, 1.41, 2.26, 0.48);
  oval(c, "#ffe052", -4.07 + lean * 0.58, -1.99, 1.25, 2.16, 0.48);
  duck(c, bounce, lean);
  for (let i = 0; i < 4; i++) {
    const side = i % 2 ? 1 : -1;
    const t = (phase * 2 + i / 4) % 1;
    c.save();
    c.translate(side * (9 + 4.5 * t), -6.1 - side * 2 - 8.5 * t);
    c.rotate(side * (0.48 * t - 0.23));
    c.globalAlpha = Math.min(1, t * 7, (1 - t) * 5);
    const color = ["#fff7de", mint, "#ff7399", "#ffed74"][i];
    oval(c, color, -0.42, 0, 1.05, 0.73, -0.48);
    box(c, color, 0.07, -2.94, 0.46, 2.94, 0.2);
    oval(c, color, 0.97, -2.47, 1.01, 0.4, 0.49);
    c.restore();
  }
  c.restore();
}
