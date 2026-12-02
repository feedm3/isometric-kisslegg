import catalog from "../../data/places.json";
import footprint from "../data/footprint.json";

import region from "../data/region.json";
import { containsPoint } from "./map-footprint";
import { points } from "./places";

export const maximumZoom = 6;

export type MapView = { x: number; y: number; zoom: number };

function inBounds(x: number, y: number, [west, north, east, south]: number[]) {
  return x >= west && x <= east && y >= north && y <= south;
}

export function readMapLink(url: URL): { target: string; view: MapView | null } {
  const target = url.hash.slice(1);
  if (target === "bahnhof") return { target: "ice", view: null };
  if (target === "immenried-verkehr") return { target: "region", view: null };
  if (Object.hasOwn(points, target)) {
    const [x, y] = points[target as keyof typeof points];
    if (!containsPoint(x, y)) return { target: "region", view: null };
    // Old restaurant links still frame the building after the directory was retired.
    if (catalog.some((place) => place.id === target && place.group === "food"))
      return { target: "", view: { x, y, zoom: 3 } };
  }

  const values = url.searchParams.get("view")?.split(",");
  if (values?.length === 3 && values.every((value) => value.trim())) {
    const [x, y, zoom] = values.map(Number);
    if (zoom >= -5 && zoom <= maximumZoom) {
      if (inBounds(x, y, footprint.bounds)) return { target, view: { x, y, zoom } };
      // The former survey atlas accepted shared views through zoom 5.
      if (!target && zoom <= 5 && inBounds(x, y, region.bounds))
        return { target: "region", view: null };
    }
  }
  return { target, view: null };
}

export function replaceMapTarget(target: string) {
  const url = new URL(window.location.href);
  url.hash = target;
  url.searchParams.delete("view");
  if (url.href !== window.location.href) history.replaceState(history.state, "", url);
}

export function replaceMapView({ x, y, zoom }: MapView) {
  const url = new URL(window.location.href);
  url.hash = "";
  url.searchParams.set("view", [Number(x.toFixed(2)), Number(y.toFixed(2)), zoom].join(","));
  if (url.href !== window.location.href) history.replaceState(history.state, "", url);
}
