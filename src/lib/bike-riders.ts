import routes from "../data/bikepark.json";
import { camera } from "../data/geometry.json";
import { bindActor } from "./map-actor";
import { fitWorldPeriod } from "./map-clock";
import type { StreetScene, View } from "./street-sprites";

const styles = [
  { route: 0, offset: 0.18, jersey: "#c75b37", helmet: "#ffdb87", backflip: true },
  { route: 0, offset: 0.68, jersey: "#377899", helmet: "#f7e9c2" },
  { route: 2, offset: 0.53, jersey: "#7b5898", helmet: "#f8b745" },
];

const lapSeconds = fitWorldPeriod(38);
// Distances along the traced circuits are in metres. Heights are native map pixels.
const jumps = [
  { route: 0, lip: 33, flight: 7.5, height: 12, trick: true },
  { route: 0, lip: 108, flight: 5, height: 6, trick: false },
  { route: 2, lip: 57, flight: 3.5, height: 6, trick: false },
];
const runUp = 2.4;
const lipHeight = 2.5;
// The 22 px square rotates about a point 5 px above the ground. Keep its
// full turning circle and the shadow below it inside the padded street view.
const riderRadius = Math.ceil(Math.SQRT2 * 11);
const maxLift = lipHeight + Math.max(...jumps.map((jump) => jump.height));
// Every heading and pedal stroke fits inside x=7.46…14.54, y=9.80…17.68.
// Crop the empty margins on whole native pixels, leaving room for antialiasing.
const crop = { left: 5, top: 8, size: 12 };
const wheel = Array.from({ length: 20 }, (_, i) => {
  const angle = (i * Math.PI) / 10;
  return [0.33 * Math.cos(angle), 0.35 + 0.33 * Math.sin(angle)];
});

function createRamps(pane: HTMLElement) {
  return jumps.map((jump) => {
    const route = routes[jump.route];
    const next = route.findIndex((point) => point[2] >= jump.lip);
    const [x, y, d] = route[next - 1];
    const [nx, ny, nd] = route[next];
    const dx = (nx - x) / (nd - d);
    const dy = (ny - y) / (nd - d);
    const canvas = document.createElement("canvas");
    canvas.className = "bike-ramp";
    canvas.setAttribute("aria-hidden", "true");
    canvas.style.left = `${x + dx * (jump.lip - d) - 10}px`;
    canvas.style.top = `${y + dy * (jump.lip - d) - 10}px`;
    const ctx = canvas.getContext("2d");
    pane.prepend(canvas);
    return (density: number) => {
      canvas.width = canvas.height = 20 * density;
      if (!ctx || !density) return;
      // Draw the dirt wedge once. Local x follows the approach, local y crosses the track.
      const length = Math.hypot(dx, dy);
      const wx = (-dy / length) * 3;
      const wy = (dx / length) * 3;
      const bx = -dx * runUp;
      const by = -dy * runUp;
      ctx.setTransform(density, 0, 0, density, 10 * density, 10 * density);
      ctx.fillStyle = "#98734d";
      ctx.beginPath();
      ctx.moveTo(bx - wx, by - wy);
      ctx.lineTo(-wx, -wy);
      ctx.lineTo(wx, wy);
      ctx.lineTo(bx + wx, by + wy);
      ctx.fill();
      ctx.fillStyle = "#a88055";
      ctx.beginPath();
      ctx.moveTo(-wx, -wy);
      ctx.lineTo(-wx, -wy - lipHeight);
      ctx.lineTo(wx, wy - lipHeight);
      ctx.lineTo(wx, wy);
      ctx.fill();
      ctx.fillStyle = "#c8a373";
      ctx.beginPath();
      ctx.moveTo(bx - wx, by - wy);
      ctx.lineTo(-wx, -wy - lipHeight);
      ctx.lineTo(wx, wy - lipHeight);
      ctx.lineTo(bx + wx, by + wy);
      ctx.fill();
    };
  });
}

