import * as L from "leaflet";
import atlas from "../data/atlas.json";
import type { MapView } from "./map-url";

export function sceneIdeaLayer(map: L.Map, placing: () => boolean, focus: (view: MapView) => void) {
  // Keep the number visible even when the point is directly under a landmark label.
  map.createPane("ideas").style.zIndex = "675";
  function display(
    views: MapView[],
    active: number | undefined,
    pick: (view: MapView, index?: number) => void,
  ) {
    const layer = L.layerGroup().addTo(map);
    function place(position: L.LatLng) {
      const { x, y } = map.project(position, atlas.nativeZoom);
      pick({ x: Number(x.toFixed(2)), y: Number(y.toFixed(2)), zoom: map.getZoom() });
    }
    function click(event: L.LeafletMouseEvent) {
      if (placing()) place(event.latlng);
    }
    const node = map.getContainer();
    function keydown(event: KeyboardEvent) {
      if (placing() && event.target === node && event.key === "Enter") place(map.getCenter());
    }
    map.on("click", click);
    node.addEventListener("keydown", keydown);
    views.forEach((view, index) => {
      const selectable = active === undefined;
      const marker = L.marker(map.unproject([view.x, view.y], atlas.nativeZoom), {
        pane: "ideas",
        title: `Szenenidee ${index + 1}`,
        keyboard: selectable,
        interactive: selectable,
        zIndexOffset: active === index ? 1000 : 0,
        icon: L.divIcon({
          className: `idea-pin${active === index ? " active" : ""}`,
          html: String(index + 1),
          iconSize: [32, 32],
          iconAnchor: [16, 36],
        }),
      }).addTo(layer);
      const edit = () => pick(view, index);
      marker.on("click", edit);
      marker.getElement()?.addEventListener("keydown", (event) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          edit();
        }
      });
    });
    return () => {
      node.removeEventListener("keydown", keydown);
      map.off("click", click);
      layer.remove();
    };
  }
  return { display, focus };
}
