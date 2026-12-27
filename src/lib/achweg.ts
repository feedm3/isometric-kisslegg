import site from "../data/achweg.json";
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
  canvas.setAttribute("aria-label", "Fiktive Hausparty an Fenstern und Dachterrasse");
  canvas.setAttribute("role", "img");
  canvas.style.cssText = `pointer-events:none;position:absolute;left:${x}px;top:${y}px;width:${width}px;height:${height}px`;
  const context = canvas.getContext("2d");
  if (!context) throw Error("Canvas unavailable");
  pane.append(image, canvas);

  let lastTime = -1;
  const paint: StreetScene = (seconds, view) => {
    const density = Math.min(8, Math.max(2, Math.ceil(view.density ?? 2)));
    if (canvas.width !== width * density) {
      canvas.width = width * density;
      canvas.height = height * density;
      lastTime = -1;
    }
    image.hidden = canvas.hidden = false;
    if (seconds === lastTime) return;
    lastTime = seconds;
    context.setTransform(density, 0, 0, density, -x * density, -y * density);
    context.clearRect(x, y, width, height);
    paintAchwegParty(context, seconds);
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