function drawRider(
  ctx: CanvasRenderingContext2D,
  dx: number,
  dy: number,
  phase: number,
  jersey: string,
  helmet: string,
) {
  const density = ctx.canvas.width / crop.size;
  ctx.setTransform(density, 0, 0, density, -crop.left * density, -crop.top * density);
  ctx.clearRect(crop.left, crop.top, crop.size, crop.size);
  // Recover the ground heading before projecting a metre-sized bicycle.
  // Both hands and shoes use the same local coordinates as the bars and cranks.
  const [, , depth, height, scale] = camera;
  const length = Math.hypot(dx, dy / depth) || 1;
  const u = dx / length;
  const v = dy / depth / length;
  const near = u < 0 ? -1 : 1;
  type Point = [number, number];
  function at(along: number, across: number, z: number): Point {
    return [
      11 + scale * (along * u - across * v),
      16 + scale * (depth * (along * v + across * u) - height * z),
    ];
  }
  function line(color: string, width: number, ...points: Point[]) {
    ctx.beginPath();
    ctx.strokeStyle = color;
    ctx.lineWidth = width;
    ctx.lineJoin = ctx.lineCap = "round";
    ctx.moveTo(...points[0]);
    for (let i = 1; i < points.length; i++) ctx.lineTo(...points[i]);
    ctx.stroke();
  }
  function oval(color: string, center: Point, rx: number, ry: number) {
    ctx.beginPath();
    ctx.ellipse(...center, rx, ry, 0, 0, Math.PI * 2);
    ctx.fillStyle = color;
    ctx.fill();
  }
  const rubber = "#293b3a";
  const metal = "#a0a9a0";
  const rear = at(-0.56, 0, 0.35);
  const front = at(0.56, 0, 0.35);
  const seat = at(-0.17, 0, 0.81);
  const crank = at(0, 0, 0.32);
  const stem = at(0.41, 0, 0.99);
  const hip = at(-0.14, 0, 0.91);
  const shoulder = at(0.14, 0, 1.32);
  function leg(side: number) {
    const z = 0.34 + side * 0.15 * Math.sin(phase);
    const reach = 0.15 * side * Math.cos(phase);
    const pedal = at(reach, side * 0.15, z);
    const knee = at(0.17 + reach * 0.63, side * 0.16, 0.65 + (z - 0.34) * 0.67);
    line(metal, 0.17, crank, pedal);
    line(side === near ? "#394e61" : "#283948", 0.61, hip, knee, pedal);
    line("#ece2c3", 0.31, pedal, at(reach + 0.13, side * 0.15, z));
  }
  function arm(side: number) {
    const elbow = at(0.23, side * 0.29, 1.09);
    const hand = at(0.41, side * 0.27, 0.99);
    line(jersey, 0.59, shoulder, at(0.14, side * 0.19, 1.32), elbow);
    line("#c9906b", 0.42, elbow, hand);
    oval(rubber, hand, 0.27, 0.23);
  }

  leg(-near);
  for (const hub of [-0.56, 0.56]) {
    // Orthographic wheels tilt with the track and become edge-on head first.
    ctx.beginPath();
    for (const [along, z] of wheel) ctx.lineTo(...at(hub + along, 0, z));
    ctx.closePath();
    ctx.strokeStyle = rubber;
    ctx.lineWidth = 0.31;
    ctx.stroke();
    if (Math.abs(u) > 0.32) {
      line(metal, 0.09, at(hub - 0.32, 0, 0.35), at(hub + 0.32, 0, 0.35));
      line(metal, 0.09, at(hub, 0, 0.03), at(hub, 0, 0.67));
    }
  }
  line("#d89135", 0.32, rear, seat, crank, rear);
  line("#ecb742", 0.34, seat, stem, crank);
  line(rubber, 0.29, front, stem);
  line(rubber, 0.32, at(-0.29, 0, 0.82), at(-0.08, 0, 0.82));
  line(rubber, 0.25, at(0.41, -0.32, 0.99), at(0.41, 0.32, 0.99));
  arm(-near);
  leg(near);
  line("#344754", 1.26, hip, at(-0.05, 0, 1.01));
  line(jersey, 1.5, at(-0.04, 0, 1.06), shoulder);
  line("#eee3bf", 0.18, at(0.02, -0.18, 1.14), at(0.02, 0.18, 1.14));
  arm(near);
  oval("#644834", at(0.19, 0, 1.56), 0.64, 0.72);
  if (v > -0.76) {
    oval("#d49e79", at(0.28, 0, 1.54), 0.57, 0.62);
    if (v > -0.14) oval(rubber, at(0.36, near * 0.07, 1.56), 0.08, 0.09);
    if (v > 0.78) oval(rubber, at(0.36, -near * 0.07, 1.56), 0.08, 0.09);
  }
  oval(rubber, at(0.2, 0, 1.68), 0.82, 0.6);
  oval(helmet, at(0.2, 0, 1.71), 0.82, 0.61);
  line(helmet, 0.19, at(0.26, 0, 1.68), at(0.48, 0, 1.66));
  line(rubber, 0.13, at(0.09, near * 0.1, 1.82), at(0.23, near * 0.1, 1.85));
}

function bikeTrack(style: (typeof styles)[number]) {
  const route = routes[style.route];
  const length = route[route.length - 1][2];
  let segment = 0;
  return (elapsed: number) => {
    // Fixed lap phases keep riders apart where the two circuits approach each other.
    const distance = ((style.offset + elapsed / lapSeconds) % 1) * length;
    if (distance < route[segment][2]) segment = 0;
    while (segment + 2 < route.length && distance >= route[segment + 1][2]) segment++;
    const [x, y, d] = route[segment];
    const [nx, ny, nd] = route[segment + 1];
    const f = (distance - d) / (nd - d);
    const dx = nx - x;
    const dy = ny - y;
    return { groundX: x + dx * f, groundY: y + dy * f, dx, dy, distance, segment };
  };
}

