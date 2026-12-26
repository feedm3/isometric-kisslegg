type Brush = CanvasRenderingContext2D;
type Point = [number, number];

function path(c: Brush, ink: string, p: number[], width = 0) {
  c.beginPath();
  c.moveTo(p[0], p[1]);
  for (let i = 2; i < p.length; i += 2) c.lineTo(p[i], p[i + 1]);
  if (width) {
    c.strokeStyle = ink;
    c.lineWidth = width;
    c.stroke();
  } else {
    c.fillStyle = ink;
    c.fill();
  }
}

function oval(c: Brush, ink: string, x: number, y: number, r: number, h = r) {
  c.fillStyle = ink;
  c.beginPath();
  c.ellipse(x, y, r, h, 0, 0, Math.PI * 2);
  c.fill();
}

const cream = 0xffe6aa;
const gold = 0xf2a844;
const teal = 0x126276;
const red = 0xe23341;
const gores = [red, 0xfa5940, cream, cream, 0xc92246];
// Radius, height above the basket floor in metres, optional contrasting
// fabric up to the next seam. These measurements also define the shadow.
const profile = [
  [1.18, 5, 0x553237],
  [1.46, 5.85, gold],
  [1.58, 6],
  [2.4, 6.95],
  [3.58, 8.36],
  [4.93, 9.88],
  [6.31, 11.46],
  [7.45, 13.02, gold],
  [7.6, 13.3, cream],
  [7.72, 13.55, teal],
  [8.16, 14.55, teal],
  [8.41, 15.58, teal],
  [8.5, 16.54, teal],
  [8.47, 17.31, cream],
  [8.44, 17.56, gold],
  [8.4, 17.78],
  [8.13, 18.68],
  [7.63, 19.67],
  [6.9, 20.62],
  [5.82, 21.49],
  [4.59, 22.16],
  [3.29, 22.66],
  [2.24, 22.93, gold],
  [1.97, 22.98, teal],
  [1.49, 23.05, red],
  [0, 23.16],
];

function dye(color: number, light: number) {
  const tone = 0.74 + 0.29 * light;
  const tint = Math.max(0, light - 0.93) * 55;
  const channel = (part: number) => Math.round((part & 255) * tone + tint);
  return `rgb(${channel(color >> 16)},${channel(color >> 8)},${channel(color)})`;
}

// The white stork of Neues Schloss flies over a pair of lake waves.
// Follow the belt around the same 8.4 m radius as the sewn panels.
function embroidery(c: Brush) {
  const bend = (x: number) => 19.6 * (Math.sqrt(1 - (x / 32) ** 2) - 1);
  const sew = (color: string, points: number[], width = 0) =>
    path(
      c,
      color,
      points.map((v, i) => (i % 2 ? v - 27.1 + bend(points[i - 1]) : v)),
      width,
    );
  const feather = "#fff1c8";
  const black = "#18333e";
  for (const side of [-1, 1]) {
    c.save();
    c.scale(side, 1);
    for (const y of [-1, 1]) {
      const p = [];
      for (let i = 0; i <= 27; i++) {
        const x = 14 + i / 2;
        p.push(x, y + Math.sin((x - 14) * 0.8) * 0.78 - 0.0024 * i * i);
      }
      sew(y < 0 ? "#ffe39b" : "#6bb7b3", p, 0.61);
    }
    c.restore();
  }
  sew("#ffa351", [-3, 0.6, -12, 0.3, -12.8, 0.7], 0.35);
  sew("#ffa351", [-3, 1, -11.4, 1.45, -12, 2], 0.31);
  sew("#e3bb79", [0, -0.5, 1.1, -3.6, 4.7, -4.7, 3.6, -3.2, 4.5, -3.5, 2.4, -0.3]);
  sew(
    feather,
    [-6.6, 1.63, -3, -0.4, 2.4, -0.3, 5.6, -0.68, 7.3, -1.32, 7.2, 0.03, 1, 1.5, -1.3, 1.95],
  );
  sew(
    black,
    [-5.1, 0.8, -9.1, -3.76, -6.8, -3.13, -7, -4.48, -5, -3.5, -4.3, -4.78, -2, -3.59, 1.74, 0.13],
  );
  sew(
    feather,
    [
      -3.23, 0.97, -6.24, -2.13, -4.87, -1.81, -4.9, -2.8, -3.47, -2.17, -3.22, -3.49, -1.18, -3.05,
      2.7, 0.34,
    ],
  );
  sew("#ff8849", [7.64, -1.36, 12.62, -0.52, 7.48, -0.24]);
  oval(c, feather, 7.13, -28.4, 1.29, 0.9);
  oval(c, black, 7.69, -28.65, 0.28);
}

