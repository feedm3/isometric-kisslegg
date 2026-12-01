import type * as Leaflet from "leaflet";
import atlas from "../data/atlas.json";
import { Traffic } from "./traffic";

export async function vehicleLayer(map: Leaflet.Map, signal: AbortSignal) {
  const { routes, step, columns, cell } = atlas.traffic;
  const sheet = new Image();
  sheet.src = "/map/cars.png";
  const [buffer] = await Promise.all([
    fetch("/map/traffic.bin", { signal }).then((response) => {
      if (!response.ok) throw new Error("Missing traffic poses");
      return response.arrayBuffer();
    }),
    sheet.decode(),
  ]);
  signal.throwIfAborted();
  const data = new DataView(buffer);
  if (buffer.byteLength !== routes.reduce((sum, r) => sum + r.length, 0) * 6)
    throw new Error("Incomplete traffic poses");
  const model = new Traffic(routes, step);
  const pane = map.createPane("traffic");
  pane.style.zIndex = "450";
  pane.style.pointerEvents = "none";
  const sprites = model.cars.map(() => {
    const node = document.createElement("canvas");
    node.width = node.height = cell;
    node.className = "vehicle";
    node.setAttribute("aria-hidden", "true");
    pane.append(node);
    const ctx = node.getContext("2d");
    if (!ctx) throw new Error("Canvas unavailable");
    return { node, ctx, last: -1 };
  });
  let timer: ReturnType<typeof setTimeout> | undefined;
  let previous = 0;
  let playing = false;
  function paint() {
    const scale = 2 ** (map.getZoom() - atlas.nativeZoom);
    const origin = map.latLngToLayerPoint([0, 0]);
    model.cars.forEach((car, index) => {
      const sprite = sprites[index];
      const route = routes[car.route];
      const offset = (route.offset + Math.floor(car.pose)) * 6;
      const x = data.getInt16(offset, true),
        y = data.getInt16(offset + 2, true);
      const frame = data.getUint16(offset + 4, true);
      sprite.node.style.transform = `translate(${origin.x + scale * (x - cell / 2)}px,${origin.y + scale * (y - cell / 2)}px) scale(${scale})`;
      // The nearer vehicle covers the farther one on overlapping opposing lanes.
      sprite.node.style.zIndex = String(y + atlas.height);
      sprite.node.style.opacity = String(
        Math.min(1, car.pose / 22, (route.length - car.pose) / 22),
      );
      if (sprite.last !== frame) {
        sprite.ctx.clearRect(0, 0, cell, cell);
        sprite.ctx.drawImage(
          sheet,
          (frame % columns) * cell,
          Math.floor(frame / columns) * cell,
          cell,
          cell,
          0,
          0,
          cell,
          cell,
        );
        sprite.last = frame;
      }
    });
  }
  function tick() {
    const now = performance.now();
    model.advance((now - previous) / 1000);
    previous = now;
    paint();
    timer = setTimeout(tick, 1000 / 24);
  }
  function townVisible() {
    const bounds = map.getPixelBounds();
    const scale = 2 ** (map.getZoom() - atlas.nativeZoom);
    const topLeft = bounds.getTopLeft(),
      bottomRight = bounds.getBottomRight();
    return (
      map.getZoom() >= 0.75 &&
      bottomRight.x > 0 &&
      bottomRight.y > 0 &&
      topLeft.x < atlas.width * scale &&
      topLeft.y < atlas.height * scale
    );
  }
  function schedule() {
    clearTimeout(timer);
    previous = performance.now();
    if (playing && !document.hidden && townVisible()) tick();
  }
  function hide() {
    pane.style.visibility = "hidden";
  }
  function show() {
    pane.style.visibility = townVisible() ? "" : "hidden";
    paint();
    schedule();
  }
  map.on("viewreset zoom", paint).on("zoomstart", hide).on("zoomend moveend", show);
  document.addEventListener("visibilitychange", schedule, { signal });
  signal.addEventListener(
    "abort",
    () => {
      clearTimeout(timer);
      map.off("viewreset zoom", paint).off("zoomstart", hide).off("zoomend moveend", show);
      pane.remove();
    },
    { once: true },
  );
  show();
  return (value: boolean) => {
    playing = value;
    schedule();
  };
}
