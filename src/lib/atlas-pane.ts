import type * as L from "leaflet";
import atlas from "../data/atlas.json";

// Children use native atlas pixels. Leaflet interpolates the pane transform
// alongside the map tiles during animated zooms.
export function atlasPane(map: L.Map, name: string, zIndex: number, signal: AbortSignal) {
  const pane = map.createPane(name);
  pane.classList.add("leaflet-zoom-animated");
  pane.style.cssText = `pointer-events:none;transform-origin:0 0;z-index:${zIndex}`;
  let layoutScale = 1;
  function position(origin: L.Point, scale: number) {
    const translation = `translate(${origin.x / layoutScale}px,${origin.y / layoutScale}px)`;
    pane.style.transform =
      scale === layoutScale ? translation : `${translation} scale(${scale / layoutScale})`;
  }
  function align(event?: L.LeafletEvent & { pinch?: boolean }) {
    const scale = map.getZoomScale(map.getZoom(), atlas.nativeZoom);
    // At rest iOS Safari must paint the artwork at display size. A scaled
    // composited pane magnifies even fully decoded Retina images and canvases.
    // During a gesture keep the painted layout and transform only the difference.
    if (!event?.pinch) {
      layoutScale = Math.max(1, scale);
      pane.style.zoom = String(layoutScale);
    }
    position(map.latLngToLayerPoint([0, 0]), scale);
  }
  function animate(event: L.ZoomAnimEvent) {
    const center = map.containerPointToLayerPoint(map.getSize().divideBy(2));
    position(
      center.subtract(map.project(event.center, event.zoom)).round(),
      map.getZoomScale(event.zoom, atlas.nativeZoom),
    );
  }
  map.on("viewreset zoom moveend", align).on("zoomanim", animate);
  signal.addEventListener(
    "abort",
    () => {
      map.off("viewreset zoom moveend", align).off("zoomanim", animate);
      pane.remove();
    },
    { once: true },
  );
  align();
  return pane;
}
