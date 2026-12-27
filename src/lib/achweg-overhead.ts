import { WORLD_LOOP_SECONDS } from "./map-clock";

export const OVERHEAD_WIDTH = 240;
export const OVERHEAD_HEIGHT = 180;

const tau = Math.PI * 2;
const palette = ["#ff806f", "#7ee9d3", "#ffd56d", "#d5a5ff", "#ffaece", "#7caaff"];
const skins = ["#f1bf98", "#b97956", "#ffd5a1", "#945e54", "#d08f6b", "#edba9f"];
const hair = ["#783d38", "#372837", "#986f47", "#382735", "#482c31", "#c06a44"];

export function paintOverhead(ctx: CanvasRenderingContext2D, seconds: number) {
  const t = ((seconds % WORLD_LOOP_SECONDS) + WORLD_LOOP_SECONDS) % WORLD_LOOP_SECONDS;
  const swell = (1 - Math.cos((tau * t) / 720)) / 2;

  function rect(color: string, x: number, y: number, w: number, h: number) {
    ctx.fillStyle = color;
    ctx.fillRect(x, y, w, h);
  }
  function dot(color: string, x: number, y: number, r: number) {
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.arc(x, y, r, 0, tau);
    ctx.fill();
  }
  function line(color: string, width: number, ...points: readonly [number, number][]) {
    ctx.strokeStyle = color;
    ctx.lineWidth = width;
    ctx.beginPath();
    for (const [i, [x, y]] of points.entries()) {
      if (i) ctx.lineTo(x, y);
      else ctx.moveTo(x, y);
    }
    ctx.stroke();
  }
  function ring(color: string, width: number, x: number, y: number, r: number) {
    ctx.strokeStyle = color;
    ctx.lineWidth = width;
    ctx.beginPath();
    ctx.arc(x, y, r, 0, tau);
    ctx.stroke();
  }
  function couch(x: number, y: number, vertical = false) {
    ctx.save();
    ctx.translate(x, y);
    if (vertical) ctx.rotate(Math.PI / 2);
    rect("#243843", -2, 1, 39, 19);
    rect("#448776", 0, 0, 35, 18);
    rect("#9cc8a6", 2, 2, 31, 4);
    for (let i = 0; i < 3; i++) rect("#6ba994", 3 + i * 10, 7, 9, 8);
    rect("#fad39d", 3, 10, 6, 5);
    rect("#ed9ba3", 25, 9, 6, 5);
    ctx.restore();
  }

  ctx.save();
  ctx.lineCap = "round";
  ctx.lineJoin = "round";
  rect("#282138", 0, 0, 240, 180);
  rect("#ab755e", 4, 4, 232, 172);
  for (let y = 5; y < 175; y += 7) {
    rect(y % 2 ? "#b48568" : "#c19370", 5, y, 230, 6);
    for (let x = 10 + ((y * 17) % 24); x < 234; x += 24) rect("#976449", x, y, 1, 6);
  }

  // Window reveals and warm brass in the perimeter. The footprint stays readable.
  for (const x of [18, 60, 106, 150, 195, 220]) {
    rect("#5d7291", x, 0, 13, 4);
    rect("#cadecb", x + 1, 1, 11, 1);
    rect("#cab18d", x - 1, 4, 15, 2);
  }
  for (const y of [19, 53, 89, 152]) {
    rect("#7292a7", 0, y, 4, 11);
    rect("#dfc59e", 4, y, 2, 11);
  }
  rect("#ead0a4", 206, 175, 16, 5);
  line("#f6dcb1", 1, [206, 174], [206, 161], [218, 172]);

  // Lounge, DJ booth and dining nook retain their own materials, even at phone scale.
  rect("#34595a", 9, 24, 53, 106);
  rect("#4d8377", 12, 27, 47, 100);
  for (let y = 32; y < 127; y += 9) line("#719a87", 1, [13, y], [58, y]);
  couch(14, 31);
  couch(29, 66, true);
  rect("#3f5552", 34, 101, 19, 17);
  rect("#d9ad79", 33, 99, 18, 15);
  for (const [x, y, color] of [
    [37, 104, "#ffbd76"],
    [44, 108, "#a26e9e"],
    [48, 102, "#dce3a2"],
  ] as const)
    dot(color, x, y, 1.8);
  rect("#e7a762", 188, 21, 43, 107);
  for (let y = 25; y < 125; y += 8)
    for (let x = 192; x < 227; x += 8) rect((x + y) % 16 === 1 ? "#d58a5b" : "#d99b60", x, y, 7, 7);
  rect("#734551", 213, 30, 16, 72);
  rect("#f4c493", 212, 27, 15, 73);
  for (let i = 0; i < 12; i++) {
    dot("#ffe5b9", 217 + (i % 2) * 5, 33 + i * 5.2, 2.8);
    dot(palette[i % 6], 217 + (i % 2) * 5, 33 + i * 5.2, 1.45);
  }
  for (const [x, y] of [
    [10, 12],
    [13, 151],
    [224, 13],
    [184, 155],
  ]) {
    dot("#815955", x, y, 5);
    dot("#4f815d", x - 2, y - 1, 3.8);
    dot("#7caf6c", x + 1, y + 1, 3.4);
    dot("#aaca73", x + 2, y - 3, 2.6);
  }
  rect("#6c5259", 69, 16, 112, 142);
  rect("#473854", 74, 20, 102, 136);
  for (let y = 43; y < 149; y += 12) {
    for (let x = 78; x < 169; x += 12) {
      rect((x + y) % 24 === 1 ? "#644876" : "#553e70", x, y, 11, 11);
    }
  }
  rect("#322841", 99, 24, 56, 16);
  rect("#92749b", 103, 26, 48, 10);
  for (const x of [111, 143]) {
    dot("#30253c", x, 31, 4.7);
    ring("#565271", 1, x, 31, 3);
    dot("#e0c3ff", x, 31, 1);
  }
  for (const x of [87, 164]) {
    rect("#32233c", x, 22, 8, 18);
    dot("#b999dc", x + 4, 28, 1.7);
    dot("#8b73ab", x + 4, 34, 2.5);
  }

  // Continuous light curves, not flashing tiles. Reflections orbit counter to the dancers.
  const beat = (tau * t) / 8;
  ctx.save();
  ctx.beginPath();
  ctx.rect(76, 42, 97, 109);
  ctx.clip();
  for (let i = 0; i < 3; i++) {
    const a = beat + (i * tau) / 3;
    ctx.globalAlpha = 0.27 + swell * 0.08;
    line(palette[(i * 2 + 1) % 6], 15, [127, 48], [127 + Math.sin(a) * 58, 124 + Math.cos(a) * 27]);
    const ripple = ((t * 5 + i * 13) % 40) / 40;
    ctx.globalAlpha = 0.64 * Math.sin(Math.PI * ripple);
    ring(palette[(i * 2 + 1) % 6], 1.6, 125, 97, 13 + ripple * 40);
  }
  ctx.globalAlpha = 0.88;
  for (let i = 0; i < 11; i++) {
    const a = -beat * 0.5 + (i * tau) / 11;
    dot(palette[i % 6], 125 + Math.cos(a) * 43, 97 + Math.sin(a) * 40, 1.4);
  }
  ctx.restore();

  function guest(x: number, y: number, i: number, turn: number, arm: number) {
    ctx.save();
    ctx.translate(x + 1.3, y + 2.2);
    dot("#29223689", 0, 0, 5);
    ctx.translate(-1.3, -2.2);
    ctx.rotate(turn);
    const color = palette[i % 6];
    const skin = skins[i % 6];
    line("#30263d", 2.7, [-2.2, 3.1], [-2.7 + arm, 5.8]);
    line("#30263d", 2.7, [2.2, 3.1], [2.7 - arm, 5.8]);
    line("#32243f", 8.5, [-2, 0], [2, 0]);
    line(color, 6.5, [-2, 0], [2, 0]);
    line(color, 2.7, [-4, 0], [-6.0, -arm * 1.6]);
    line(color, 2.7, [4, 0], [6.0, arm * 1.6]);
    dot(skin, -6.3, -arm * 1.65, 1.55);
    dot(skin, 6.3, arm * 1.65, 1.55);
    dot(skin, 0, -1.6, 3.1);
    dot(hair[i % 6], -0.5, -2.4, 2.55);
    ctx.restore();
  }

  for (let i = 0; i < 12; i++) {
    // At midday of the scene they form two rotating lines then converge onto one ring.
    const facing = (tau * t) / 24 + (i % 6) * (tau / 6) + (i >= 6 ? Math.PI / 6 : 0);
    const wave = (tau * t) / 4 - i * 0.73;
    const spread = (i >= 6 ? 34 : 18) + Math.sin((tau * t) / 12) * (3 + 5 * swell);
    const x = 125 + Math.cos(facing) * spread + Math.sin(wave) * 2.8;
    const y = 96 + Math.sin(facing) * spread + Math.cos(wave) * 3.4;
    guest(x, y, i, facing + Math.sin(wave) * 0.8, 2 + Math.sin(wave) * 2.4);
  }
  for (let i = 0; i < 7; i++) {
    const a = (tau * t) / 24 + i * 2.3;
    const x = i < 3 ? 32 + Math.sin(a) * 10 : 199 + Math.sin(a) * 5;
    const y = i < 3 ? 58 + i * 25 + Math.cos(a) * 9 : 48 + (i - 3) * 25 + Math.cos(a) * 9;
    guest(x, y, i + 12, -a + 0.6, Math.sin(a * 3) * 1.5);
  }
  guest(127 + Math.sin(beat) * 6, 39, 5, Math.PI + Math.sin(beat) * 0.28, Math.cos(beat * 2) * 2.8);

  // The host and their two guests cross the whole room, not just shuffle in place.
  for (let i = 0; i < 3; i++) {
    const a = (tau * t) / 48 + (i * tau) / 3;
    const x = 126 + Math.sin(a) * 72;
    const y = 157 + Math.cos(a * 2) * 7;
    guest(
      x,
      y,
      i + 3,
      Math.sin(a + Math.PI / 2) > 0 ? Math.PI / 2 : -Math.PI / 2,
      Math.sin(beat * 4 + i),
    );
  }

  if (t > 448 && t < 595) {
    const envelope = Math.sin((Math.PI * (t - 448)) / 147);
    for (let i = 0; i < 22; i++) {
      const a = i * 2.399 + beat * 0.19;
      const x = 124 + Math.sin(a) * (13 + i * 1.35);
      const y = 86 + Math.cos(a) * (10 + i * 1.5) + Math.sin(beat + i) * 6;
      ctx.globalAlpha = envelope * 0.85;
      line(palette[i % 6], 1.4, [x, y], [x + Math.sin(a + beat) * 2.4, y + 2]);
    }
  }
  ctx.restore();
}
