import type * as L from "leaflet";

export const wheelGestureGap = 160;

// Accumulate small trackpad deltas; a typical 100 px wheel notch moves about one level.
export function enableWheelZoom(
  map: L.Map,
  signal: AbortSignal,
  queueMotion: (action: () => void) => void,
) {
  const node = map.getContainer();
  const step = map.options.zoomSnap || 0.25;
  const pixelsPerLevel = 88;
  let remainder = 0;
  let previous = 0;
  let stepped = false;
  let pending: { anchor: L.Point; change: number } | undefined;
  node.addEventListener(
    "wheel",
    (event) => {
      if (!event.deltaY) return;
      event.preventDefault();
      const unit = event.deltaMode === 1 ? 20 : event.deltaMode === 2 ? node.clientHeight : 1;
      const delta = -event.deltaY * unit;
      const newGesture = event.timeStamp - previous > wheelGestureGap;
      if (newGesture) stepped = false;
      if (newGesture || Math.sign(delta) !== Math.sign(remainder)) remainder = 0;
      previous = event.timeStamp;
      remainder += Math.max(-2 * pixelsPerLevel, Math.min(2 * pixelsPerLevel, delta));
      const change = Math.trunc(remainder / (pixelsPerLevel * step)) * step;
      if (!change) {
        // Small trackpad deltas can take several frames to reach the next step.
        const limit = delta > 0 ? map.getMaxZoom() : map.getMinZoom();
        if (stepped && map.getZoom() !== limit) map.fire("zoompreview");
        return;
      }
      remainder -= change * pixelsPerLevel;
      const anchor = map.mouseEventToContainerPoint(event);
      if (pending) {
        pending.anchor = anchor;
        pending.change += change;
        return;
      }
      const batch = { anchor, change };
      pending = batch;
      queueMotion(() => {
        if (pending === batch) pending = undefined;
        const zoom = Math.max(
          map.getMinZoom(),
          Math.min(map.getMaxZoom(), map.getZoom() + batch.change),
        );
        if (zoom !== map.getZoom()) {
          stepped = true;
          map.fire("zoompreview");
          map.setZoomAround(batch.anchor, zoom, { animate: false });
        }
      });
    },
    { passive: false, signal },
  );
  return () => {
    stepped = false;
    pending = undefined;
    remainder = 0;
  };
}
