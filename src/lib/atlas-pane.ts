import type * as L from "leaflet";
import atlas from "../data/atlas.json";

// Children use native atlas pixels. Leaflet interpolates the pane transform
// alongside the map tiles during animated zooms.
export function atlasPane(map: L.Map, name: string, zIndex: number, signal: AbortSignal) {
  const pane = map.createPane(name);
  pane.classList.add("leaflet-zoom-animated");
  pane.style.cssText = `pointer-events:none;transform-origin:0 0;z-index:${zIndex}`;
  function position(origin: L.Point, zoom: number) {
    pane.style.transform = `translate3d(${origin.x}px,${origin.y}px,0) scale(${2 ** (zoom - atlas.nativeZoom)})`;
  }
  function align() {
    position(map.latLngToLayerPoint([0, 0]), map.getZoom());
  }
  function animate(event: L.ZoomAnimEvent) {
    const center = map.containerPointToLayerPoint(map.getSize().divideBy(2));
    position(center.subtract(map.project(event.center, event.zoom)).round(), event.zoom);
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
