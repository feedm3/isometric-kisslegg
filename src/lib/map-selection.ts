import * as L from "leaflet";
import atlas from "../data/atlas.json";
import type { MapActivity } from "./map-activities";
import { repeatSpacing } from "./resident-spacing";

export function sceneCircle([l, t, r, b]: number[]) {
  return { x: (l + r) / 2, y: (t + b) / 2, span: Math.hypot(r - l, b - t) };
}

export function highlightDiameter(span: number, scale: number) {
  return Math.max(34, span * scale);
}

// Anchor the indicator to the same map point as the camera. A vehicle may
// change canvases at a tile edge, or hand over to a walking driver.
export function mapSelection(map: L.Map, coord: (point: number[]) => L.LatLng) {
  let ring: L.Marker | undefined;
  let selectedId: string | undefined;
  let minimum = -Infinity;
  let span = 17;
  let fixed = false;
  let repeatDistance = Infinity;
  function size() {
    if (!ring) return;
    const scale = map.getZoomScale(map.getZoom(), atlas.nativeZoom);
    const { x, y } = map.getSize();
    if (map.getZoom() < minimum || repeatDistance < repeatSpacing(scale, Math.min(x, y))) {
      ring?.remove();
      return;
    }
    if (fixed && !map.hasLayer(ring)) ring.addTo(map);
    const diameter = highlightDiameter(span, scale);
    ring?.getElement()?.style.setProperty("--diameter", `${diameter}px`);
  }
  map.on("zoomend resize", size);
  function show(point: number[], visible = true) {
    if (!visible) ring?.remove();
    else {
      const position = coord(point);
      if (!ring) {
        ring = L.marker(position, {
          icon: L.divIcon({ className: "actor-highlight", iconSize: [0, 0] }),
          interactive: false,
          keyboard: false,
          autoPanOnFocus: false,
        });
      }
      ring.setLatLng(position);
      if (!map.hasLayer(ring)) {
        ring.addTo(map);
        size();
      }
    }
  }
  function clear() {
    ring?.remove();
    ring = undefined;
    selectedId = undefined;
  }
  return {
    matches: (id: string) => selectedId === id,
    select(activity: MapActivity, minZoom = -Infinity, groupBounds?: number[]) {
      clear();
      selectedId = activity.id;
      minimum = minZoom;
      fixed = !!(activity.picked?.anchor || groupBounds) && !activity.pointAt;
      repeatDistance = activity.picked?.repeatDistance ?? Infinity;
      // Frame the entire encounter whether opened via tap, dice or shared link.
      if (groupBounds) {
        const circle = sceneCircle(groupBounds);
        span = activity.highlightSpan ?? circle.span;
        return [circle.x, circle.y];
      }
      span = activity.highlightSpan ?? 17;
      return activity.picked?.anchor;
    },
    show,
    hide() {
      ring?.remove();
    },
    clear,
  };
}
