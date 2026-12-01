import * as L from "leaflet";
import atlas from "../data/atlas.json";
import routes from "../data/bikepark.json";
import { atlasPane } from "./atlas-pane";

const styles = [
  { route: 0, offset: 0.18, jersey: "#c75b37", helmet: "#ffdb87" },
  { route: 0, offset: 0.68, jersey: "#377899", helmet: "#f7e9c2" },
  { route: 2, offset: 0.53, jersey: "#7b5898", helmet: "#f8b745" },
];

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
    const canvas = document.createElement("canvas");
    canvas.className = "bike-rider";
    canvas.setAttribute("aria-hidden", "true");
    canvas.width = canvas.height = 44;
    pane.append(canvas);
    const route = routes[style.route];
    return {
      ...style,
      canvas,
      ctx: canvas.getContext("2d"),
      route,
      length: route[route.length - 1][2],
      segment: 0,
    };
  });
  let elapsed = 0,
    previous = 0,
    playing = false;
  let timer: ReturnType<typeof setTimeout>;
  function draw() {
    for (const rider of riders) {
      const { route } = rider;
      // Fixed lap phases keep riders apart where the two circuits approach each other.
      const distance = ((rider.offset + elapsed / 46) % 1) * rider.length;
      if (distance < route[rider.segment][2]) rider.segment = 0;
      while (rider.segment + 2 < route.length && distance >= route[rider.segment + 1][2])
        rider.segment++;
      const [x, y, d] = route[rider.segment],
        [nx, ny, nd] = route[rider.segment + 1];
      const f = (distance - d) / (nd - d);
      rider.canvas.style.transform = `translate(${x + (nx - x) * f - 11}px,${y + (ny - y) * f - 16}px)`;
      if (rider.ctx)
        drawRider(rider.ctx, nx - x, ny - y, distance * 2.7, rider.jersey, rider.helmet);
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
