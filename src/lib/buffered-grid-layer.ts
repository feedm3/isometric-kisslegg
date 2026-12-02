import * as L from "leaflet";

export class BufferedGridLayer extends L.GridLayer {
  // Provided by Leaflet's GridLayer, omitted from its TypeScript declarations.
  declare protected _resetView: () => void;
  declare protected _setZoomTransforms: (center: L.LatLng, zoom: number) => void;

  private pinchTimer?: number;

  override onAdd(map: L.Map) {
    if (window.matchMedia("(any-pointer: coarse)").matches)
      this.on("tileloadstart", this.positionTile, this);
    return super.onAdd(map);
  }

  private positionTile({ tile }: L.TileEvent) {
    // Leaflet positions each tile once, then pans and scales the whole level.
    // A separate 3D transform per tile consumes the phone's raster budget.
    const position = L.DomUtil.getPosition(tile);
    tile.style.left = `${position.x}px`;
    tile.style.top = `${position.y}px`;
    tile.style.transform = "";
  }

  override onRemove(map: L.Map) {
    this.off("tileloadstart", this.positionTile, this);
    window.clearTimeout(this.pinchTimer);
    this.pinchTimer = undefined;
    return super.onRemove(map);
  }

  override getEvents() {
    // CRS.Simple tile coordinates stay valid across camera resets. Leaflet's
    // zoom and viewreset handlers already reposition and update every level.
    const { viewprereset: _invalidateAll, ...events } = super.getEvents?.() ?? {};
    // A fast pinch can cross several tile levels in a few frames. Transform
    // the painted levels throughout, and refine when the fingers pause or lift.
    const zoom = (event: L.LeafletEvent & { pinch?: boolean }) => {
      window.clearTimeout(this.pinchTimer);
      this.pinchTimer = undefined;
      if (!event.pinch) return events.zoom.call(this, event);
      this._setZoomTransforms(this._map.getCenter(), this._map.getZoom());
      this.pinchTimer = window.setTimeout(() => {
        this.pinchTimer = undefined;
        this._resetView();
      }, 120);
    };
    return {
      ...events,
      zoom,
      move: (event: L.LeafletEvent & { pinch?: boolean }) => {
        if (!event.pinch) events.move?.call(this, event);
      },
      zoomend: (event: L.LeafletEvent) => {
        if (this.pinchTimer !== undefined) zoom(event);
      },
    };
  }

  // Leaflet 1.9 uses this hook for both the initial queue and updates during a pan.
  // Its type declarations omit the hook. Delegate zoom-animation math to Leaflet.
  protected _getTiledPixelBounds(center: L.LatLng): L.Bounds {
    const grid = L.GridLayer.prototype as L.GridLayer & {
      _getTiledPixelBounds(center: L.LatLng): L.Bounds;
    };
    return this.bufferedBounds(grid._getTiledPixelBounds.call(this, center));
  }

  protected bufferedBounds(view: L.Bounds, lead = L.point(0, 0)) {
    const margin = this.getTileSize().divideBy(2);
    return L.bounds(
      view.getTopLeft().subtract(margin).add(lead),
      view.getBottomRight().add(margin).add(lead),
    );
  }
}
