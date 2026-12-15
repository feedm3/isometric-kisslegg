import { groundPixels, sun } from "./cast-shadow";
import { type Gate, gateBox, gateState, levelCrossings as sites } from "./level-crossing-state";
import { groundOrder, type StreetScene, type View } from "./street-sprites";

const { left, top, width, height } = gateBox;
// Screen rise per metre of height: 3.8 px/m at 38° camera elevation.
const lift = 3.8 * Math.cos((38 * Math.PI) / 180);
const postHeight = 1;
const mastHeight = 2.6;
const raised = (82 * Math.PI) / 180;
const boomSteps = 28;

function gate(pane: HTMLElement, { x, y, order, inward, away, length }: Gate, road: string) {
  const canvas = document.createElement("canvas");
  canvas.className = "level-crossing";
  canvas.setAttribute("aria-hidden", "true");
  canvas.dataset.road = road;
  canvas.width = canvas.height = 1;
  canvas.style.width = `${width}px`;
  canvas.style.height = `${height}px`;
  canvas.style.transform = `translate(${x - left}px,${y - top}px)`;
  canvas.style.zIndex = groundOrder(order);
  canvas.hidden = true;
  pane.append(canvas);
  const context = canvas.getContext("2d");
  if (!context) throw new Error("Canvas unavailable");
  const ctx = context;
  let painted = "";

  // Metres towards the road, away from the track and above the ground.
  const at = (across: number, back: number, up: number) => {
    const [px, py] = groundPixels(
      inward[0] * across + away[0] * back,
      inward[1] * across + away[1] * back,
    );
    return [px, py - lift * up];
  };
  const shade = (across: number, back: number, up: number) => {
    const [px, py] = at(across, back, 0);
    const [sx, sy] = groundPixels(sun.east * up, sun.north * up);
    return [px + sx, py + sy];
  };
  function line(
    points: number[][],
    colour: string,
    thickness: number,
    cap: CanvasLineCap = "butt",
  ) {
    ctx.beginPath();
    for (const [px, py] of points) ctx.lineTo(px, py);
    ctx.strokeStyle = colour;
    ctx.lineWidth = thickness;
    ctx.lineCap = cap;
    ctx.stroke();
  }

  function paint(step: number, lit: boolean, amber: boolean, density: number) {
    if (canvas.width !== width * density) {
      canvas.width = width * density;
      canvas.height = height * density;
    }
    ctx.setTransform(density, 0, 0, density, left * density, top * density);
    ctx.clearRect(-left, -top, width, height);
    const angle = raised * (1 - step / boomSteps);
    const reach = Math.cos(angle);
    const rise = Math.sin(angle);
    const tip = [length * reach, postHeight + length * rise];
    // The signal mast stands a metre behind the barrier.
    const mast = 1.1;
    const shadow = "rgba(26, 30, 36, 0.24)";
    line(
      [shade(0, 0, 0), shade(0, 0, postHeight), shade(tip[0], 0, tip[1])],
      shadow,
      0.55,
      "round",
    );
    line([shade(-0.2, mast, 0), shade(-0.2, mast, mastHeight)], shadow, 0.5, "round");
    // Drive post with the counterweight arm behind the pivot.
    line([at(0, 0, 0), at(0, 0, postHeight + 0.1)], "#565d63", 1.5);
    line([at(0, 0, postHeight), at(-0.8 * reach, 0, postHeight - 0.8 * rise)], "#3f4549", 1.1);
    // Red and white bands of about half a metre.
    const bands = Math.max(4, Math.round(length / 0.5));
    for (let band = 0; band < bands; band++) {
      const from = (band / bands) * length;
      const to = ((band + 1) / bands) * length;
      line(
        [at(from * reach, 0, postHeight + from * rise), at(to * reach, 0, postHeight + to * rise)],
        band % 2 ? "#f3efe4" : "#c63a2f",
        0.62,
      );
    }
    // St Andrew's cross above the warning lamp, both facing the approaching driver.
    const [mx] = at(-0.2, mast, 0);
    line([at(-0.2, mast, 0), at(-0.2, mast, mastHeight)], "#7d858a", 0.5);
    const [, crossY] = at(-0.2, mast, mastHeight - 0.25);
    for (const lean of [-1, 1]) {
      line(
        [
          [mx - 1.9, crossY - lean * 1.05],
          [mx + 1.9, crossY + lean * 1.05],
        ],
        "#c63a2f",
        0.75,
      );
      line(
        [
          [mx - 1.3, crossY - lean * 0.72],
          [mx + 1.3, crossY + lean * 0.72],
        ],
        "#f7f4ea",
        0.75,
      );
    }
    const [, lampY] = at(-0.2, mast, mastHeight - 1.05);
    ctx.fillStyle = "#23272b";
    ctx.fillRect(mx - 0.95, lampY - 1.35, 1.9, 2.7);
    const light = amber ? "255, 178, 44" : "255, 64, 44";
    if (lit) {
      const glow = ctx.createRadialGradient(mx, lampY, 0.5, mx, lampY, 2.4);
      glow.addColorStop(0, `rgba(${light}, 0.7)`);
      glow.addColorStop(1, `rgba(${light}, 0)`);
      ctx.fillStyle = glow;
      ctx.fillRect(mx - 2.4, lampY - 2.4, 4.8, 4.8);
    }
    ctx.fillStyle = lit ? (amber ? "#ffb02c" : "#ff3b28") : "#5b2420";
    ctx.beginPath();
    ctx.arc(mx, lampY, 0.62, 0, 2 * Math.PI);
    ctx.fill();
  }

  return {
    hide() {
      if (canvas.hidden) return;
      canvas.hidden = true;
      canvas.width = canvas.height = 1;
      painted = "";
    },
    draw(lowered: number, lit: boolean, amber: boolean, view: View) {
      canvas.hidden = false;
      const density = Math.min(8, Math.max(2, Math.ceil(view.density ?? 1)));
      const step = Math.round(lowered * boomSteps);
      const key = `${step}/${lit && (amber ? "amber" : "red")}/${density}`;
      if (key === painted) return;
      painted = key;
      canvas.dataset.lowered = (step / boomSteps).toFixed(2);
      canvas.dataset.lit = String(lit);
      paint(step, lit, amber, density);
    },
  };
}

// Barriers repaint only when the boom moves or the lamp changes.
export function levelCrossings(pane: HTMLElement): StreetScene {
  const crossings = sites.map(({ spans, gates, road, bounds }) => ({
    spans,
    bounds,
    gates: gates.map((entry) => gate(pane, entry, road)),
  }));
  return Object.assign(
    (elapsed: number, view: View) => {
      for (const { spans, bounds, gates } of crossings) {
        const [west, north, east, south] = bounds;
        if (east < view.left || west > view.right || south < view.top || north > view.bottom) {
          for (const entry of gates) entry.hide();
          continue;
        }
        const { lowered, lit, amber } = gateState(spans, elapsed);
        for (const entry of gates) entry.draw(lowered, lit, amber, view);
      }
    },
    {
      hide() {
        for (const { gates } of crossings) for (const entry of gates) entry.hide();
      },
    },
  );
}
