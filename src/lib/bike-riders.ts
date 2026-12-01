import * as L from "leaflet";
import atlas from "../data/atlas.json";
import routes from "../data/bikepark.json";
import { atlasPane } from "./atlas-pane";

const styles = [
  { route: 0, offset: 0.18, jersey: "#c75b37", helmet: "#ffdb87", backflip: true },
  { route: 0, offset: 0.68, jersey: "#377899", helmet: "#f7e9c2" },
  { route: 2, offset: 0.53, jersey: "#7b5898", helmet: "#f8b745" },
];

const lapSeconds = 38;
// Distances along the traced circuits are in metres. Heights are native map pixels.
const jumps = [
  { route: 0, lip: 33, flight: 7.5, height: 12, trick: true },
  { route: 0, lip: 108, flight: 5, height: 6, trick: false },
  { route: 2, lip: 57, flight: 3.5, height: 6, trick: false },
];
const runUp = 2.4;
const lipHeight = 2.5;

function drawRamps(pane: HTMLElement) {
  for (const jump of jumps) {
    const route = routes[jump.route];
    const next = route.findIndex((point) => point[2] >= jump.lip);
    const [x, y, d] = route[next - 1];
    const [nx, ny, nd] = route[next];
    const dx = (nx - x) / (nd - d);
    const dy = (ny - y) / (nd - d);
    const canvas = document.createElement("canvas");
    canvas.className = "bike-ramp";
    canvas.setAttribute("aria-hidden", "true");
    canvas.width = canvas.height = 40;
    canvas.style.left = `${x + dx * (jump.lip - d) - 10}px`;
    canvas.style.top = `${y + dy * (jump.lip - d) - 10}px`;
    const ctx = canvas.getContext("2d");
    if (!ctx) continue;
    // Draw the dirt wedge once. Local x follows the approach, local y crosses the track.
    const length = Math.hypot(dx, dy);
    const wx = (-dy / length) * 3;
    const wy = (dx / length) * 3;
    const bx = -dx * runUp;
    const by = -dy * runUp;
    ctx.setTransform(2, 0, 0, 2, 20, 20);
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
    pane.prepend(canvas);
  }
}

function drawRider(
  ctx: CanvasRenderingContext2D,
  dx: number,
  dy: number,
  phase: number,
  jersey: string,
  helmet: string,
) {
  ctx.setTransform(2, 0, 0, 2, 0, 0);
  ctx.clearRect(0, 0, 22, 22);
  const x = 11,
    y = 16;
  const length = Math.hypot(dx, dy) || 1;
  const u = dx / length,
    v = dy / length;
  const rear = [x - 3.2 * u, y - 2.4 * v],
    front = [x + 3.2 * u, y + 2.4 * v];
  function line(color: string, width: number, ...points: number[][]) {
    ctx.beginPath();
    ctx.strokeStyle = color;
    ctx.lineWidth = width;
    ctx.lineJoin = ctx.lineCap = "round";
    ctx.moveTo(points[0][0], points[0][1]);
    for (const [px, py] of points.slice(1)) ctx.lineTo(px, py);
    ctx.stroke();
  }
  for (const [px, py] of [rear, front]) {
    ctx.beginPath();
    ctx.ellipse(px, py - 1.7, 0.7 + 1.2 * Math.abs(u), 1.8, 0, 0, Math.PI * 2);
    ctx.strokeStyle = "#263a36";
    ctx.lineWidth = 0.8;
    ctx.stroke();
  }
  const seat = [x - u, y - 4.5];
  line(
    "#dca13f",
    0.85,
    [rear[0], rear[1] - 1.7],
    seat,
    [x, y - 2],
    [front[0], front[1] - 3.7],
    [front[0], front[1] - 1.7],
  );
  line("#344650", 1.15, seat, [x + 1.3 * u, y - 3.4], [x + Math.sin(phase) * u, y - 1.7]);
  line(jersey, 2.6, seat, [x + 0.5 * u, y - 7]);
  line("#bd896c", 1, [x + u, y - 6.7], [front[0], front[1] - 4.4]);
  ctx.beginPath();
  ctx.arc(x + 0.9 * u, y - 8.3, 1.45, 0, Math.PI * 2);
  ctx.fillStyle = "#c99877";
  ctx.fill();
  ctx.beginPath();
  ctx.arc(x + 0.9 * u, y - 8.6, 1.7, Math.PI, 2 * Math.PI);
  ctx.fillStyle = helmet;
  ctx.fill();
}

