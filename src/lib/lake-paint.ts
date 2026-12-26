import { crest, dart, tilt, type Wake } from "./lake-motion";

const circle = 2 * Math.PI;
type Brush = CanvasRenderingContext2D;

function disc(c: Brush, x: number, y: number, r: number, color: string) {
  c.beginPath();
  c.arc(x, y, r, 0, circle);
  c.fillStyle = color;
  c.fill();
}

// A dark trough and a broken sunlit lip. The trailing waves spread more
// slowly, leaving a clear centre as a pebble sinks below the surface.
function wave(c: Brush, phase: number, radius: number, strength: number) {
  if (phase < 0 || phase >= 1) return;
  c.save();
  c.scale(1, tilt);
  c.lineCap = "round";
  const extent = radius * Math.sqrt(0.018 + 0.96 * phase);
  c.globalAlpha = strength * (1 - phase ** 1.5);
  c.strokeStyle = "#316d7866";
  c.lineWidth = radius * 0.053;
  c.beginPath();
  c.arc(0, 0, extent * 0.96, 0.21, 4.8);
  c.stroke();
  c.strokeStyle = "#f4ffed";
  c.lineWidth = radius * (0.047 - 0.024 * phase);
  c.beginPath();
  c.arc(0, 0, extent, -0.5, 1.2);
  c.moveTo(extent * Math.cos(1.48), extent * Math.sin(1.48));
  c.arc(0, 0, extent, 1.48, 3.56);
  c.moveTo(extent * Math.cos(4.26), extent * Math.sin(4.26));
  c.arc(0, 0, extent, 4.26, 5.61);
  c.stroke();
  c.restore();
}

export function paintSplash(c: Brush, age: number, radius: number) {
  wave(c, age / 1.45, radius, 0.88);
  wave(c, (age - 0.18) / 1.58, radius * 0.78, 0.7);
  wave(c, (age - 0.4) / 1.6, radius * 0.56, 0.53);
  if (age >= 0.6) return;
  for (let i = 0; i < 7; i++) {
    const t = age / (0.4 + (i % 3) * 0.1);
    if (t >= 1) continue;
    const a = (i / 7) * circle;
    const x = t * Math.cos(a) * radius * 0.55;
    const y = t * Math.sin(a) * radius * 0.55 * tilt;
    const rise = 4 * (1 - t) * t * radius * (i % 2 ? 0.45 : 0.26);
    const size = radius * (0.05 - t * 0.022);
    disc(c, x, y, size * 0.8, "#26657950");
    disc(c, x, y - rise, size, "#d4f5ea");
    disc(c, x - size / 4, y - rise - size / 4, size * 0.54, "#fffde6");
  }
}

// Two broken sunlit lips, directed down the open-water corridor between
// the surface contact and the school. Keep the boats and swimmers clear.
export function paintWake(c: Brush, wake: Wake, strength: number) {
  const { dx, dy } = wake.contact;
  c.save();
  c.scale(1, tilt);
  c.translate(-dx / 2, -dy / 2);
  c.rotate(Math.atan2(dy, dx));
  c.lineCap = "round";
  for (const trailing of [false, true]) {
    const lip = crest(wake, trailing);
    if (!lip) continue;
    const { radius, alpha } = lip;
    c.globalAlpha = alpha * strength * (0.5 + 0.12 * wake.reach);
    const start = trailing ? -0.28 : -0.43;
    const end = trailing ? 0.25 : 0.35;
    const cut = trailing ? 0.05 : -0.12;
    c.strokeStyle = "#316d7866";
    c.lineWidth = 0.3;
    c.beginPath();
    c.arc(0, 0, radius - 0.28, start, end);
    c.stroke();
    c.strokeStyle = "#e9fff0";
    c.lineWidth = 0.22;
    c.beginPath();
    c.arc(0, 0, radius, start, cut);
    c.moveTo(radius * Math.cos(cut + 0.08), radius * Math.sin(cut + 0.08));
    c.arc(0, 0, radius, cut + 0.08, end);
    c.stroke();
  }
  c.restore();
}

