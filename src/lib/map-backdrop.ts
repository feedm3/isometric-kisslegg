import * as L from "leaflet";

// Keep the overview and cloud paintings at their decoded size. Resizing a
// map-wide image at every pinch frame makes mobile browsers repaint the land
// behind the tiles just when it is needed to cover newly exposed ground.
export class MapBackdrop extends L.ImageOverlay {
  override onAdd(map: L.Map) {
    this.on("load", this._reset, this);
    return super.onAdd(map);
  }

  override onRemove(map: L.Map) {
    this.off("load", this._reset, this);
    return super.onRemove(map);
  }

  // Leaflet 1.9 calls these hooks on add, zoom, viewreset and zoomanim.
  protected _reset() {
    this.position(
      this._map.latLngToLayerPoint(this.getBounds().getNorthWest()),
      this._map.getZoom(),
    );
  }

  protected _animateZoom({ center, zoom }: L.ZoomAnimEvent) {
    const map = this._map;
    const centerPoint = map.containerPointToLayerPoint(map.getSize().divideBy(2));
    const origin = map.project(center, zoom).subtract(centerPoint).round();
    this.position(map.project(this.getBounds().getNorthWest(), zoom).subtract(origin), zoom);
  }

  private position(topLeft: L.Point, zoom: number) {
    const image = this.getElement();
    if (!image?.naturalWidth) return;
    const bounds = this.getBounds();
    const size = this._map
      .project(bounds.getSouthEast(), zoom)
      .subtract(this._map.project(bounds.getNorthWest(), zoom));
    image.style.transformOrigin = "0 0";
    image.style.transform = `translate3d(${topLeft.x}px,${topLeft.y}px,0) scale(${size.x / image.naturalWidth},${size.y / image.naturalHeight})`;
  }
}
