import { paintSite, paintWorks } from "./fibre-art";
import { poseHold } from "./scene-visibility";
import type { StreetScene } from "./street-sprites";

export function fibreWorks(
  pane: HTMLElement,
  signal: AbortSignal,
  [x, y, right, bottom]: number[],
): StreetScene {
  const width = right - x,
    height = bottom - y;
  function layer(name: string) {
    const canvas = document.createElement("canvas");
    canvas.className = name;
    canvas.style.cssText = `position:absolute;left:${x}px;top:${y}px;width:${width}px;height:${height}px`;
    const context = canvas.getContext("2d");
    if (!context) throw Error("Canvas unavailable");
    canvas.dataset.mapActivity = pane.dataset.sceneId;
    canvas.setAttribute("role", "button");
    canvas.setAttribute("aria-label", pane.dataset.sceneTitle ?? "Glasfaserausbau am Löhleweg");
    canvas.tabIndex = -1;
    pane.append(canvas);
    return context;
  }
  const site = layer("fibre-site");
  const works = layer("fibre-works");
  let density = 0,
    previous = -1;
  const hide = () => {
    if (!density) return;
    for (const { canvas } of [site, works]) {
      canvas.hidden = true;
      canvas.width = canvas.height = 0;
    }
    density = 0;
  };
  const paint: StreetScene = (seconds, view) => {
    const pad = view.padding ?? 0;
    if (
      view.left + pad >= right ||
      view.top + pad >= bottom ||
      view.right - pad <= x ||
      view.bottom - pad <= y
    ) {
      hide();
      return;
    }
    const target = view.density ?? 1;
    const next = view.zooming
      ? density || 2
      : target <= 2
        ? 2
        : target <= 4
          ? 4
          : target <= 8
            ? 8
            : 12;
    if (density !== next) {
      density = next;
      for (const ctx of [site, works]) {
        ctx.canvas.hidden = false;
        ctx.canvas.width = width * density;
        ctx.canvas.height = height * density;
        ctx.setTransform(density, 0, 0, density, -x * density, -y * density);
        ctx.lineCap = ctx.lineJoin = "round";
      }
      paintSite(site);
      previous = -1;
    }
    if (
      seconds === previous ||
      (previous >= 0 && seconds > previous && seconds - previous < poseHold(view.scale ?? 1))
    )
      return;
    previous = seconds;
    works.clearRect(x, y, width, height);
    paintWorks(works, seconds);
    works.canvas.dataset.phase = seconds.toFixed(2);
  };
  paint.active = () => density > 0;
  paint.hide = hide;
  paint.unloadable = true;
  signal.addEventListener(
    "abort",
    () => {
      hide();
      site.canvas.remove();
      works.canvas.remove();
    },
    { once: true },
  );
  return paint;
}
