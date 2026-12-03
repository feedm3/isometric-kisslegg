import atlas from "../data/atlas.json";
import { homeView } from "../lib/home-view";
import { mapAsset } from "../lib/map-asset";

// Inlined in the static page. Keep this function independent of the app runtime.
function paintOpening(size: number, centerX: number, centerY: number, base: string) {
  if (location.hash || new URLSearchParams(location.search).has("view")) return;
  const host = document.querySelector<HTMLElement>(
    ".map-canvas:not(.leaflet-container) > .opening-map",
  );
  if (!host?.clientWidth || !host.clientHeight || host.shadowRoot) return;
  const { clientWidth: width, clientHeight: height } = host;
  const root = host.attachShadow({ mode: "open" });
  const col = Math.floor(centerX);
  const row = Math.floor(centerY);
  // Only the central town patch is guaranteed to use this raster tier.
  // Leaflet resolves inspection and regional assets beyond it on wide displays.
  for (let y = row - 3; y <= row + 3; y++) {
    for (let x = col - 3; x <= col + 3; x++) {
      const dx = (x - centerX) * size;
      const dy = (y - centerY) * size;
      const left = width / 2 + dx;
      const top = height / 2 + dy;
      if (left >= width || left + size <= 0 || top >= height || top + size <= 0) continue;
      const image = new Image();
      image.alt = "";
      image.draggable = false;
      image.fetchPriority = x === col && y === row ? "high" : "auto";
      image.style.cssText = `position:absolute;left:50%;top:50%;margin-left:${dx}px;margin-top:${dy}px;width:${size}px;height:${size}px`;
      image.src = `${base}/${x}/${y}.webp`;
      root.append(image);
    }
  }
}

export function OpeningMap() {
  const level = Math.round(homeView.zoom);
  const span = 256 * 2 ** (atlas.nativeZoom - level);
  const size = 256 * 2 ** (homeView.zoom - level);
  const args = [size, homeView.x / span, homeView.y / span, mapAsset(String(level))];
  return <script>{`(${paintOpening})(...${JSON.stringify(args)})`}</script>;
}
