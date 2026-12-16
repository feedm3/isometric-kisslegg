import wall from "../data/spital-wall.json";
import { mapAsset, mapImage } from "./map-asset";
import { sceneDecor } from "./scene-decor";
import type { StreetScene } from "./street-sprites";

export async function spitalWall(pane: HTMLElement, signal: AbortSignal): Promise<StreetScene> {
  const [left, top, right, bottom] = wall.bounds;
  const base = mapImage();
  base.className = "scene-base-decor";
  base.alt = "";
  base.style.cssText = `left:${left}px;top:${top}px;width:${right - left}px;height:${bottom - top}px`;
  base.src = mapAsset("spital-wall/base.webp");
  await base.decode();
  signal.throwIfAborted();
  pane.append(base);
  const decor = sceneDecor(base, wall.tiles, 2, true);
  const paint: StreetScene = (_, view) => decor.select(view);
  paint.active = () => false;
  paint.hide = decor.hide;
  return paint;
}
