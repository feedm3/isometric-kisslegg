import * as L from "leaflet";
import atlas from "../data/atlas.json";
import type { MapActivity } from "./map-activities";
import type { FollowPoint } from "./map-follow";
import { repeatSpacing } from "./resident-spacing";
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
    const diameter = Math.max(34, span * scale);
    ring?.getElement()?.style.setProperty("--diameter", `${diameter}px`);
  }
  map.on("zoomend resize", size);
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
    select(activity: MapActivity, minZoom = -Infinity, groupBounds?: number[]) {
      clear();
      minimum = minZoom;
      fixed = !!(activity.picked?.anchor || groupBounds) && !activity.pointAt;
      repeatDistance = activity.picked?.repeatDistance ?? Infinity;
      if (preview) route = activity.picked?.previewAt ?? activity.pointAt;
      // Frame the entire encounter whether opened via tap, dice or shared link.
      if (groupBounds) {
        const [l, t, r, b] = groupBounds;
        span = Math.hypot(r - l, b - t);
        return [(l + r) / 2, (t + b) / 2];
      }
      span = 17;
      return activity.picked?.anchor;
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
