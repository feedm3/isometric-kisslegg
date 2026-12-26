import * as L from "leaflet";
import atlas from "../data/atlas.json";
import footprint from "../data/footprint.json";
import { BufferedGridLayer } from "./buffered-grid-layer";
import { mapImage } from "./map-asset";
import { loadTile, unloadTile } from "./map-bundle-loader";
import { terrainCoverage } from "./map-footprint";
import { checkMapRelease } from "./map-release";
import { maximumTileZoom, tileSource } from "./map-tile-source";
import type { RegionalGeometry } from "./regional-geometry";

const { terrain: outline } = footprint;

// GridLayer uses these private hooks to evict tiles after camera changes.
const grid = L.GridLayer.prototype as L.GridLayer & {
  _pruneTiles(): void;
  _removeTile(key: string): void;
};

// Native raster imagery and regional geometry share Leaflet’s tile queue and footprint.
export class AtlasTiles extends BufferedGridLayer {
  private panStarted = false;
  private zoomChanged = false;
  private restingCenter?: L.Point;
  private previousView?: { center: L.Point; zoom: number };
  private lead = L.point(0, 0);
  private lastLevel?: number;
  private warmLevel?: number;
  private pruneTimer?: number;
  private pruning = false;

  private renderer?: Promise<RegionalGeometry>;
  private regionTiles = new Map<HTMLElement, AbortController>();
  private releaseTimer?: number;

  // Sample only the terrain already under the pointer. The child can be a
  // cropped parent image, a Retina tile or the regional geometry canvas.
  sample(x: number, y: number, strip: CanvasRenderingContext2D, column: number) {
    const z = this._tileZoom;
    if (z === undefined) return false;
    const span = 256 * 2 ** (atlas.nativeZoom - z);
    const col = Math.floor(x / span),
      row = Math.floor(y / span);
    const tile = this._tiles[`${col}:${row}:${z}`];
    if (!tile?.loaded) return false;
    const art = tile.el.firstElementChild;
    const u = x / span - col,
      v = y / span - row;
    if (art instanceof HTMLCanvasElement && art.width && art.height) {
      strip.drawImage(
        art,
        Math.floor(u * art.width),
        Math.floor(v * art.height),
        1,
        1,
        column,
        0,
        1,
        1,
      );
    } else if (art instanceof HTMLImageElement && art.naturalWidth) {
      const source = tileSource(tile.coords);
      const px = Math.floor(((source.x + u) * art.naturalWidth) / source.scale);
      const py = Math.floor(((source.y + v) * art.naturalHeight) / source.scale);
      strip.drawImage(art, px, py, 1, 1, column, 0, 1, 1);
    } else return false;
    return true;
  }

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

  // Leaflet calls this before building its distance-sorted request queue.
  // Request the fringe only after every visible land tile has finished.
  protected override bufferedBounds(view: L.Bounds) {
    const zoom = this._tileZoom;
    if (zoom === undefined) return view;
    const center = view.getCenter();
    const previous = this.previousView;
    if (!previous || previous.zoom !== zoom) {
      // Wheel zoom can change levels before any pointer contact. Split
      // the GPU work without also requesting a drag margin.
      if (previous) this.zoomChanged = true;
      this.lead = L.point(0, 0);
      this.restingCenter = center;
    } else if (!center.equals(previous.center)) {
      const delta = center.subtract(previous.center);
      this.lead = delta.multiplyBy(
        this.getTileSize().x / (4 * Math.max(Math.abs(delta.x), Math.abs(delta.y))),
      );
    }
    this.previousView = { center, zoom };
    // A stationary close-up already has a painted overview beneath it. Fetch
    // the drag margin on contact, before the first movement of the camera.
    if (zoom >= 3 && !this.panStarted) {
      // A following camera can move without an input event. Ignore the small
      // layout adjustment when the guide first gains its scrollbar.
      if (!this.restingCenter || center.distanceTo(this.restingCenter) < 16) return view;
      this.panStarted = true;
    }
    const size = this.getTileSize();
    const first = view.getTopLeft().unscaleBy(size).floor();
    const end = view.getBottomRight().unscaleBy(size).ceil();
    for (let y = first.y; y < end.y; y++) {
      for (let x = first.x; x < end.x; x++) {
        if (this._tiles[`${x}:${y}:${zoom}`]?.loaded) continue;
        if (this._isValidTile({ x, y, z: zoom })) return view;
      }
    }
    return super.bufferedBounds(view, this.lead);
  }

