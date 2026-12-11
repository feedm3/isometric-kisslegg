import * as L from "leaflet";
import type { FollowPoint } from "./map-follow";
import { routeSection } from "./route-section";

export function routePreview(map: L.Map, coord: (point: number[]) => L.LatLng) {
  const group = L.layerGroup();
  function line(className: string, color: string, dashArray?: string) {
    return L.polyline([], {
      className,
      color,
      weight: 3.5,
      dashArray,
      interactive: false,
      lineCap: "round",
      lineJoin: "round",
    }).addTo(group);
  }
  const past = line("route-past", "#205c83");
  const future = line("route-future", "#ab421b", "7 7");
  let previous: number | undefined;
  let zoom: number | undefined;
  return {
    show(at: FollowPoint, elapsed: number) {
      // Refresh only in the editor. Leaflet handles the intervening pans.
      const tick = Math.floor(elapsed * 4);
      if (tick === previous && zoom === map.getZoom()) return;
      previous = tick;
      zoom = map.getZoom();
      past.setLatLngs(routeSection(at, elapsed, -1).map(coord));
      future.setLatLngs(routeSection(at, elapsed, 1).map(coord));
      if (!map.hasLayer(group)) group.addTo(map);
    },
    clear() {
      previous = undefined;
      group.remove();
    },
  };
}
