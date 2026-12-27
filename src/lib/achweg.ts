import site from "../data/achweg.json";
import { OVERHEAD_HEIGHT, OVERHEAD_WIDTH, paintOverhead } from "./achweg-overhead";
import { paintAchwegParty } from "./hausparty-art";
import { mapAsset, mapImage } from "./map-asset";
import type { StreetScene } from "./street-sprites";

export async function achwegRoofs(pane: HTMLElement, signal: AbortSignal): Promise<StreetScene> {
  const [left, top, right, bottom] = site.bounds;
  const image = mapImage();
  image.src = mapAsset("achweg/roofs.svg");
  image.alt = "";
  image.className = "scene-base-decor";
  image.style.cssText = `pointer-events:none;left:${left}px;top:${top}px;width:${right - left}px;height:${bottom - top}px`;
  await image.decode();
  signal.throwIfAborted();

  const [x, y, east, south] = site.partyBounds;
  const width = east - x;
  const height = south - y;
  const canvas = document.createElement("canvas");
  canvas.className = "achweg-party";
  canvas.setAttribute(
    "aria-label",
    "Fiktive animierte Hausparty mit Draufsicht, Fenstern und Dachterrasse",
  );
  canvas.setAttribute("role", "img");
  canvas.style.cssText = `pointer-events:none;position:absolute;left:${x}px;top:${y}px;width:${width}px;height:${height}px`;
  const context = canvas.getContext("2d");
  if (!context) throw Error("Canvas unavailable");
  pane.append(image, canvas);

  // Near the recognisable eaves, replace the roof centre with a top-down
  // illustration. The cutaway stays in the map and fits the surveyed house.
  const [nw, ne, , sw] = site.overhead;
  const room = [
    (ne[0] - nw[0]) / OVERHEAD_WIDTH,
    (ne[1] - nw[1]) / OVERHEAD_WIDTH,
    (sw[0] - nw[0]) / OVERHEAD_HEIGHT,
    (sw[1] - nw[1]) / OVERHEAD_HEIGHT,
    nw[0],
    nw[1],
  ] as const;
  const backingDensity = Math.max(2, Math.floor(Math.sqrt(250_000 / (width * height))));
  let lastTime = -1;
  let wasOpen = false;
  const paint: StreetScene = (seconds, view) => {
    const density = Math.min(8, backingDensity, Math.max(2, Math.ceil(view.density ?? 2)));
    const open = (view.targetScale ?? view.scale ?? 1) >= 3.8;
    if (canvas.width !== width * density) {
      canvas.width = width * density;
      canvas.height = height * density;
      lastTime = -1;
    }
    image.hidden = canvas.hidden = false;
    if (seconds === lastTime && open === wasOpen) return;
    wasOpen = open;
    lastTime = seconds;
    context.setTransform(density, 0, 0, density, -x * density, -y * density);
    context.clearRect(x, y, width, height);
    paintAchwegParty(context, seconds);
    if (open) {
      context.save();
      context.transform(...room);
      // The dark rim reads as the cut edge and separates the animation from
      // the adjoining terracotta and slate, without obscuring neighbouring roofs.
      context.shadowColor = "#30243488";
      context.shadowBlur = 1.15 * density;
      context.shadowOffsetY = 0.6 * density;
      context.fillStyle = "#342939";
      context.fillRect(0, 0, OVERHEAD_WIDTH, OVERHEAD_HEIGHT);
      context.shadowColor = "transparent";
      paintOverhead(context, seconds);
      context.strokeStyle = "#f4c593";
      context.lineWidth = 2.5;
      context.strokeRect(1.25, 1.25, OVERHEAD_WIDTH - 2.5, OVERHEAD_HEIGHT - 2.5);
      context.restore();
    }
    canvas.dataset.overhead = String(open);
    canvas.dataset.phase = seconds.toFixed(2);
  };
  paint.active = () => !canvas.hidden;
  paint.unloadable = true;
  paint.hide = () => {
    image.hidden = canvas.hidden = true;
    canvas.width = canvas.height = 0;
  };
  signal.addEventListener(
    "abort",
    () => {
      paint.hide?.();
      image.remove();
      canvas.remove();
    },
    { once: true },
  );
  return paint;
}
