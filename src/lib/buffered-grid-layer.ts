import * as L from "leaflet";

export class BufferedGridLayer extends L.GridLayer {
  override getEvents() {
    // CRS.Simple tile coordinates stay valid across camera resets. Leaflet's
    // zoom and viewreset handlers already reposition and update every level.
    const { viewprereset: _invalidateAll, ...events } = super.getEvents?.() ?? {};
    return events;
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
}