// A school seen from above. Stagger the fish rather than putting them in
// rows. Each has a different tail beat and speed of recovery after a splash.
const shoal = [
  [-4.3, -1.7, 0.82],
  [-0.8, -3.2, 0.92],
  [2.4, -2.2, 0.75],
  [4.6, 0, 0.86],
  [-3.6, 1.4, 0.71],
  [-1, 3.2, 0.83],
  [2.4, 2.4, 0.98],
  [0, 0, 1.1],
];

function fish(c: Brush, beat: number, gold: boolean, flash: number, shine: number) {
  const turn = 0.3 * Math.sin(beat);
  const fin = gold ? "#cd6531" : "#296779";
  c.fillStyle = "#204e614a";
  c.beginPath();
  c.ellipse(-0.15, 0.44, 1.12, 0.43, 0, 0, circle);
  c.fill();
  c.fillStyle = fin;
  c.beginPath();
  c.moveTo(-0.63, 0);
  c.lineTo(-1.6, turn + 0.48);
  c.lineTo(-1.36, turn);
  c.lineTo(-1.64, turn - 0.48);
  c.closePath();
  c.moveTo(0.32, 0);
  c.lineTo(-0.35, 0.72);
  c.lineTo(-0.27, -0.72);
  c.fill();
  c.fillStyle = gold ? "#f7ab39" : "#397d8a";
  c.beginPath();
  c.moveTo(-1.21, turn * 0.48);
  c.bezierCurveTo(0.25, -0.78, 0.89, -0.49, 1.17, 0);
  c.bezierCurveTo(0.78, 0.54, 0.17, 0.69, -1.21, turn * 0.48);
  c.fill();
  c.fillStyle = gold ? "#ffde77" : "#b7e0d9";
  c.beginPath();
  c.ellipse(0.13, -0.13, 0.69 + 0.12 * shine, 0.19 + 0.06 * shine, 0, 0, circle);
  c.fill();
  if (shine) {
    const alpha = c.globalAlpha;
    c.globalAlpha *= shine;
    c.fillStyle = gold ? "#fff3b4" : "#f4fff5";
    c.fill();
    c.globalAlpha = alpha;
  }
  if (flash > 0) disc(c, -0.15, -0.15, flash * 0.16, "#fcffe8");
  disc(c, 0.74, -0.16, 0.09, "#203d45");
}

export function paintShoal(c: Brush, time: number, heading: number, scare: number, wake?: Wake) {
  c.save();
  c.scale(1, tilt);
  c.rotate(heading);
  const cycle = time * circle;
  for (const [i, [x, y, scale]] of shoal.entries()) {
    const gold = i === shoal.length - 1;
    const beat = cycle * (2 + (i % 3) / 2) + i * 7.5;
    const sway = Math.sin(cycle / 4 + i * 1.3);
    let swimX = x + 0.34 * sway;
    let swimY = y + 0.43 * Math.cos(cycle / 3 + i);
    let turn = 0.15 * sway + 0.07 * Math.cos(beat);
    if (scare > 0) {
      const scatter = scare * (gold ? 1.35 : 1);
      const direction = gold ? -1.05 : Math.atan2(y, x);
      swimX += scatter * 4.1 * Math.cos(direction);
      swimY += scatter * 4.1 * Math.sin(direction);
      turn += direction * scatter;
    }
    // A player's tap takes precedence. Blending instead of stacking also
    // keeps every tail inside the existing canvas during an overlap.
    const flee = wake && scare < 1 && dart(wake, x, y);
    if (flee) {
      swimX += flee.x * (1 - scare);
      swimY += flee.y * (1 - scare);
      turn += flee.turn * (1 - scare);
    }
    c.save();
    c.translate(swimX, swimY);
    c.rotate(turn);
    c.scale(scale, scale);
    c.globalAlpha = gold ? 0.96 : 0.78 + 0.15 * sway;
    fish(c, beat, gold, Math.sin(cycle / 2 + i), flee ? flee.shine * (1 - scare) : 0);
    c.restore();
  }
  c.restore();
  // A single rise to the surface, then quiet water until the next lap.
  wave(c, (time % 6) / 1.5, 4, 0.6);
}
