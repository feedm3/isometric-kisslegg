import type * as L from "leaflet";
import atlas from "../data/atlas.json";
import footprint from "../data/footprint.json";
import { BufferedGridLayer } from "./buffered-grid-layer";
import { mapImage } from "./map-asset";
import { needsClouds } from "./map-footprint";

// Small textured tiles follow Leaflet's pan and animated zoom alongside the mist.
export class CloudDetail extends BufferedGridLayer {
  private artwork?: Promise<[HTMLImageElement, HTMLImageElement]>;

  constructor(
    private readonly clouds: L.ImageOverlay,
    private readonly textureUrl: string,
  ) {
    // Leaflet queues at rounded zoom but prunes at the actual fractional zoom.
    super({ pane: "clouds", minZoom: 1.5, noWrap: true, keepBuffer: 1, updateWhenIdle: false });
  }

  override onAdd(map: L.Map) {
    this.on("tileunload", this.releaseCanvas, this);
    return super.onAdd(map);
  }

  override onRemove(map: L.Map) {
    const result = super.onRemove(map); // Leaflet emits tileunload for the whole grid.
    this.off("tileunload", this.releaseCanvas, this);
    return result;
  }

  private releaseCanvas({ tile }: L.TileEvent) {
    // At 2× density a cloud tile can hold 1 MiB of RGBA pixels. Give the
    // backing store back immediately instead of waiting for WebKit to collect it.
    if (tile instanceof HTMLCanvasElement) tile.width = tile.height = 0;
  }

  protected _isValidTile({ x, y, z }: L.Coords) {
    const span = 256 * 2 ** (atlas.nativeZoom - z);
    const l = x * span,
      t = y * span;
    const [west, north, east, south] = footprint.cloudBounds;
    return (
      l < east &&
      l + span > west &&
      t < south &&
      t + span > north &&
      needsClouds(l, t, l + span, t + span)
    );
  }

  private images() {
    if (!this.artwork) {
      const sky = this.clouds.getElement();
      if (!sky) throw new Error("Missing cloud overlay");
      const brush = mapImage();
      brush.src = this.textureUrl;
      this.artwork = Promise.all([sky.decode(), brush.decode()]).then(() => [sky, brush]);
      this.artwork.catch(() => {
        this.artwork = undefined;
      });
    }
    return this.artwork;
  }

  createTile({ x, y, z }: L.Coords, done: L.DoneCallback) {
    const tile = document.createElement("canvas");
    const density = Math.min(window.devicePixelRatio || 1, 2);
    tile.width = tile.height = Math.round(256 * density);
    tile.setAttribute("aria-hidden", "true");
    this.images()
      .then(([sky, brush]) => {
        if (!tile.isConnected) return;
        const ctx = tile.getContext("2d");
        const pattern = ctx?.createPattern(brush, "repeat");
        if (!ctx || !pattern) throw new Error("Cloud texture unavailable");
        ctx.scale(tile.width / 256, tile.height / 256);
        const span = 256 * 2 ** (atlas.nativeZoom - z);
        const left = x * span,
          top = y * span;
        // Preserve the phase and physical size of each wisp across levels and signed tile indices.
        for (const [period, phase, strength] of [
          [1760, 0, z === 2 ? 0.36 : 0.68],
          [448, 77, z === 2 ? 0 : z === 3 ? 0.16 : 0.32],
        ]) {
          // Introduce shorter fibres only when a repeat spans several hundred CSS pixels.
          if (!strength) continue;
          const pixels = (period * 256) / span;
          pattern.setTransform(
            new DOMMatrix()
              .translate(
                (((phase - left) % period) * 256) / span,
                (((phase - top) % period) * 256) / span,
              )
              .scale(pixels / brush.width),
          );
          ctx.globalAlpha = strength;
          ctx.fillStyle = pattern;
          ctx.fillRect(0, 0, 256, 256);
        }
        const [west, north, east, south] = footprint.cloudBounds;
        const sx = sky.naturalWidth / (east - west),
          sy = sky.naturalHeight / (south - north);
        ctx.globalAlpha = 1;
        ctx.globalCompositeOperation = "destination-in";
        ctx.drawImage(
          sky,
          (left - west) * sx,
          (top - north) * sy,
          span * sx,
          span * sy,
          0,
          0,
          256,
          256,
        );
        done(undefined, tile);
      })
      .catch((error: Error) => {
        if (tile.isConnected) done(error, tile);
      });
    return tile;
  }
}
