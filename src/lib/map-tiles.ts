import * as L from "leaflet";
import atlas from "../data/atlas.json";
import closeZoom from "../data/detail-zoom.json";
import footprint from "../data/footprint.json";
import region from "../data/region.json";
import { tileCoverage } from "./map-footprint";

const { outline } = footprint;

type Tile = { url: string; scale: number; x: number; y: number };
function source({ x, y, z }: L.Coords): Tile {
  // The regional manifest describes existing parents at zoom 3. Resolve that
  // parent before selecting a close tile so signed village-edge cells stay valid.
  const baseZoom = Math.min(z, atlas.nativeZoom);
  const divisor = 2 ** (z - baseZoom);
  const size = 256 * 2 ** (atlas.nativeZoom - baseZoom);
  const left = Math.floor(x / divisor) * size,
    top = Math.floor(y / divisor) * size;
  const core =
    baseZoom >= 1 &&
    left >= 0 &&
    top >= 0 &&
    left + size <= atlas.width &&
    top + size <= atlas.height;
  const detailed =
    baseZoom <= 1 ||
    region.detailBounds.some(([l, t, r, b]) => left >= l && top >= t && left < r && top < b);
  let level = core || detailed ? baseZoom : 1;
  if (z > baseZoom && core) {
    const [west, north, east, south] = closeZoom.bounds;
    const span = size / divisor;
    if (x * span >= west && y * span >= north && (x + 1) * span <= east && (y + 1) * span <= south)
      level = z;
  }
  const scale = 2 ** (z - level);
  const tx = Math.floor(x / scale),
    ty = Math.floor(y / scale);
  return {
    url: `/map/${core ? "" : "region/"}${level}/${tx}/${ty}.webp`,
    scale,
    x: x - tx * scale,
    y: y - ty * scale,
  };
}

// Outside a village, enlarge the relevant quarter of the regional tile.
// Every illustrated cell requests exactly one image, including cells with negative indices.
export class AtlasTiles extends L.GridLayer {
  // CRS.Simple has no world boundary. Use our footprint for Leaflet's tile queue.
  protected _isValidTile({ x, y, z }: L.Coords) {
    const span = 256 * 2 ** (atlas.nativeZoom - z);
    return tileCoverage(x * span, y * span, (x + 1) * span, (y + 1) * span) !== "outside";
  }

  // Leaflet 1.9 uses this hook for both the initial queue and updates during a pan.
  // Its type declarations omit the hook. Delegate zoom-animation math to Leaflet.
  protected _getTiledPixelBounds(center: L.LatLng): L.Bounds {
    const grid = L.GridLayer.prototype as L.GridLayer & {
      _getTiledPixelBounds(center: L.LatLng): L.Bounds;
    };
    const view = grid._getTiledPixelBounds.call(this, center);
    const margin = this.getTileSize().divideBy(2);
    return L.bounds(view.getTopLeft().subtract(margin), view.getBottomRight().add(margin));
  }

  createTile(coords: L.Coords, done: L.DoneCallback) {
    const tile = document.createElement("div");
    const image = new Image();
    const src = source(coords);
    // A one-pixel bleed on regional tiles closes browser rounding seams at fractional zoom.
    const bleed = coords.z <= 1 ? 1 : 0;
    tile.style.overflow = src.scale > 1 ? "hidden" : "visible";
    const size = 256 * 2 ** (atlas.nativeZoom - coords.z);
    const left = coords.x * size,
      top = coords.y * size;
    const paintedSize = size * (1 + bleed / 256);
    if (tileCoverage(left, top, left + paintedSize, top + paintedSize) === "edge") {
      // Clip the tile wrapper so an enlarged parent image and its signed
      // translation use exactly the same boundary as a native tile.
      const polygon = outline.map(
        ([x, y]) => `${((x - left) * 100) / size}% ${((y - top) * 100) / size}%`,
      );
      tile.style.clipPath = `polygon(${polygon.join(",")})`;
    }
    image.alt = "";
    image.draggable = false;
    image.style.cssText = `display:block;max-width:none;max-height:none;width:${src.scale * 256 + bleed}px;height:${src.scale * 256 + bleed}px;transform:translate(${-src.x * 256}px,${-src.y * 256}px)`;
    image.onload = () => done(undefined, tile);
    image.onerror = () => done(new Error("Missing atlas tile"), tile);
    image.src = src.url;
    tile.append(image);
    return tile;
  }
}
