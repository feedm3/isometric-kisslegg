import { mapAsset, mapImage } from "./map-asset";
import type { View } from "./street-sprites";

export type DecorTile = { path: string; left: number; top: number; width: number; height: number };

export function sceneDecor(base: HTMLImageElement, tiles: DecorTile[], baseDensity: number) {
  const active = new Map<string, HTMLImageElement>();
  function ready() {
    base.hidden =
      active.size > 0 && [...active.values()].every((img) => img.complete && img.naturalWidth);
  }
  function hide() {
    for (const img of active.values()) img.remove();
    active.clear();
    base.hidden = false;
  }
  function select(view: View) {
    if ((view.density ?? 1) <= baseDensity) {
      hide();
      return;
    }
    const wanted = new Set<string>();
    const padding = view.padding ?? 0;
    for (const { path, left, top, width, height } of tiles) {
      if (
        left > view.right - padding ||
        left + width < view.left + padding ||
        top > view.bottom - padding ||
        top + height < view.top + padding
      )
        continue;
      wanted.add(path);
      if (active.has(path)) continue;
      const image = mapImage();
      image.className = "scene-decor-tile";
      image.alt = "";
      image.decoding = "async";
      image.style.cssText = `left:${left}px;top:${top}px;width:${width}px;height:${height}px`;
      image.onload = image.onerror = ready;
      image.src = mapAsset(path);
      active.set(path, image);
      base.after(image);
    }
    for (const [path, img] of active)
      if (!wanted.has(path)) {
        img.remove();
        active.delete(path);
      }
    ready();
  }
  return { select, hide };
}
