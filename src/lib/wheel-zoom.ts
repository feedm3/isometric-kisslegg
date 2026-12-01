import type * as L from "leaflet";

// Accumulate small trackpad deltas; a typical 100 px wheel notch moves about one level.
export function enableWheelZoom(map: L.Map, signal: AbortSignal) {
  const node = map.getContainer();
  const step = map.options.zoomSnap || 0.25;
  const pixelsPerLevel = 88;
  let remainder = 0;
  let previous = 0;
  let frame = 0;
  let anchor: L.Point;
  node.addEventListener(
    "wheel",
    (event) => {
      if (!event.deltaY) return;
      event.preventDefault();
      const unit = event.deltaMode === 1 ? 20 : event.deltaMode === 2 ? node.clientHeight : 1;
      const delta = -event.deltaY * unit;
      if (event.timeStamp - previous > 160 || Math.sign(delta) !== Math.sign(remainder))
        remainder = 0;
      previous = event.timeStamp;
      remainder += Math.max(-2 * pixelsPerLevel, Math.min(2 * pixelsPerLevel, delta));
      anchor = map.mouseEventToContainerPoint(event);
      if (frame) return;
      frame = requestAnimationFrame(() => {
        frame = 0;
        const change = Math.trunc(remainder / (pixelsPerLevel * step)) * step;
        if (!change) return;
        remainder -= change * pixelsPerLevel;
        const zoom = Math.max(map.getMinZoom(), Math.min(map.getMaxZoom(), map.getZoom() + change));
        if (zoom !== map.getZoom()) map.setZoomAround(anchor, zoom, { animate: false });
      });
    },
    { passive: false, signal },
  );
  signal.addEventListener("abort", () => cancelAnimationFrame(frame), { once: true });
}