const iron = "#263239";
export function paintEnvelope(c: Brush) {
  c.save();
  c.lineJoin = c.lineCap = "round";
  for (const side of [-1, 1]) {
    path(c, iron, [2.7 * side, -8.38, 6 * side, -17.5], 0.21);
    path(c, "#574036", [1.26 * side, -8.3, 2.65 * side, -15], 0.14);
  }
  // Twenty inflated gores. Subdivide each at the ridges of the cloth
  // and project into the atlas camera, drawing from the far side forward.
  const ribs = Array.from({ length: 81 }, (_, j) => {
    const a = (j * Math.PI) / 40;
    const scallop = 1 - 0.0045 * ((j % 4) - 2) ** 2;
    const x = 3.8 * scallop * Math.sin(a);
    const y = 2.34 * scallop * Math.cos(a);
    return profile.map(([r, z]): Point => [x * r, y * r - 2.995 * z]);
  });
  const { a, b } = c.getTransform();
  const edge = Math.max(0.035, 1.24 / Math.hypot(a, b));
  for (let k = 0; k < 80; k++) {
    const j = k % 2 === 0 ? 40 + k / 2 : 40 - (k + 1) / 2;
    const a = ((j + 0.5) * Math.PI) / 40;
    const slope = (j % 4) - 1.5;
    const sun = 0.55 * Math.cos(a + slope * 0.1) - 0.35 * Math.sin(a + slope * 0.1);
    const fabric = gores[Math.floor(j / 4) % gores.length];
    for (let i = 0; i < profile.length - 1; i++) {
      const [r, z, trim] = profile[i];
      const [s, h] = profile[i + 1];
      const p = ribs[j][i],
        v = ribs[j + 1][i],
        q = ribs[j][i + 1];
      // The seam curves inward, so cull the actual cloth panel.
      if ((v[0] - p[0]) * (q[1] - p[1]) >= (v[1] - p[1]) * (q[0] - p[0])) continue;
      const dr = (s - r) / (h - z);
      const tone = (sun - dr) / Math.hypot(dr, 1) - Math.abs(slope) * 0.06;
      const color = dye(trim ?? fabric, tone);
      path(c, color, [...p, ...v, ...ribs[j + 1][i + 1], ...q]);
      c.closePath();
      c.strokeStyle = color;
      c.lineWidth = edge;
      c.stroke();
      if (j % 4 === 0) path(c, "#4a292839", [...p, ...q], 0.14);
      if (i === 13 || i === 23)
        path(c, "#fffcc599", [...p, (p[0] + v[0]) / 2, (p[1] + v[1]) / 2], 0.084);
    }
  }
  embroidery(c);
  c.restore();
}

