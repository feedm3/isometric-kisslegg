import catalog from "../../data/places.json";
import atlas from "../data/atlas.json";
import footprint from "../data/footprint.json";
import region from "../data/region.json";
import { maximumZoom, minimumZoom } from "./home-view";
import { containsPoint } from "./map-footprint";
import { points } from "./places";

export { maximumZoom, minimumZoom };

export type MapView = { x: number; y: number; zoom: number };

// Step back from a close view on a narrow screen until the surroundings of a
// story fit beside it, in quarter steps and never past half the size.
export function zoomAround(
  [x]: number[],
  zoom: number,
  around: number[] | undefined,
  screen: number,
) {
  if (!around) return zoom;
  const reach = 2 * Math.max(x - around[0], around[2] - x);
  const fit = atlas.nativeZoom + Math.log2(screen / reach);
  return Math.min(zoom, Math.max(zoom - 1, Math.floor(fit * 4) / 4));
}

function inBounds(x: number, y: number, [west, north, east, south]: number[]) {
  return x >= west && x <= east && y >= north && y <= south;
}

export function readMapLink(url: URL): { target: string; view: MapView | null } {
  const target = url.hash.slice(1);
  if (target === "papierflieger") return { target: "hofrennen", view: null };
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
    if (zoom >= minimumZoom && zoom <= maximumZoom) {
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

export function mapViewAt({ x, y }: { x: number; y: number }, zoom: number): MapView {
  return { x: Number(x.toFixed(2)), y: Number(y.toFixed(2)), zoom };
}

export function formatMapView({ x, y, zoom }: MapView) {
  return [x, y, zoom].join(",");
}

export function replaceMapView(view: MapView) {
  const url = new URL(window.location.href);
  url.hash = "";
  url.searchParams.set("view", formatMapView(view));
  if (url.href !== window.location.href) history.replaceState(history.state, "", url);
}
