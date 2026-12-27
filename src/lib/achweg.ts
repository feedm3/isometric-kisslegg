import site from "../data/achweg.json";
import setting from "../data/achweg-setting.json";
import { paintAchwegParty } from "./hausparty-art";
import { mapAsset, mapImage } from "./map-asset";
import type { StreetScene } from "./street-sprites";

export async function achwegRoofs(pane: HTMLElement, signal: AbortSignal): Promise<StreetScene> {
  function artwork(file: string, [left, top, right, bottom]: number[]) {
    const node = mapImage();
    node.src = mapAsset(`achweg/${file}.svg`);
    node.alt = "";
    node.className = "scene-base-decor";
    node.style.cssText = `pointer-events:none;left:${left}px;top:${top}px;width:${right - left}px;height:${bottom - top}px`;
    return node;
  }
  const ground = artwork("setting", setting.bounds);
  const roofs = artwork("roofs", site.bounds);
  await Promise.all([ground.decode(), roofs.decode()]);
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
  pane.append(ground, roofs, canvas);

  const backingDensity = Math.max(2, Math.floor(Math.sqrt(250_000 / (width * height))));
  let lastTime = -1;
  function releaseCanvas() {
    canvas.hidden = true;
    canvas.width = canvas.height = 0;
    lastTime = -1;
  }

  const paint: StreetScene = (seconds, view) => {
    ground.hidden = roofs.hidden = false;
    // Keep broad landscape detail without allocating a moving scene while
    // the camera is looking across the full surroundings or at a distant yard.
    const inset = view.padding ?? 0;
    const inView =
      view.right - inset > x &&
      view.left + inset < east &&
      view.bottom - inset > y &&
      view.top + inset < south;
    if ((view.targetScale ?? view.scale ?? 1) < 2.8 || !inView) {
      if (!canvas.hidden) releaseCanvas();
      return;
    }
    const density = Math.min(8, backingDensity, Math.max(2, Math.ceil(view.density ?? 2)));
    if (canvas.width !== width * density) {
      canvas.width = width * density;
      canvas.height = height * density;
      lastTime = -1;
    }
    canvas.hidden = false;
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
    ground.hidden = roofs.hidden = true;
    releaseCanvas();
  };
  signal.addEventListener(
    "abort",
    () => {
      paint.hide?.();
      ground.remove();
      roofs.remove();
      canvas.remove();
    },
    { once: true },
  );
  return paint;
}
