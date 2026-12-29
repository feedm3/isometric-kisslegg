import { mapAsset, mapImage } from "./map-asset";
import { type DecorTile, sceneDecor } from "./scene-decor";
import type { StreetScene, View } from "./street-sprites";
import { streetView } from "./street-view";

type Artwork = { path: string; density: number };

export async function staticScenery(
  pane: HTMLElement,
  signal: AbortSignal,
  directory: string,
  scene: { bounds: number[]; tiles: DecorTile[]; overviews?: Artwork[] },
): Promise<StreetScene> {
  const [left, top, right, bottom] = scene.bounds;
  const full = { path: `${directory}/base.webp`, density: 2 };
  function artwork(view?: View) {
    // During a zoom out, density protects artwork already in view. A newly
    // revealed site only needs enough samples for the destination.
    const needed =
      view?.deferDetail && view.targetScale !== undefined
        ? view.targetScale * window.devicePixelRatio
        : (view?.density ?? 1);
    return scene.overviews?.find(({ density }) => density >= needed) ?? full;
  }
  let pending: HTMLImageElement | undefined;
  let retry: ReturnType<typeof setTimeout> | undefined;
  function request(tier: Artwork) {
    const image = mapImage();
    image.className = "scene-base-decor";
    image.alt = "";
    image.style.cssText = `left:${left}px;top:${top}px;width:${right - left}px;height:${bottom - top}px`;
    image.src = mapAsset(tier.path);
    pending = image;
    return image;
  }
  function cancel() {
    pending?.removeAttribute("src");
    pending = undefined;
    if (retry !== undefined) {
      clearTimeout(retry);
      retry = undefined;
      window.removeEventListener("online", recover);
    }
  }
  signal.throwIfAborted();
  signal.addEventListener("abort", cancel, { once: true });
  let current = artwork(streetView());
  let base = request(current);
  try {
    await base.decode();
  } catch (error) {
    signal.throwIfAborted();
    if (current === full) throw error;
    current = full;
    base = request(full);
    await base.decode();
  }
  signal.throwIfAborted();
  pending = undefined;
  pane.append(base);
  const decor = sceneDecor(base, scene.tiles, full.density, true);
  signal.addEventListener("abort", decor.hide, { once: true });

  // Only upgrade during a visit. Keep the existing artwork sharp on zoom-out,
  // and avoid retrying a failed upgrade on every camera move.
  let requested = current;
  function recover() {
    cancel();
    upgrade(full, true);
  }
  function upgrade(tier: Artwork, retried = false) {
    requested = tier;
    const image = request(tier);
    image.decode().then(
      () => {
        if (image !== pending) return;
        pending = undefined;
        current = tier;
        decor.replaceBase(image);
      },
      () => {
        if (image !== pending) return;
        pending = undefined;
        if (tier !== full) upgrade(full);
        else if (!retried) {
          // A paused view may never paint again. Allow one retry there,
          // waiting for reconnection if the browser is still offline.
          retry = setTimeout(() => {
            if (navigator.onLine !== false) recover();
          }, 30_000);
          window.addEventListener("online", recover);
        }
      },
    );
  }
  const paint: StreetScene = (_, view) => {
    if (signal.aborted) return;
    if (current !== full && !view.deferDetail) {
      const next = artwork(view);
      if (next.density > requested.density) {
        cancel();
        upgrade(next);
      } else if (requested !== current && next.density <= current.density) {
        cancel();
        requested = current;
      }
    }
    decor.select(view, scene.bounds);
  };
  paint.active = () => false;
  paint.unloadable = !!scene.overviews?.length;
  paint.hide = () => {
    cancel();
    requested = current;
    decor.hide();
  };
  return paint;
}
