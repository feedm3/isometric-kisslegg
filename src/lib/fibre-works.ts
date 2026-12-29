import { paintWorks } from "./fibre-art";
import { poseHold } from "./scene-visibility";
import type { StreetScene } from "./street-sprites";

export function fibreWorks(
  pane: HTMLElement,
  signal: AbortSignal,
  [x, y, right, bottom]: number[],
): StreetScene {
  const width = right - x,
    height = bottom - y;

  const canvas = document.createElement("canvas");
  canvas.className = "fibre-works";
  canvas.style.cssText = `position:absolute;left:${x}px;top:${y}px;width:${width}px;height:${height}px`;
  const context = canvas.getContext("2d");
  if (!context) throw Error("Canvas unavailable");
  canvas.dataset.mapActivity = pane.dataset.sceneId;
  canvas.setAttribute("role", "button");
  canvas.setAttribute(
    "aria-label",
    pane.dataset.sceneTitle ?? "Glasfaserausbau an der Herrenstraße",
  );
  canvas.tabIndex = -1;
  pane.append(canvas);
  const works = context;
  let density = 0,
    previous = -1;
  const hide = () => {
    if (!density) return;
    canvas.hidden = true;
    canvas.width = canvas.height = 0;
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
            : 20;
    if (density !== next) {
      density = next;
      canvas.hidden = false;
      canvas.width = width * density;
      canvas.height = height * density;
      works.setTransform(density, 0, 0, density, -x * density, -y * density);
      works.lineCap = works.lineJoin = "round";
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
      canvas.remove();
    },
    { once: true },
  );
  return paint;
}
