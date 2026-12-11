import type { Marker } from "leaflet";

// Call after adding the marker so its focusable icon exists.
export function activateMarker(marker: Marker, activate: () => void) {
  marker.on("click", activate);
  marker.getElement()?.addEventListener("keydown", (event) => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      event.stopPropagation();
      activate();
    }
  });
}
