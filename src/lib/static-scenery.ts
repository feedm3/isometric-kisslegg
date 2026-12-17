import { mapAsset, mapImage } from "./map-asset";
import { type DecorTile, sceneDecor } from "./scene-decor";
import type { StreetScene } from "./street-sprites";

export async function staticScenery(
  pane: HTMLElement,
  signal: AbortSignal,
  directory: string,
  scene: { bounds: number[]; tiles: DecorTile[] },
): Promise<StreetScene> {
  const [left, top, right, bottom] = scene.bounds;
  const base = mapImage();
  base.className = "scene-base-decor";
  base.alt = "";
  base.style.cssText = `left:${left}px;top:${top}px;width:${right - left}px;height:${bottom - top}px`;
  base.src = mapAsset(`${directory}/base.webp`);
  await base.decode();
  signal.throwIfAborted();
  pane.append(base);
  const decor = sceneDecor(base, scene.tiles, 2, true);
  const paint: StreetScene = (_, view) => decor.select(view, scene.bounds);
  paint.active = () => false;
  paint.hide = decor.hide;
  return paint;
}
