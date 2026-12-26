import hikers from "../data/hikers.json";
import trail from "../data/hiking-trail.json";
import { loopingScene } from "./looping-scene";
import { mapAsset, mapImage } from "./map-asset";
import { sceneDecor } from "./scene-decor";
import type { View } from "./street-sprites";

// Each short stretch has its own fallback. Keep the low-density wash visible
// until its replacement has decoded, even while the camera follows the family.
function trailDetails(pane: HTMLElement) {
  const visible = new Map<string, () => void>();
  let previous: View | undefined;
  function hide() {
    for (const remove of visible.values()) remove();
    visible.clear();
    previous = undefined;
  }
  function select(view: View) {
    if (previous === view) return;
    // Each segment has just two tiers. Fractional steps within a tier
    // leave the already decoded base and detail images in place.
    if (previous && (previous.density ?? 1) > 2 !== (view.density ?? 1) > 2) hide();
    previous = view;
    const margin = view.padding ?? 0;
    for (const tile of trail) {
      const { left, top, width, height, path } = tile;
      if (
        left > view.right - margin ||
        left + width < view.left + margin ||
        top > view.bottom - margin ||
        top + height < view.top + margin
      ) {
        visible.get(path)?.();
        visible.delete(path);
        continue;
      }
      if (visible.has(path)) continue;
      const base = mapImage();
      base.alt = "";
      base.className = "scene-base-decor hiking-trail";
      base.style.cssText = `left:${left}px;top:${top}px;width:${width}px;height:${height}px`;
      base.src = mapAsset(path.replace(".webp", "-base.webp"));
      pane.append(base);
      const detail = sceneDecor(base, [tile], 2, true);
      detail.select(view);
      visible.set(path, () => {
        detail.hide();
        base.remove();
      });
    }
  }
  return { select, hide };
}

export async function hiking(
  id: keyof typeof hikers,
  pane: HTMLElement,
  signal: AbortSignal,
  refresh: () => void,
) {
  signal.throwIfAborted();
  const paint = await loopingScene(
    hikers[id],
    `${id}/actors`,
    undefined,
    "venue-actor",
  )(pane, signal, refresh);
  if (id !== "burgermoos") return paint;
  const details = trailDetails(pane);
  signal.addEventListener("abort", details.hide, { once: true });
  return Object.assign(
    (time: number, view: View) => {
      details.select(view);
      paint(time, view);
    },
    {
      active: paint.active,
      unloadable: true,
      hide() {
        details.hide();
        paint.hide?.();
      },
    },
  );
}
