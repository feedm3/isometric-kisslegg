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
  canvas.setAttribute(
    "aria-label",
    "Vier Gäste feiern auf der Dachterrasse, zwei schauen aus den Fenstern.",
  );
  canvas.setAttribute("role", "img");
  canvas.style.cssText = `pointer-events:none;position:absolute;left:${x}px;top:${y}px;width:${width}px;height:${height}px`;
  const context = canvas.getContext("2d");
  if (!context) throw Error("Canvas unavailable");
  pane.append(ground, roofs, canvas);

  let density = 0;
  let lastTime = -1;
  function releaseCanvas() {
    canvas.hidden = true;
    canvas.width = canvas.height = density = 0;
    lastTime = -1;
  }

  const paint: StreetScene = (seconds, view) => {
    if (ground.hidden) ground.hidden = roofs.hidden = false;
    // The junction extends well beyond the roof.
    const inset = view.padding ?? 0;
    const inView =
      view.right - inset > x &&
      view.left + inset < east &&
      view.bottom - inset > y &&
      view.top + inset < south;
    if (!inView || (view.scale ?? 1) < 1.4) {
      if (!canvas.hidden) releaseCanvas();
      return;
    }
    // Keep the existing buffer throughout a gesture. A newly visible party
    // starts with the base art and sharpens once the camera settles.
    const target = view.density ?? 1;
    const settled = target > 16 ? 24 : Math.ceil(target / 4) * 4;
    const next = view.zooming ? density || 4 : settled;
    if (density !== next) {
      density = next;
      canvas.width = width * density;
      canvas.height = height * density;
      lastTime = -1;
    }
    if (canvas.hidden) canvas.hidden = false;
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
