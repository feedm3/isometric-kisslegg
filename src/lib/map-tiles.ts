import * as L from "leaflet";
import atlas from "../data/atlas.json";
import closeZoom from "../data/detail-zoom.json";
import footprint from "../data/footprint.json";
import townInspection from "../data/inspection.json";
import regionalInspection from "../data/inspection-region.json";
import region from "../data/region.json";
import { BufferedGridLayer } from "./buffered-grid-layer";
import { mapAsset, mapImage } from "./map-asset";
import { tileCoverage } from "./map-footprint";
import { checkMapRelease } from "./map-release";
import type { RegionalGeometry } from "./regional-geometry";

const { outline } = footprint;

type Runs = Record<string, number[][]>;
function covered(manifest: { span: number; rows: Runs }, x: number, y: number) {
  const col = Math.floor(x / manifest.span);
  return manifest.rows[Math.floor(y / manifest.span)]?.some(([l, r]) => col >= l && col < r);
}

type Tile = { url: string; scale: number; x: number; y: number; geometry?: boolean };
function source({ x, y, z }: L.Coords): Tile {
  const span = 256 * 2 ** (atlas.nativeZoom - z);
  const left = x * span,
    top = y * span;
  const core =
    z >= 1 && left >= 0 && top >= 0 && left + span <= atlas.width && top + span <= atlas.height;
  function tile(path: string, scale: number, geometry = false) {
    const col = Math.floor(x / scale),
      row = Math.floor(y / scale);
    return {
      url: mapAsset(`${path}/${col}/${row}.webp`),
      scale,
      x: x - col * scale,
      y: y - row * scale,
      geometry,
    };
  }
  if (z >= 4) {
    if (covered(regionalInspection, left, top))
      return tile(`inspection-region/${z}`, z === 6 ? 2 : 1);
    const [west, north, east, south] = closeZoom.bounds;
    if (left >= west && top >= north && left + span <= east && top + span <= south) {
      if (z === 6 && covered(townInspection, left, top)) return tile("inspection", 2);
      const level = Math.min(z, 5);
      return tile(`${level}`, 2 ** (z - level));
    }
  }
  const baseZoom = Math.min(z, atlas.nativeZoom);
  const parentSpan = 256 * 2 ** (atlas.nativeZoom - baseZoom);
  const parentLeft = Math.floor(left / parentSpan) * parentSpan,
    parentTop = Math.floor(top / parentSpan) * parentSpan;
  const detailed =
    core ||
    baseZoom <= 1 ||
    region.detailBounds.some(
      ([l, t, r, b]) => parentLeft >= l && parentTop >= t && parentLeft < r && parentTop < b,
    );
  const level = detailed ? baseZoom : 1;
  return tile(`${core ? "" : "region/"}${level}`, 2 ** (z - level), z >= 4 && !core);
}

// GridLayer uses these private hooks to evict tiles after camera changes.
const grid = L.GridLayer.prototype as L.GridLayer & {
  _pruneTiles(): void;
  _removeTile(key: string): void;
};

// Native raster imagery and regional geometry share Leaflet’s tile queue and footprint.
export class AtlasTiles extends BufferedGridLayer {
  private lastLevel?: number;
  private warmLevel?: number;
  private pruneTimer?: number;
  private pruning = false;

  private renderer?: Promise<RegionalGeometry>;
  private regionTiles = new Map<HTMLElement, AbortController>();
  private releaseTimer?: number;

  protected _pruneTiles() {
    if (this._tileZoom !== this.lastLevel) {
      window.clearTimeout(this.pruneTimer);
      const previous = this.lastLevel;
      this.lastLevel = this._tileZoom;
      this.warmLevel = undefined;
      if (
        previous !== undefined &&
        this.lastLevel !== undefined &&
        Math.abs(previous - this.lastLevel) === 1
      ) {
        this.warmLevel = previous;
        this.pruneTimer = window.setTimeout(() => {
          this.warmLevel = undefined;
          this._pruneTiles();
        }, 350);
      }
    }
    this.pruning = true;
    try {
      grid._pruneTiles.call(this);
    } finally {
      this.pruning = false;
    }
  }

