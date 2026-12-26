type Point = [number, number];
type Brush = CanvasRenderingContext2D;
export type GoosePose = {
  forwardX: number;
  forwardY: number;
  pitch: number;
  flap: number;
  tuck: number;
  bow: number;
  surprise: number;
  closed: boolean;
};

const elevation = (38 * Math.PI) / 180;
const tilt = Math.sin(elevation);
const lift = Math.cos(elevation);
const cream = "#fff8de";
const orange = "#f78133";

// Pitch around the shoulders, then turn in the ground plane. All three
// axes use native pixels (3.8 per metre) before the camera projection.
function frame(p: GoosePose) {
  const { forwardX: x, forwardY: y, pitch, tuck } = p;
  const c = Math.cos(pitch),
    s = Math.sin(pitch);
  const at = (ahead: number, across: number, up: number): Point => {
    const along = c * ahead - s * up;
    return [x * along + y * across, tilt * (y * along - x * across) - lift * (s * ahead + c * up)];
  };
  // Depth increases towards the camera. The two eyes and the bill turn
  // with the head when it swings around to collect the flower.
  const forward = y * lift * c + tilt * s,
    side = -x * lift,
    top = tilt * c - y * lift * s;
  const a = Math.cos(Math.PI * tuck),
    b = Math.sin(Math.PI * tuck);
  const neck = 2.4 - 1.52 * tuck;
  const rise = (1.05 + 0.3 * tuck - 1.1 * p.bow + 0.42 * p.surprise) / lift;
  const head = (u: number, v: number, h: number) =>
    at(neck + a * u - b * v, 0.2 * b + b * u + a * v, rise + h);
  const drop = (0.16 + 0.62 * tuck + 0.32 * p.bow) / lift;
  return {
    at,
    head,
    rise,
    side,
    top,
    forward,
    drop,
    face: a * forward + b * side,
    cheek: a * side - b * forward,
    behind: neck * forward + rise * top + 0.2 * b * side < 0,
    tip: head(1.2, 0, -drop),
  };
}

export function gooseBill(p: GoosePose): Point {
  return frame(p).tip;
}

function patch(c: Brush, color: string, ...points: Point[]) {
  c.beginPath();
  for (const point of points) c.lineTo(...point);
  c.closePath();
  c.fillStyle = color;
  c.fill();
}

function oval(c: Brush, color: string, [x, y]: Point, w: number, h: number, angle = 0) {
  c.beginPath();
  c.ellipse(x, y, w, h, angle, 0, 2 * Math.PI);
  c.fillStyle = color;
  c.fill();
}

export function paintGoose(c: Brush, p: GoosePose) {
  const { at, head, rise, side, top, forward, drop, face, cheek, behind, tip } = frame(p);
  const { flap } = p;
  c.save();
  const wing = (sign: number) => {
    // At full extension the span is 8.4 pixels. The elbow bends ahead
    // of the primaries, which fan out along the trailing edge.
    const spread = sign * 4.2 * Math.sqrt(1 - 0.72 * flap * flap);
    const height = 3.56 * flap;
    const feather = (ahead: number, reach: number) =>
      at(ahead, spread * reach, height * reach + 0.14);
    const shoulder = at(0.78, sign * 0.26, 0.2);
    const elbow = at(0.44, spread * 0.48, height * 0.48 + 0.5);
    const outer = feather(-0.74, 1);
    patch(
      c,
      "#484958",
      shoulder,
      elbow,
      outer,
      feather(-1.78, 1),
      feather(-1.46, 0.87),
      feather(-1.99, 0.82),
      feather(-1.57, 0.69),
      feather(-1.95, 0.6),
      at(-1.08, sign * 0.34, 0),
    );
    patch(
      c,
      "#b7afa2",
      shoulder,
      elbow,
      outer,
      feather(-1.07, 0.67),
      feather(-0.81, 0.33),
      at(-0.96, sign * 0.33, 0.12),
    );
    patch(c, "#eee9d9", shoulder, elbow, outer, feather(-0.13, 0.48), at(0.14, sign * 0.28, 0.28));
  };
  const bill = () => {
    const left = head(0.37, -0.27, 0.06),
      right = head(0.37, 0.27, 0.06);
    const rim = cheek > 0 ? 1 : -1;
    patch(
      c,
      "#d15726",
      left,
      head(0.39, 0.23 * rim, -0.4),
      head(1.05, 0.14 * rim, -drop - 0.1),
      tip,
      right,
    );
    patch(
      c,
      orange,
      left,
      head(1.08, -0.15, -drop + 0.07),
      tip,
      head(1.08, 0.15, -drop + 0.07),
      right,
    );
  };
  const crane = () => {
    c.beginPath();
    c.moveTo(...at(0.82, 0, 0));
    c.bezierCurveTo(...at(1.76, 0, -0.21), ...at(1.49, 0, rise - 0.15), ...head(0, 0, 0));
    c.lineCap = "round";
    c.lineWidth = 0.79;
    c.strokeStyle = "#c8c0af";
    c.stroke();
    c.lineWidth = 0.54;
    c.strokeStyle = cream;
    c.stroke();
    const rear = face < -0.24 && face * 1.2 < drop * top;
    if (rear) bill();
    oval(c, "#e2dac7", head(0, 0, 0), 0.69, 0.63);
    oval(c, cream, head(0, 0, 0.11), 0.66, 0.55);
    if (!rear) bill();
    for (const sign of [-1, 1]) {
      const visible = Math.min(1, 2.6 * (0.62 * face + sign * cheek + 0.11 * top));
      if (visible <= 0) continue;
      const eye = head(0.23, sign * 0.37, 0.37);
      oval(c, "#302e3a", eye, 0.14 * visible, p.closed ? 0.035 : 0.16);
      if (!p.closed && visible > 0.6) oval(c, cream, [eye[0] - 0.035, eye[1] - 0.05], 0.045, 0.045);
    }
  };

  // Both shoulders can sit behind the breast in a frontal view.
  const near = (sign: number) => sign * side + 0.12 * top > 0.35 * forward;
  for (const sign of [-1, 1]) {
    if (!near(sign)) wing(sign);
    patch(
      c,
      orange,
      at(-0.88, sign * 0.23, -0.29),
      at(-1.8, sign * 0.29, -0.52),
      at(-2.2, sign * 0.17, -0.62),
      at(-2.1, sign * 0.39, -0.72),
      at(-2.18, sign * 0.6, -0.78),
      at(-1.73, sign * 0.46, -0.66),
      at(-1.01, sign * 0.34, -0.47),
    );
  }
  patch(
    c,
    "#625d57",
    at(-0.85, -0.46, 0.12),
    at(-2.08, -0.33, 0.27),
    at(-2.08, 0.33, 0.27),
    at(-0.85, 0.46, 0.12),
  );
  if (behind) crane();
  // Project a long, round-breasted body. Looking down its axis leaves
  // the circular cross-section, even at the steepest part of the dive.
  const [u, v] = at(1, 0, 0);
  const angle = Math.atan2(v, u);
  const width = Math.sqrt(0.64 + 1.92 * (u * u + v * v));
  oval(c, "#aea797", [0, 0], width, 0.8, angle);
  oval(c, "#f2eee0", at(0.16, 0, 0.14), width * 0.88, 0.7, angle);
  for (const sign of [-1, 1]) if (near(sign)) wing(sign);
  if (!behind) crane();
  c.restore();
}
