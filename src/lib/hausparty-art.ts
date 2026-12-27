export const HAUSPARTY_WIDTH = 480;
export const HAUSPARTY_HEIGHT = 320;

type Point = readonly [number, number, number?];
type Palette = readonly [string, string, string];
const tau = Math.PI * 2;

export const hauspartyChapters = [
  { start: 0, label: "Die ersten Gäste" },
  { start: 120, label: "Die Tanzfläche füllt sich" },
  { start: 300, label: "Alle auf die Tanzfläche" },
  { start: 454, label: "Konfettifinale" },
  { start: 598, label: "Ausklang am Buffet" },
] as const;

function transition(t: number, from: number, to: number) {
  const u = Math.max(0, Math.min(1, (t - from) / (to - from)));
  return u * u * (3 - 2 * u);
}
const guests = [
  ["#f87169", "#f0bb83", "#553027"],
  ["#4ed2bd", "#af7252", "#2d2327"],
  ["#ffcf68", "#e7a573", "#45302e"],
  ["#bd8be9", "#6f443b", "#251c20"],
  ["#f99cb4", "#efbd96", "#75432c"],
  ["#7daaf6", "#9d5a3f", "#261e28"],
] as const;

export function drawHausparty(ctx: CanvasRenderingContext2D, seconds: number) {
  const t = ((seconds % 720) + 720) % 720;
  const phase = t / 720;
  const energy = 0.48 - 0.42 * Math.cos(tau * phase);
  const confetti = Math.max(0, Math.sin((Math.PI * (t - 454)) / 144)) * Number(t > 454 && t < 598);

  function project([x, y, z = 0]: Point) {
    return [117 + x - y * 0.54, 95 + x * 0.264 + y * 0.54 - z] as const;
  }
  function poly(color: string, ...points: Point[]) {
    ctx.fillStyle = color;
    ctx.beginPath();
    points.forEach((point, index) => {
      const [x, y] = project(point);
      if (index) ctx.lineTo(x, y);
      else ctx.moveTo(x, y);
    });
    ctx.closePath();
    ctx.fill();
  }
  function box(x: number, y: number, w: number, d: number, h: number, colors: Palette, z = 0) {
    const right = x + w;
    const front = y + d;
    const top = z + h;
    poly(colors[1], [x, front, z], [right, front, z], [right, front, top], [x, front, top]);
    poly(colors[2], [right, y, z], [right, front, z], [right, front, top], [right, y, top]);
    poly(colors[0], [x, y, top], [right, y, top], [right, front, top], [x, front, top]);
  }
  function oval(color: string, x: number, y: number, z: number, w: number, h: number) {
    const [px, py] = project([x, y, z]);
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.ellipse(px, py, w, h, 0.2, 0, tau);
    ctx.fill();
  }
  function line(color: string, width: number, ...points: Point[]) {
    ctx.strokeStyle = color;
    ctx.lineWidth = width;
    ctx.beginPath();
    points.forEach((point, index) => {
      const [x, y] = project(point);
      if (index) ctx.lineTo(x, y);
      else ctx.moveTo(x, y);
    });
    ctx.stroke();
  }

  ctx.save();
  ctx.clearRect(0, 0, HAUSPARTY_WIDTH, HAUSPARTY_HEIGHT);
  ctx.lineJoin = "round";
  ctx.lineCap = "round";
  poly("#15121c44", [0, 8, -23], [337, 8, -23], [337, 183, -23], [0, 183, -23]);
  box(0, 0, 320, 178, 15, ["#af7c55", "#74483d", "#513444"], -15);
  for (let y = 0; y < 178; y += 9) {
    poly(
      y % 18 === 0 ? "#ab7555" : "#b8825c",
      [0, y],
      [320, y],
      [320, Math.min(178, y + 8.5)],
      [0, Math.min(178, y + 8.5)],
    );
    for (let x = (y * 17) % 43; x < 320; x += 43) {
      line("#825741", 0.5, [x, y], [x, Math.min(178, y + 8.5)]);
    }
  }

  // The cut side sits behind the figures; open edges show the thickness of the floor.
  box(0, 0, 320, 5, 65, ["#eac898", "#705169", "#4d3650"]);
  box(0, 0, 6, 178, 65, ["#eac898", "#3b324e", "#865872"]);
  for (const x of [19, 108, 198, 281]) {
    poly("#392c48", [x, 5, 20], [x + 25, 5, 20], [x + 25, 5, 56], [x, 5, 56]);
    poly("#7496b4", [x + 3, 5, 23], [x + 22, 5, 23], [x + 22, 5, 53], [x + 3, 5, 53]);
    line("#b4dbd3", 1.4, [x + 6, 5, 44], [x + 19, 5, 50]);
    line("#392c48", 1.1, [x + 12, 5, 23], [x + 12, 5, 53]);
    line("#392c48", 1.1, [x + 3, 5, 38], [x + 22, 5, 38]);
  }
  for (const y of [29, 86, 141]) {
    poly("#47344d", [6, y, 24], [6, y + 20, 24], [6, y + 20, 49], [6, y, 49]);
    poly("#d3a56a", [6, y + 3, 28], [6, y + 17, 28], [6, y + 17, 45], [6, y + 3, 45]);
    line("#985664", 2, [6, y + 5, 32], [6, y + 9, 41], [6, y + 14, 33]);
  }
  for (let i = 0; i < 29; i++) {
    const x = 14 + i * 10.3;
    const z = 59 - 7 * Math.sin(((i % 7) * Math.PI) / 7);
    if (i) {
      const previous = 59 - 7 * Math.sin((((i - 1) % 7) * Math.PI) / 7);
      line("#433248", 0.8, [x - 10.3, 6, previous], [x, 6, z]);
    }
    const color = ["#ffd183", "#f48eb4", "#82e4d4"][i % 3];
    oval(color, x, 6, z - 2, 2.2, 2.8);
  }

  // Emerald lounge, violet dance floor and ochre buffet form three distinct rooms.
  poly("#396260", [13, 61], [97, 61], [97, 163], [13, 163]);
  poly("#5f8980", [19, 67], [91, 67], [91, 157], [19, 157]);
  for (let y = 73; y < 152; y += 13) line("#77a095", 1.3, [20, y], [90, y]);
  for (let x = 105; x < 232; x += 15) {
    for (let y = 60; y < 150; y += 15) {
      const light = (x + y) % 30 === 0;
      const flash = Math.sin(tau * (t / 8 + (x + y) / 175)) > 1 - energy;
      poly(
        flash ? (light ? "#d983b5" : "#716ece") : light ? "#674d84" : "#503e70",
        [x, y],
        [x + 14.5, y],
        [x + 14.5, y + 14.5],
        [x, y + 14.5],
      );
    }
  }
  poly("#d89d55", [249, 62], [313, 62], [313, 165], [249, 165]);
  poly("#c08751", [254, 67], [308, 67], [308, 160], [254, 160]);
  for (let y = 73; y < 155; y += 10) line("#dea669", 1, [256, y], [306, y]);

  const teal = ["#68a89c", "#326969", "#275858"] as const;
  const rose = ["#da8d92", "#9f5768", "#704758"] as const;
  const wood = ["#d9aa76", "#885b4f", "#65444b"] as const;
  const ink = ["#5d4c73", "#3f324f", "#2a273c"] as const;

  box(13, 76, 14, 63, 13, teal);
  box(10, 74, 6, 67, 25, teal);
  box(12, 74, 21, 8, 18, teal);
  box(12, 134, 21, 7, 18, teal);
  for (let y = 84; y <= 128; y += 11) box(17, y, 10, 8, 4, y % 2 ? rose : teal, 13);
  box(35, 29, 43, 16, 11, rose);
  box(33, 25, 47, 7, 22, rose);
  box(22, 56, 9, 9, 7, wood);
  oval("#f8eab9", 26, 60, 19, 7, 4);
  line("#eac18a", 1.5, [26, 60, 7], [26, 60, 17]);
  box(62, 99, 22, 24, 9, wood);
  for (let i = 0; i < 4; i++)
    oval(["#efe0ab", "#e7848a"][i % 2], 67 + i * 4, 105 + i * 3, 10, 2.5, 1.7);

  box(140, 21, 70, 19, 6, ink);
  box(155, 25, 39, 11, 12, ink, 6);
  for (const x of [159, 181]) {
    oval("#211e31", x + 5, 30, 18.2, 4.5, 2.7);
    oval("#a985e8", x + 5, 30, 18.4, 1, 0.7);
  }
  for (const x of [138, 202]) {
    box(x, 21, 8, 11, 30, ink);
    oval("#262036", x + 5, 33, 20, 2.7, 3.8);
    oval("#997cb9", x + 5, 33, 25, 1.5, 1.6);
  }
  box(249, 17, 60, 14, 16, wood);
  box(297, 35, 15, 59, 15, wood);
  for (let i = 0; i < 12; i++) {
    const color = ["#f3d996", "#d47071", "#75a787", "#f5ae6a"][i % 4];
    oval("#f7dcb2", 252 + i * 4.6, 23 + (i % 2) * 4, 16.3, 2.6, 1.7);
    oval(color, 252 + i * 4.6, 23 + (i % 2) * 4, 17, 1.5, 0.9);
  }
  for (let i = 0; i < 6; i++) {
    box(
      303,
      40 + i * 7.5,
      3.8,
      3.8,
      4.3 + (i % 2) * 2,
      [i % 2 ? "#f5c168" : "#8cccbc", "#995c54", "#704151"],
      15,
    );
  }
  for (const [x, y] of [
    [11, 155],
    [305, 143],
    [232, 21],
    [89, 15],
  ]) {
    box(x, y, 8, 8, 8, wood);
    oval("#416c59", x + 2, y + 5, 13, 5, 4);
    oval("#598c6d", x + 5, y + 3, 17, 5, 4);
    oval("#83ab69", x + 7, y + 5, 20, 3, 3);
  }

  // Loose floor choreography grows from arrivals to an ensemble, then disperses.
  const orbit = [
    [123, 80],
    [145, 110],
    [167, 95],
    [191, 77],
    [214, 110],
    [178, 139],
    [129, 130],
    [208, 142],
    [226, 85],
    [155, 146],
    [182, 63],
    [117, 102],
  ];
  const people = orbit.map(([x, y], i) => {
    const a = i * 1.97 + (tau * t) / (i % 2 ? 40 : 60);
    const dance = Math.max(0, Math.min(1, energy * 1.8 + (i % 4) * 0.13));
    const arrival = transition(t, 12 + i * 11, 97 + i * 11);
    const departure = transition(t, 591 + i * 6, 647 + i * 6);
    const floor = arrival * (1 - departure);
    const loungeX = i < 6 ? 42 + (i % 3) * 13 : 263 + (i % 3) * 10;
    const loungeY = 58 + (i % 6) * 16;
    return {
      x: loungeX + (x - loungeX) * floor + Math.sin(a) * (4 + 8 * dance * floor),
      y: loungeY + (y - loungeY) * floor + Math.cos(a) * (3 + 5 * dance * floor),
      i,
      dance: dance * floor,
    };
  });
  for (let i = 0; i < 10; i++) {
    const a = i * 1.7 + (tau * t) / 120;
    people.push({
      x: (i < 5 ? 43 + i * 9 : 264 + (i % 3) * 9) + Math.sin(a) * 6,
      y: (i < 5 ? 54 + (i % 2) * 85 : 48 + (i % 5) * 23) + Math.cos(a) * 7,
      i: i + 12,
      dance: 0.18,
    });
  }
  people.push({ x: 174, y: 17, i: 23, dance: 0.8 });
  people.sort((a, b) => a.x * 0.264 + a.y * 0.54 - b.x * 0.264 - b.y * 0.54);
  for (const { x, y, i, dance } of people) {
    const [shirt, skin, hair] = guests[i % guests.length];
    const beat = (t * tau) / (i % 2 ? 4 : 5) + i * 0.9;
    const step = Math.sin(beat) * dance;
    const bounce = (1 + Math.cos(beat * 2)) * dance;
    oval("#30233562", x, y, 0.4, 5, 2.3);
    line("#302a42", 2.3, [x - 3 - step, y + 1], [x - 1.8, y, 6 + bounce]);
    line("#3f3550", 2.3, [x + 2 + step, y - 1], [x + 1.5, y, 6 + bounce]);
    line(shirt, 5, [x, y, 6 + bounce], [x + step, y, 12 + bounce]);
    line(skin, 1.8, [x - 1, y, 10 + bounce], [x - 4.5, y + 1, 8 + bounce + step * 4]);
    line(skin, 1.8, [x + 1, y, 10 + bounce], [x + 4.5, y - 1, 8 + bounce - step * 4]);
    oval(skin, x + step, y, 14 + bounce, 2.45, 2.7);
    oval(hair, x + step - 0.4, y - 0.6, 16 + bounce, 2.45, 1.6);
  }

  // A mirrored ball picks up the floor colours. All motion has an exact seam.
  line("#e9bfeb", 0.7, [174, 76, 69], [174, 76, 59]);
  oval("#bba0d6", 174, 76, 54, 7, 7);
  for (let i = 0; i < 8; i++) {
    const a = tau * (i / 8 + t / 30);
    oval(
      i % 2 ? "#f6d2f0" : "#8279a8",
      174 + Math.cos(a) * 4.7,
      76,
      54 + Math.sin(a) * 4.7,
      1.25,
      1.05,
    );
  }
  for (let i = 0; i < 30; i++) {
    const a = i * 2.399 + (tau * t) / 24;
    if (confetti <= 0) break;
    ctx.globalAlpha = confetti * 0.9;
    oval(
      guests[i % 6][0],
      174 + Math.cos(a) * (10 + i * 2.35),
      94 + Math.sin(a) * (8 + i * 1.45),
      10 + ((i * 11 + t * 7) % 40),
      1.45,
      0.85,
    );
  }
  ctx.restore();
}
