import { mapAsset, mapImage } from "./map-asset";
import type { View } from "./street-sprites";

export type DecorTile = { path: string; left: number; top: number; width: number; height: number };

// Cut non-overlapping tile rectangles out of a translucent preview. Return
// to the same corner after each hole, so the connecting edges cancel out.
// Percentages follow the pane's CSS zoom on touch WebKit.
function previewClip([x, y, right, bottom]: number[], tiles: DecorTile[]) {
  const points = ["0 0", "100% 0", "100% 100%", "0 100%", "0 0"];
  for (const { left, top, width, height } of tiles) {
    const l = `${((left - x) * 100) / (right - x)}%`;
    const r = `${((left + width - x) * 100) / (right - x)}%`;
    const t = `${((top - y) * 100) / (bottom - y)}%`;
    const b = `${((top + height - y) * 100) / (bottom - y)}%`;
    points.push(`${l} ${t}`, `${r} ${t}`, `${r} ${b}`, `${l} ${b}`, `${l} ${t}`, "0 0");
  }
  return `polygon(evenodd, ${points.join(",")})`;
}

export function sceneDecor(
  initialBase: HTMLElement,
  tiles: DecorTile[],
  baseDensity: number,
  translucent = false,
) {
  let base = initialBase;
  const active = new Map<string, HTMLImageElement>();
  const decoded = new WeakSet<HTMLImageElement>();
  const failed = new Set<string>();
  let clip = "";
  function ready() {
    const complete =
      active.size > 0 &&
      [...active.values()].every((img) =>
        translucent ? decoded.has(img) : img.complete && img.naturalWidth,
      );
    base.hidden = complete && !clip;
    if (translucent) {
      base.style.clipPath = complete ? clip : "";
      for (const img of active.values()) img.hidden = !complete;
    }
  }
  function remove(img: HTMLImageElement) {
    img.onload = img.onerror = null;
    img.remove();
  }
  function hide() {
    if (!active.size && !clip) return;
    for (const img of active.values()) remove(img);
    active.clear();
    clip = "";
    base.style.clipPath = "";
    base.hidden = false;
  }
  function select(view: View, previewBounds?: number[]) {
    if ((view.density ?? 1) <= baseDensity) {
      hide();
      return;
    }
    const padding = view.padding ?? 0;
    const visible = tiles.filter(
      ({ left, top, width, height }) =>
        left <= view.right - padding &&
        left + width >= view.left + padding &&
        top <= view.bottom - padding &&
        top + height >= view.top + padding,
    );
    const missing = visible.some(({ path }) => !active.has(path));
    // Panning within the same tile set doesn't change the visibility of
    // any image. Pending load and decode callbacks still call ready().
    if (!clip && !missing && active.size === visible.length) return;
    if (failed.size && visible.some(({ path }) => failed.has(path))) {
      hide();
      return;
    }
    // Keep existing tiles sharp and fill only newly exposed areas from the
    // base. Pending decodes also use this clip when they finish.
    if (previewBounds && view.deferDetail && missing) {
      if (!clip) {
        clip = previewClip(
          previewBounds,
          tiles.filter(({ path }) => active.has(path)),
        );
        ready();
      }
      return;
    }
    clip = "";
    const wanted = new Set<string>();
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
    replaceBase(image: HTMLElement) {
      // Tiles can finish decoding before an upgrade of the overview.
      // Keep those nodes, including any holes in a translucent preview.
      base.replaceWith(image);
      base = image;
      ready();
    },
    hide() {
      // Retry transient failures only when the scene leaves and re-enters view.
      failed.clear();
      hide();
    },
  };
}
