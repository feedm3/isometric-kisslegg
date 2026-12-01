import region from "../data/region.json";

export type MapView = { x: number; y: number; zoom: number };

export function readMapView(url: URL): MapView | null {
  const values = url.searchParams.get("view")?.split(",");
  if (values?.length !== 3 || values.some((value) => !value.trim())) return null;
  const [x, y, zoom] = values.map(Number);
  const [west, north, east, south] = region.bounds;
  if (!(x >= west && x <= east && y >= north && y <= south && zoom >= -5 && zoom <= 5)) {
    return null;
  }
  return { x, y, zoom };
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