export function paintBasket(c: Brush, heat: number, wave: number) {
  c.save();
  c.lineCap = c.lineJoin = "round";
  if (heat > 0) {
    c.save();
    c.globalAlpha *= heat;
    const glow = c.createRadialGradient(0, -13.65, 0.2, 0, -13.65, 4.1);
    glow.addColorStop(0, "#ffeb7b");
    glow.addColorStop(1, "#ff6d2100");
    c.fillStyle = glow;
    c.fillRect(-4.2, -17.86, 8.4, 8.4);
    const top = -11 - heat * 3.1;
    path(c, "#ff7d19", [
      -0.56,
      -8.9,
      -1.21,
      -11,
      -0.7,
      -10.71,
      0.12,
      top,
      0.5,
      -11.9,
      1.06,
      -12.2,
      0.61,
      -8.9,
    ]);
    path(c, "#fffbad", [-0.3, -9, -0.68, -10.96, 0.13, top + 0.65, 0.44, -10, 0.24, -9]);
    oval(c, "#65dbff", 0, -9.1, 0.36, 0.49);
    c.restore();
  }
  path(c, iron, [-2.85, -8.45, 2.71, -8.45, 3.97, -3.3], 0.27);
  path(c, iron, [-2.85, -8.45, -3.9, -3.5], 0.27);
  path(c, "#9fa590", [-3.96, -3.5, -2.91, -8.51, 2.69, -8.51], 0.084);
  path(c, "#482923", [-2.9, -8.4, -3.2, -7.16, -3.29, -6.18, -2.7, -6.14], 0.13);
  path(c, "#524038", [-1.12, -9.17, 1.12, -9.17, 0.77, -7.63, -0.83, -7.63]);
  for (let i = 0; i < 3; i++)
    path(c, "#dd8650", [-0.89, -8.11 - i * 0.38, 0.86, -8.11 - i * 0.38], 0.16);
  oval(c, iron, 0, -9.18, 1.15, 0.28);
  oval(c, heat > 0 ? "#ffcc58" : "#704034", 0, -9.22, 0.88, 0.18);
  path(c, "#673924", [-4.45, -4, 2.05, -5.88, 4.45, -2.7, -2.05, -0.82]);
  path(c, "#dfa151", [-4.45, -4, 2.05, -5.88, 4.45, -2.7], 0.29);
  const skin = "#ffb481";
  path(c, "#eed078", [3.87, -4.04, 3, -4], 0.21);
  oval(c, "#ffda88", 3, -4, 0.24);
  // Pilot in a peaked blue cap, passenger with a scarlet knit hat.
  for (const s of [-1, 1]) {
    const x = 1.46 * s;
    const y = -5.12 - 0.43 * s;
    const coat = s < 0 ? "#ffb32c" : "#1da4ac";
    oval(c, s < 0 ? "#d16422" : "#136477", x, y + 2.11, 1.05, 1.54);
    oval(c, coat, x - 0.18, y + 2.12, 0.83, 1.48);
    path(
      c,
      coat,
      [
        x,
        y + 1.38,
        x + s * 1.3,
        y + 1.95 - (s > 0 ? 1.36 * wave : 0),
        ...(s < 0 ? [-2.45, -1.7] : []),
      ],
      0.7,
    );
    path(c, "#463332", [x - 0.78, y + 0.98, x, y + 1.39, x + 0.76, y + 1.03], 0.25);
    path(c, "#ffe5ab", [x, y + 1.45, x, y + 2.7], 0.1);
    oval(c, "#59322e", x - 0.08, y - 0.06, 0.95, 1.02);
    oval(c, skin, x + s * 0.15, y + 0.18, 0.79, 0.82);
    for (const e of [-0.08, 0.61]) oval(c, iron, x + e * s, y + 0.25, 0.102, 0.14);
    oval(c, "#d96748", x - 0.31 * s, y + 0.52, 0.17, 0.09);
    if (s < 0) oval(c, "#543228", x - 0.25, y + 0.64, 0.41, 0.14);
    else path(c, "#ad3322", [x + 0.09, y + 0.62, x + 0.31, y + 0.71, x + 0.52, y + 0.6], 0.09);
    const hat = s < 0 ? "#1d455e" : "#d32741";
    oval(c, hat, x, y - 0.73, 0.97, 0.76);
    oval(c, s < 0 ? "#357296" : "#fa5b48", x + s * 0.15, y - 0.24, 1.02, 0.24);
    if (s > 0) oval(c, "#ffe4ab", x - 0.18, y - 1.49, 0.31);
    else oval(c, "#ffcc52", x - 0.24, y - 0.8, 0.22, 0.19);
  }
  const hx = 3.63 + 0.51 * Math.sin(wave * Math.PI);
  const hy = -3.43 - wave * 2.88;
  path(c, "#1da4ac", [2.76, -3.6 - wave * 1.36, hx, hy + 0.29], 0.62);
  oval(c, skin, hx, hy, 0.34, 0.45);
  oval(c, skin, hx - 0.32, hy + 0.04, 0.16, 0.2);
  // 1.9 × 1.5 m wicker basket, 1.12 m tall. Basket rim follows the
  // east and north axes of the map, with a tighter weave at the foot.
  for (const [x, y, dx, dy, dark] of [
    [-4.45, -4, 2.4, 3.18, 0],
    [-2.05, -0.82, 6.5, -1.88, 1],
  ]) {
    c.save();
    c.transform(dx, dy, 0, 3.35, x, y);
    c.fillStyle = dark ? "#af5a27" : "#d68e3f";
    c.fillRect(0, 0, 1, 1);
    c.fillStyle = dark ? "#e59d45" : "#ffd87a";
    for (let i = 0; i < 8; i++)
      for (let j = 0; j < 5; j++)
        c.fillRect(0.005 + j * 0.2 + (i % 2) * 0.044, i / 8 + 0.016, 0.15, 0.078);
    c.fillStyle = "#653219";
    c.fillRect(0, 0.89, 1, 0.11);
    c.restore();
  }
  for (const [x, y] of [
    [-4.45, -4],
    [-2.05, -0.82],
    [4.45, -2.7],
  ])
    path(c, "#5b3727", [x, y, x, y + 3.37], 0.32);
  path(c, "#552b26", [-4.45, -4, -2.05, -0.82, 4.45, -2.7], 0.64);
  path(c, "#ffb34e", [-4.45, -4.14, -2.05, -0.96, 4.45, -2.84], 0.19);
  for (const x of [-1.23, 3.54]) {
    const y = -1.41 - x * 0.29;
    path(c, "#652e1d", [x, y, x, y + 0.9], 0.69);
    oval(c, "#ffda88", x, y + 0.67, 0.15);
  }
  path(c, "#106777", [0.46, -3.76, 0.84, -2.8, 1.43, -1.95], 0.64);
  oval(c, skin, 1.51, -1.97, 0.41, 0.37);
  oval(c, skin, -2.45, -1.63, 0.41, 0.4);
  c.restore();
}
