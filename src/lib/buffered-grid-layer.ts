import * as L from "leaflet";

export class BufferedGridLayer extends L.GridLayer {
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
}