  protected _removeTile(key: string) {
    // Give a reversing gesture its last painted level back immediately. Only
    // normal pruning gets this grace period. Removal/redraw still release all tiles.
    const tile = this._tiles[key];
    if (this.pruning && tile?.active) {
      const { x, y, z } = tile.coords;
      if (z === this.warmLevel) return;
      // Leaflet only searches two finer levels for fallback children. A fast
      // outward pinch can skip more. Keep this painted patch until the tile
      // covering it is ready, even if a neighbour completes first.
      const level = this._tileZoom;
      if (level !== undefined && z > level + 2) {
        const scale = 2 ** (z - level);
        const covering = this._tiles[`${Math.floor(x / scale)}:${Math.floor(y / scale)}:${level}`];
        if (covering?.current && !covering.active) return;
      }
    }
    grid._removeTile.call(this, key);
  }

  override onAdd(map: L.Map) {
    this.on("tileunload", this.unload, this);
    return super.onAdd(map);
  }
  private releaseRenderer() {
    this.renderer?.then(
      (layer) => layer.close(),
      () => {},
    );
    this.renderer = undefined;
  }
  override onRemove(map: L.Map) {
    window.clearTimeout(this.pruneTimer);
    this.lastLevel = this.warmLevel = undefined;
    const result = super.onRemove(map); // Dispatch tileunload for every remaining tile.
    this.off("tileunload", this.unload, this);
    window.clearTimeout(this.releaseTimer);
    this.releaseRenderer();
    return result;
  }
  private unload({ tile }: L.TileEvent) {
    // A late completion for an evicted image would mark a new tile with the
    // same coordinates ready and prune its fallback before it has painted.
    const image = tile.querySelector("img");
    if (image) image.onload = image.onerror = null;
    const controller = this.regionTiles.get(tile);
    if (!controller) return;
    controller.abort();
    const canvas = tile.querySelector("canvas");
    if (canvas) canvas.width = canvas.height = 0;
    this.regionTiles.delete(tile);
    // Keep resources through Leaflet's replacement queue during a pinch or drag.
    if (this.regionTiles.size === 0)
      this.releaseTimer = window.setTimeout(() => this.releaseRenderer(), 1500);
  }

  // CRS.Simple has no world boundary. Use our footprint for Leaflet's tile queue.
  protected _isValidTile({ x, y, z }: L.Coords) {
    const span = 256 * 2 ** (atlas.nativeZoom - z);
    return tileCoverage(x * span, y * span, (x + 1) * span, (y + 1) * span) !== "outside";
  }

  createTile(coords: L.Coords, done: L.DoneCallback) {
    const tile = document.createElement("div");
    const image = mapImage();
    const src = source(coords);
    // Let the first sharp tile at the camera centre precede the drag margin.
    const center = this._map.project(this._map.getCenter(), coords.z).divideBy(256).floor();
    if (coords.x === center.x && coords.y === center.y) image.fetchPriority = "high";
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
    const fallback = () => {
      image.src = src.url;
      tile.append(image);
    };
    if (src.geometry) {
      window.clearTimeout(this.releaseTimer);
      const controller = new AbortController();
      this.regionTiles.set(tile, controller);
      this.renderer ??= import("./regional-geometry")
        .then(({ RegionalGeometry }) => new RegionalGeometry())
        .catch((error) => {
          checkMapRelease();
          this.renderer = undefined;
          throw error;
        });
      this.renderer
        .then((renderer) => renderer.paint(left, top, size, controller.signal))
        .then((canvas) => {
          if (!controller.signal.aborted) {
            tile.append(canvas);
            done(undefined, tile);
          } else canvas.width = canvas.height = 0;
        })
        .catch(() => {
          if (!controller.signal.aborted) fallback();
        });
    } else fallback();
    return tile;
  }
}
