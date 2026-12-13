import { mapAsset, mapImage } from "./map-asset";
import type { View } from "./street-sprites";

export type DecorTile = { path: string; left: number; top: number; width: number; height: number };

export function sceneDecor(
  base: HTMLElement,
  tiles: DecorTile[],
  baseDensity: number,
  translucent = false,
) {
  const active = new Map<string, HTMLImageElement>();
  const decoded = new WeakSet<HTMLImageElement>();
  const failed = new Set<string>();
  function ready() {
    base.hidden =
      active.size > 0 &&
      [...active.values()].every((img) =>
        translucent ? decoded.has(img) : img.complete && img.naturalWidth,
      );
    // Translucent scenery must never be composited over its own preview.
    if (translucent) for (const img of active.values()) img.hidden = !base.hidden;
  }
  function remove(img: HTMLImageElement) {
    img.onload = img.onerror = null;
    img.remove();
  }
  function hide() {
    for (const img of active.values()) remove(img);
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
    const visible = tiles.filter(
      ({ left, top, width, height }) =>
        left <= view.right - padding &&
        left + width >= view.left + padding &&
        top <= view.bottom - padding &&
        top + height >= view.top + padding,
    );
    if (visible.some(({ path }) => failed.has(path))) {
      hide();
      return;
    }
    for (const { path, left, top, width, height } of visible) {
      wanted.add(path);
      if (active.has(path)) continue;
      const image = mapImage();
      image.className = "scene-decor-tile";
      image.alt = "";
      image.decoding = "async";
      image.style.cssText = `left:${left}px;top:${top}px;width:${width}px;height:${height}px`;
      if (!translucent) image.onload = image.onerror = ready;
      image.src = mapAsset(path);
      active.set(path, image);
      base.after(image);
      if (translucent) {
        image.decode().then(
          () => {
            if (active.get(path) !== image) return;
            decoded.add(image);
            ready();
          },
          () => {
            if (active.get(path) !== image) return;
            failed.add(path);
            hide();
          },
        );
      }
    }
    for (const [path, img] of active)
      if (!wanted.has(path)) {
        remove(img);
        active.delete(path);
      }
    ready();
  }
  return {
    select,
    hide() {
      // Retry transient failures only when the scene leaves and re-enters view.
      failed.clear();
      hide();
    },
  };
}