  private fillFringe() {
    // Completions from a previous level can arrive during a pinch.
    if (this._tileZoom === Math.min(maximumTileZoom, Math.round(this._map.getZoom())))
      this._update();
  }

  private preparePan = () => {
    if (this.panStarted) return;
    this.panStarted = true;
    this.fillFringe();
  };

  override onAdd(map: L.Map) {
    const node = map.getContainer();
    node.addEventListener("pointerdown", this.preparePan);
    node.addEventListener("keydown", this.preparePan);
    this.on("load", this.fillFringe, this).on("tileunload", this.unload, this);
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
    const node = map.getContainer();
    node.removeEventListener("pointerdown", this.preparePan);
    node.removeEventListener("keydown", this.preparePan);
    this.panStarted = false;
    this.zoomChanged = false;
    window.clearTimeout(this.pruneTimer);
    this.previousView = undefined;
    this.lastLevel = this.warmLevel = undefined;
    const result = super.onRemove(map); // Dispatch tileunload for every remaining tile.
    this.off("load", this.fillFringe, this).off("tileunload", this.unload, this);
    window.clearTimeout(this.releaseTimer);
    this.releaseRenderer();
    return result;
  }
  private unload({ tile }: L.TileEvent) {
    // A late completion for an evicted image would mark a new tile with the
    // same coordinates ready and prune its fallback before it has painted.
    const image = tile.querySelector("img");
    if (image) unloadTile(image);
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
  protected _isValidTile({ x, y, z }: Pick<L.Coords, "x" | "y" | "z">) {
    const span = 256 * 2 ** (atlas.nativeZoom - z);
    return terrainCoverage(x * span, y * span, (x + 1) * span, (y + 1) * span) !== "outside";
  }

  createTile(coords: L.Coords, done: L.DoneCallback) {
    const tile = document.createElement("div");
    const image = mapImage();
    const src = tileSource(coords);
    // Let the first sharp tile at the camera centre precede the drag margin.
    const center = this._map.project(this._map.getCenter(), coords.z).divideBy(256).floor();
    if (coords.x === center.x && coords.y === center.y) image.fetchPriority = "high";
    // A one-pixel bleed on regional tiles closes browser rounding seams at fractional zoom.
    const bleed = coords.z <= 1 ? 1 : 0;
    tile.style.overflow = src.scale > 1 ? "hidden" : "visible";
    const size = 256 * 2 ** (atlas.nativeZoom - coords.z);
    const left = coords.x * size,
      top = coords.y * size;
    // At closer zooms keep the survey pixels in place. Extend only the last
    // row and column under the next tile, allowing for the level's downscale.
    const paintedSize = size * (1 + (bleed || 2) / 256);
    // Paint in columns so the neighbour covers each extension, even when
    // panning loads the left tile last. The finest grid spans under 1024 rows.
    if (!bleed) tile.style.zIndex = String(coords.x * 1024 + coords.y);
    if (terrainCoverage(left, top, left + paintedSize, top + paintedSize) === "edge") {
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
      loadTile(image, src.path);
      if (!bleed && !tile.style.clipPath) {
        // A cropped parent already has pixels beyond its internal seams.
        if (src.scale > 1) {
          tile.style.boxSizing = "content-box";
          tile.style.padding = "0 2px 2px 0";
        }
        // Reuse the image request. The strip starts one pixel inside the
        // image to avoid a second antialiased edge at the join.
        const extend = () => {
          if (!image.onload) return; // Already evicted by Leaflet.
          image.style.borderImage = `url("${image.src}") 1 / 0 3px 3px 0 / 0 2px 2px 0 stretch`;
        };
        // Let the image initiate the fetch at its own priority before CSS
        // references it. Bundles supply a shared blob URL asynchronously.
        if (image.src) queueMicrotask(extend);
        else {
          image.onload = () => {
            extend();
            done(undefined, tile);
          };
        }
      }
      tile.append(image);
    };
    if (src.geometry) {
      window.clearTimeout(this.releaseTimer);
      const controller = new AbortController();
      this.regionTiles.set(tile, controller);
      this.renderer ??= import("./regional-geometry")
        .then(
          ({ RegionalGeometry }) => new RegionalGeometry(() => this.panStarted || this.zoomChanged),
        )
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
