import type * as L from "leaflet";
import manifest from "../data/network-tracks.json";
import { BufferedGridLayer } from "./buffered-grid-layer";
import { mapImage } from "./map-asset";
import { loadTile, unloadTile } from "./map-bundle-loader";
import { maximumZoom } from "./map-url";

const tiles = new Map(Object.entries(manifest).map(([z, cells]) => [Number(z), new Set(cells)]));

export class NetworkTracks extends BufferedGridLayer {
  constructor() {
    super({
      minZoom: 0,
      maxZoom: maximumZoom,
      maxNativeZoom: 5,
      keepBuffer: 1,
      zIndex: 2,
      noWrap: true,
    });
    this.on("tileunload", ({ tile }: L.TileEvent) => unloadTile(tile as HTMLImageElement));
  }

  protected _isValidTile({ x, y, z }: L.Coords) {
    return tiles.get(z)?.has(`${x}/${y}`) ?? false;
  }

  override createTile({ x, y, z }: L.Coords, done: L.DoneCallback) {
    const image = mapImage();
    image.alt = "";
    image.onload = () => {
      if (image.isConnected) done(undefined, image);
    };
    image.onerror = () => {
      if (image.isConnected) done(new Error("Missing network track tile"), image);
    };
    loadTile(image, `network-tracks/${z}/${x}/${y}.webp`);
    return image;
  }
}
