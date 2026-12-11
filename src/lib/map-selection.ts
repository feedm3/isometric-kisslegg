import * as L from "leaflet";
import atlas from "../data/atlas.json";
import type { MapActivity } from "./map-activities";
import type { FollowPoint } from "./map-follow";
import { routePreview } from "./route-preview";

// Anchor the indicator to the same map point as the camera. A vehicle may
// change canvases at a tile edge, or hand over to a walking driver.
export function mapSelection(map: L.Map, coord: (point: number[]) => L.LatLng, editMode: boolean) {
  const preview = editMode ? routePreview(map, coord) : undefined;
  let route: FollowPoint | undefined;
  let previewEnabled = true;
  let ring: L.Marker | undefined;
  let last: number | undefined;
  let minimum = -Infinity;
  let span = 17;
  let fixed = false;
  function size() {
    if (map.getZoom() < minimum) {
      ring?.remove();
      return;
    }
    if (fixed && ring && !map.hasLayer(ring)) ring.addTo(map);
    const diameter = Math.max(34, span * map.getZoomScale(map.getZoom(), atlas.nativeZoom));
    ring?.getElement()?.style.setProperty("--diameter", `${diameter}px`);
  }
  map.on("zoomend", size);
  function show(point: number[], time: number, visible = true) {
    if (preview) last = time;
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
    if (route && previewEnabled) preview?.show(route, time);
  }
  function clear() {
    ring?.remove();
    ring = undefined;
    preview?.clear();
    last = undefined;
    route = undefined;
  }
  return {
    select(activity: MapActivity) {
      clear();
      minimum = activity.picked?.minZoom ?? -Infinity;
      fixed = !!activity.picked?.anchor && !activity.pointAt;
      span = activity.picked?.span ?? 17;
      if (preview) route = activity.picked?.previewAt ?? activity.pointAt;
    },
    show,
    hide() {
      ring?.remove();
      preview?.clear();
      last = undefined;
    },
    setPreview(enabled: boolean) {
      previewEnabled = enabled;
      if (!enabled) preview?.clear();
      else if (last !== undefined && route) preview?.show(route, last);
    },
    clear,
  };
}
