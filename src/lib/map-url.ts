import catalog from "../../data/places.json";
import atlas from "../data/atlas.json";
import footprint from "../data/footprint.json";
import region from "../data/region.json";
import { maximumZoom, minimumZoom } from "./home-view";
import { containsPoint } from "./map-footprint";
import { points } from "./places";

export { maximumZoom, minimumZoom };

export type MapView = { x: number; y: number; zoom: number };

// Step back in quarter steps on a narrow screen. Surrounding scenery
// can be cropped once the figures have reached half their usual size.
export function zoomAround(
  [x, y]: number[],
  zoom: number,
  around: number[] | undefined,
  screen: number,
  height?: number,
) {
  if (!around) return zoom;
  const reach = 2 * Math.max(x - around[0], around[2] - x);
  const fit = atlas.nativeZoom + Math.log2(screen / reach);
  const horizontal = Math.min(zoom, Math.max(zoom - 1, Math.floor(fit * 4) / 4));
  if (height === undefined) return horizontal;
  // For a whole story, leave 80 px on each side of the centre for the
  // caption above and zoom controls below, even on a short landscape phone.
  const vertical = 2 * Math.max(y - around[1], around[3] - y);
  const scale = Math.max(1, (height - 160) / vertical);
  return Math.min(horizontal, atlas.nativeZoom + Math.floor(Math.log2(scale) * 4) / 4);
}

function inBounds(x: number, y: number, [west, north, east, south]: number[]) {
  return x >= west && x <= east && y >= north && y <= south;
}

export function readMapLink(url: URL): { target: string; view: MapView | null } {
  const target = url.hash.slice(1);
  if (target === "minifeuerwehr") return { target: "karottenflitzer", view: null };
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
