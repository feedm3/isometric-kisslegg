import site from "../data/achweg.json";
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

  // A small illustrated porch light marks the story at the selected roof.
  // The larger physical details are vector art, not more retained canvases.
  const light = document.createElement("canvas");
  light.className = "achweg-story-light";
  light.dataset.mapActivity = "hausparty-am-achweg";
  light.setAttribute("role", "button");
  light.setAttribute("aria-label", "Hausparty am Achweg entdecken");
  light.tabIndex = -1;
  const [x, y] = site.point;
  light.style.cssText = `position:absolute;left:${x - 3}px;top:${y - 3}px;width:6px;height:6px`;
  const context = light.getContext("2d");
  if (!context) throw Error("Canvas unavailable");
  pane.append(image, light);

  const paint: StreetScene = () => {
    if (light.width !== 48) {
      light.width = light.height = 48;
      context.fillStyle = "#492b37";
      context.beginPath();
      context.arc(24, 24, 19, 0, Math.PI * 2);
      context.fill();
      context.strokeStyle = "#fff1c8";
      context.lineWidth = 2.5;
      context.stroke();
      context.fillStyle = "#ffd687";
      context.fillRect(22, 14, 4, 20);
      context.fillRect(14, 22, 20, 4);
    }
    image.hidden = light.hidden = false;
  };
  paint.active = () => false;
  paint.unloadable = true;
  paint.hide = () => {
    image.hidden = light.hidden = true;
    light.width = light.height = 0;
  };
  signal.addEventListener(
    "abort",
    () => {
      paint.hide?.();
      image.remove();
      light.remove();
    },
    { once: true },
  );
  return paint;
}