export function bikeRiders(map: L.Map, signal: AbortSignal) {
  const pane = atlasPane(map, "bike-riders", 445, signal);
  const park = L.latLngBounds(
    routes.flat().map(([x, y]) => map.unproject([x, y], atlas.nativeZoom)),
  );
  const riders = styles.map((style) => {
    const shadow = document.createElement("span");
    shadow.className = "bike-shadow";
    shadow.hidden = true;
    pane.append(shadow);
    const canvas = document.createElement("canvas");
    canvas.className = "bike-rider";
    canvas.setAttribute("aria-hidden", "true");
    canvas.width = canvas.height = 44;
    pane.append(canvas);
    const route = routes[style.route];
    return {
      ...style,
      canvas,
      shadow,
      jumps: jumps.filter((jump) => jump.route === style.route),
      ctx: canvas.getContext("2d"),
      route,
      length: route[route.length - 1][2],
      segment: 0,
      lastPose: -1,
    };
  });
  let elapsed = 0,
    previous = 0,
    playing = false;
  let timer: ReturnType<typeof setTimeout>;
  let rampsDrawn = false;
  function draw() {
    for (const rider of riders) {
      const { route } = rider;
      // Fixed lap phases keep riders apart where the two circuits approach each other.
      const distance = ((rider.offset + elapsed / lapSeconds) % 1) * rider.length;
      if (distance < route[rider.segment][2]) rider.segment = 0;
      while (rider.segment + 2 < route.length && distance >= route[rider.segment + 1][2])
        rider.segment++;
      const [x, y, d] = route[rider.segment],
        [nx, ny, nd] = route[rider.segment + 1];
      const f = (distance - d) / (nd - d);
      const groundX = x + (nx - x) * f;
      const groundY = y + (ny - y) * f;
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
          angle = -Math.sign(nx - x) * turn;
        }
        rider.shadow.style.transform = `translate3d(${groundX - 4}px,${groundY - 1.5}px,0) scale(${1 - lift / 40})`;
      }
      if (rider.shadow.hidden !== !jump) rider.shadow.hidden = !jump;
      rider.canvas.style.transform = `translate3d(${groundX - 11}px,${groundY - 16 - lift}px,0)${angle ? ` rotate(${angle}deg)` : ""}`;
      // Reuse the painted sprite between pedal strokes and throughout a jump.
      const pedal = jump ? 0 : Math.floor(distance * 1.72) % 4;
      const pose = rider.segment * 4 + pedal;
      if (rider.ctx && pose !== rider.lastPose) {
        drawRider(rider.ctx, nx - x, ny - y, (pedal * Math.PI) / 2, rider.jersey, rider.helmet);
        rider.lastPose = pose;
      }
    }
  }
  function tick() {
    const now = performance.now();
    elapsed += Math.min(0.18, (now - previous) / 1000);
    previous = now;
    draw();
    timer = setTimeout(tick, 1000 / 16);
  }
  function sync() {
    clearTimeout(timer);
    const visible = map.getZoom() >= 1.75 && map.getBounds().intersects(park);
    pane.style.visibility = visible ? "visible" : "hidden";
    if (!visible || document.hidden) return;
    if (!rampsDrawn) {
      drawRamps(pane);
      rampsDrawn = true;
    }
    previous = performance.now();
    if (playing) tick();
    else draw();
  }
  map.on("moveend zoomend", sync);
  document.addEventListener("visibilitychange", sync, { signal });
  signal.addEventListener(
    "abort",
    () => {
      map.off("moveend zoomend", sync);
      clearTimeout(timer);
    },
    { once: true },
  );
  sync();
  return (value: boolean) => {
    playing = value;
    sync();
  };
}