export function bikeRiders(pane: HTMLElement): StreetScene {
  const ramps = createRamps(pane);
  const riders = styles.map((style, index) => {
    const shadow = document.createElement("span");
    shadow.className = "bike-shadow";
    shadow.hidden = true;
    pane.append(shadow);
    const canvas = document.createElement("canvas");
    canvas.className = "bike-rider";
    canvas.dataset.actor = `bikepark:${index + 1}`;
    // Keep the original rotation centre, focus box and hit coordinates.
    canvas.style.width = canvas.style.height = "22px";
    canvas.style.padding = `${crop.top}px ${crop.left}px ${22 - crop.top - crop.size}px`;
    canvas.width = canvas.height = 1;
    pane.append(canvas);
    const at = bikeTrack(style);
    bindActor(canvas, {
      pointAt(elapsed) {
        // Keep the ground in frame through a backflip.
        const { groundX, groundY } = at(elapsed);
        return [groundX, groundY];
      },
    });
    return {
      ...style,
      at,
      canvas,
      shadow,
      jumps: jumps.filter((jump) => jump.route === style.route),
      ctx: canvas.getContext("2d"),
      lastPose: -1,
    };
  });
  let lastBeat = -1;
  let sampledAt = 0;
  let previousView: View | undefined;
  let paintedDensity = 0;
  function draw(view: View, sameBeat: boolean) {
    for (const rider of riders) {
      const { groundX, groundY, dx, dy, distance, segment } = rider.at(sampledAt);
      const centreY = groundY - 5;
      if (
        groundX + riderRadius < view.left ||
        groundX - riderRadius > view.right ||
        centreY + riderRadius < view.top ||
        centreY - riderRadius - maxLift > view.bottom
      ) {
        if (!rider.canvas.hidden) rider.canvas.hidden = true;
        if (!rider.shadow.hidden) rider.shadow.hidden = true;
        continue;
      }
      if (rider.canvas.hidden) rider.canvas.hidden = false;
      else if (sameBeat) continue;
      const jump = rider.jumps.find(
        ({ lip, flight }) => distance >= lip - runUp && distance < lip + flight,
      );
      let lift = 0;
      let angle = 0;
      if (jump) {
        const t = (distance - jump.lip) / jump.flight;
        if (t < 0) {
          lift = lipHeight * (1 + (distance - jump.lip) / runUp);
        } else {
          lift = lipHeight * (1 - t) + 4 * jump.height * t * (1 - t);
          const turn =
            rider.backflip && jump.trick
              ? 360 * t * t * (3 - 2 * t)
              : 14 * Math.sin(2 * Math.PI * t);
          angle = -Math.sign(dx) * turn;
        }
        rider.shadow.style.transform = `translate3d(${groundX - 4}px,${groundY - 1.5}px,0) scale(${1 - lift / 40})`;
      }
      if (rider.shadow.hidden !== !jump) rider.shadow.hidden = !jump;
      rider.canvas.style.transform = `translate3d(${groundX - 11}px,${groundY - 16 - lift}px,0)${angle ? ` rotate(${angle}deg)` : ""}`;
      // Reuse the painted sprite between pedal strokes and throughout a jump.
      const pedal = jump ? 0 : Math.floor(distance * 1.72) % 4;
      const pose = segment * 4 + pedal;
      if (rider.ctx && pose !== rider.lastPose) {
        drawRider(rider.ctx, dx, dy, (pedal * Math.PI) / 2, rider.jersey, rider.helmet);
        rider.lastPose = pose;
      }
    }
  }
  function paint(elapsed: number, view: View) {
    const target = Math.max(1, Math.min(24, Math.ceil(view.density ?? 1)));
    // Scale existing artwork during a gesture. A newly revealed park
    // starts with enough samples to recognize the riders and ramps.
    const density = view.zooming ? Math.max(6, paintedDensity) : target;
    if (paintedDensity !== density) {
      for (const drawRamp of ramps) drawRamp(density);
      for (const rider of riders) {
        rider.canvas.width = rider.canvas.height = crop.size * density;
        rider.lastPose = -1;
      }
      paintedDensity = density;
      lastBeat = -1;
    }
    const beat = Math.floor(elapsed * 16);
    // Panning can uncover a rider between beats, including while paused.
    if (beat === lastBeat && view === previousView) return;
    if (beat !== lastBeat) sampledAt = elapsed;
    draw(view, beat === lastBeat);
    lastBeat = beat;
    previousView = view;
  }
  return Object.assign(paint, {
    hide() {
      if (!paintedDensity) return;
      for (const drawRamp of ramps) drawRamp(0);
      for (const rider of riders) rider.canvas.width = rider.canvas.height = 1;
      paintedDensity = 0;
    },
  });
}
