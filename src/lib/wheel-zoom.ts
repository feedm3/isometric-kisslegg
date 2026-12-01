import type * as L from "leaflet";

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
  let pending: { anchor: L.Point; change: number } | undefined;
  node.addEventListener(
    "wheel",
    (event) => {
      if (!event.deltaY) return;
      event.preventDefault();
      const unit = event.deltaMode === 1 ? 20 : event.deltaMode === 2 ? node.clientHeight : 1;
      const delta = -event.deltaY * unit;
      if (event.timeStamp - previous > 160 || Math.sign(delta) !== Math.sign(remainder)) {
        remainder = 0;
      }
      previous = event.timeStamp;
      remainder += Math.max(-2 * pixelsPerLevel, Math.min(2 * pixelsPerLevel, delta));
      const change = Math.trunc(remainder / (pixelsPerLevel * step)) * step;
      if (!change) return;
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
        if (zoom !== map.getZoom()) map.setZoomAround(batch.anchor, zoom, { animate: false });
      });
    },
    { passive: false, signal },
  );
  return () => {
    pending = undefined;
    remainder = 0;
  };
}
