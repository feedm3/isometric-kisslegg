import * as L from "leaflet";
import atlas from "../data/atlas.json";
import region from "../data/region.json";
import { AtlasTiles } from "./map-tiles";
import { type PlaceId, places, points, type Section } from "./places";
import { vehicleLayer } from "./vehicle-layer";

type Options = {
  initial?: PlaceId | "region";
  pick: (id: PlaceId) => void;
  village: (name: string) => void;
  trafficError: () => void;
  zoomChanged: (canIn: boolean, canOut: boolean) => void;
};
export function createMap(node: HTMLElement, options: Options) {
  const abort = new AbortController();
  const map = L.map(node, {
    crs: L.CRS.Simple,
    zoomControl: false,
    attributionControl: false,
    minZoom: -5,
    maxZoom: 4,
    zoomSnap: 0.25,
    zoomDelta: 0.5,
    zoomAnimation: false,
    fadeAnimation: false,
    maxBoundsViscosity: 1,
    keyboard: true,
  });
  const coord = (pixel: number[]) => map.unproject(L.point(pixel[0], pixel[1]), atlas.nativeZoom);
  const bounds = L.latLngBounds(coord([0, atlas.height]), coord([atlas.width, 0]));
  const home = () => {
    const size = map.getSize();
    const zoom = Math.max(
      map.getMinZoom(),
      Math.min(3, atlas.nativeZoom + Math.log2(Math.max(size.x / 3150, size.y / 2250))),
    );
    map.setView(coord([1920, 1470]), zoom, { animate: false });
  };
  const [west, north, east, south] = region.bounds;
  const extent = L.latLngBounds(coord([west, south]), coord([east, north]));
  let overviewActive = false;
  function showRegion() {
    map.fitBounds(extent, { padding: [12, 12], animate: false });
    overviewActive = true;
  }
  map.on("movestart", () => {
    overviewActive = false;
  });
  if (options.initial === "region") showRegion();
  else if (options.initial) map.setView(coord(points[options.initial]), 3, { animate: false });
  else home();
  map.setMaxBounds(extent);
  map.createPane("overview").style.zIndex = "150";
  const fallback = L.imageOverlay("/map/overview.webp", bounds, {
    interactive: false,
    alt: "",
    pane: "overview",
  });
  new AtlasTiles({
    bounds: extent,
    noWrap: true,
    minZoom: -5,
    maxZoom: 4,
    maxNativeZoom: 3,
    tileSize: 256,
    keepBuffer: 1,
  })
    .on("tileerror", () => {
      if (map.getBounds().intersects(bounds) && !map.hasLayer(fallback)) fallback.addTo(map);
    })
    .addTo(map);
  const labels = L.layerGroup().addTo(map);
  let section: Section = "landmark",
    selected: PlaceId | null = null,
    enabled = true;
  function activate(marker: L.Marker, callback: () => void) {
    marker.on("click", callback).addTo(labels);
    marker.getElement()?.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        event.stopPropagation();
        callback();
      }
    });
  }
  function refreshLabels() {
    labels.clearLayers();
    if (!enabled) return;
    if (map.getZoom() < 0.75) {
      // Prefer labels nearest their true anchors, avoiding collisions in the small overview.
      const occupied = region.villages.map((v) => {
        const p = map.latLngToContainerPoint(coord(v.point));
        return L.bounds(p.subtract([4, 4]), p.add([4, 4]));
      });
      for (const village of region.villages) {
        const anchor = coord(village.point);
        const point = map.latLngToContainerPoint(anchor);
        const width = Math.ceil(village.name.length * 7.7 + 12);
        const label = document.createElement("span");
        label.textContent = village.name;
        const offsets = [
          [8, -11],
          [-width - 8, -11],
          [8, -27],
          [-width - 8, 5],
          [8, 5],
          [-width - 8, -27],
          [8, 23],
          [-width - 8, 23],
          [-width / 2, -48],
          [-width / 2, 28],
        ];
        label.hidden = true;
        for (const [x, y] of offsets) {
          const corner = point.add([x, y]);
          const box = L.bounds(corner.subtract([2, 2]), corner.add([width + 2, 23]));
          const mapWidth = map.getSize().x;
          if (
            point.x >= 0 &&
            point.x <= mapWidth &&
            (corner.x < 2 || corner.x + width > mapWidth - 2)
          )
            continue;
          if (occupied.some((b) => b.intersects(box))) continue;
          occupied.push(box);
          label.hidden = false;
          label.style.left = `${x + 5}px`;
          label.style.top = `${y + 5}px`;
          break;
        }
        const marker = L.marker(anchor, {
          title: village.name,
          alt: village.name,
          icon: L.divIcon({
            className: "village-pin",
            html: label,
            iconSize: [10, 10],
            iconAnchor: [5, 5],
          }),
        });
        activate(marker, () => {
          map.setView(anchor, 2, { animate: false });
          options.village(village.name);
          node.focus({ preventScroll: true });
        });
      }
      return;
    }
    for (const place of places) {
      if (place.group !== section && place.id !== selected) continue;
      const isFood = place.group === "food";
      const tooltip = document.createElement("span");
      tooltip.textContent = place.name;
      const marker = L.marker(coord(points[place.id]), {
        title: place.name,
        alt: place.name,
        keyboard: true,
        icon: L.divIcon({
          className: isFood ? "atlas-pin food-pin" : "atlas-pin",
          html: "<span></span>",
          iconSize: [20, 20],
          iconAnchor: [10, 10],
        }),
      }).bindTooltip(tooltip, {
        permanent: !isFood || selected === place.id,
        direction: place.id === "park" ? "right" : "top",
        offset: place.id === "park" ? [7, 0] : [0, -6],
        className: "atlas-label",
      });
      activate(marker, () => options.pick(place.id));
    }
  }
  function limits() {
    const size = map.getSize();
    const fit =
      atlas.nativeZoom +
      Math.log2(
        Math.min(
          Math.max(1, size.x - 24) / (east - west),
          Math.max(1, size.y - 24) / (south - north),
        ),
      );
    map.setMinZoom(Math.max(-5, Math.min(1, Math.floor(fit * 4) / 4)));
    options.zoomChanged(map.getZoom() < map.getMaxZoom(), map.getZoom() > map.getMinZoom());
  }
  function resize() {
    const wasOverview = overviewActive;
    map.invalidateSize();
    limits();
    if (wasOverview) showRegion();
  }
  const observer = new ResizeObserver(resize);
  observer.observe(node);
  map.on("zoomend", limits).on("zoomend resize", refreshLabels);
  limits();
  let setPlaying: ((v: boolean) => void) | undefined;
  let playing = false;
  function loadTrafficWhenVisible() {
    if (map.getZoom() < 0.75 || !map.getBounds().intersects(bounds)) return;
    map.off("moveend", loadTrafficWhenVisible);
    vehicleLayer(map, abort.signal)
      .then((fn) => {
        setPlaying = fn;
        fn(playing);
      })
      .catch(() => {
        if (!abort.signal.aborted) options.trafficError();
      });
  }
  map.on("moveend", loadTrafficWhenVisible);
  loadTrafficWhenVisible();
  function leaveRoomForGuide() {
    if (window.matchMedia("(max-width:760px)").matches) {
      map.panBy([0, Math.round(map.getSize().y * 0.26)], { animate: false });
    }
  }
  let location: L.CircleMarker | undefined;
  return {
    locate: (point: number[] | null) => {
      location?.remove();
      location = undefined;
      if (!point) return;
      const position = coord(point);
      location = L.circleMarker(position, {
        radius: 7,
        color: "#fff",
        weight: 3,
        fillColor: "#1773bf",
        fillOpacity: 1,
        className: "current-location",
        interactive: false,
        pane: "markerPane",
      }).addTo(map);
      map.setView(position, Math.max(3, map.getZoom()), { animate: false });
    },
    home,
    zoom: (inward: boolean) => (inward ? map.zoomIn() : map.zoomOut()),
    focus: (id: PlaceId | "junction") => {
      map.setView(coord(points[id]), Math.min(4, Math.max(3, map.getZoom())), {
        animate: false,
      });
      if (id !== "junction") leaveRoomForGuide();
    },
    showRegion,
    focusVillage: (name: string) => {
      const village = region.villages.find((v) => v.name === name);
      if (village) {
        map.setView(coord(village.point), 2, { animate: false });
        leaveRoomForGuide();
      }
    },
    showPlaces: (nextSection: Section, nextSelected: PlaceId | null, nextEnabled: boolean) => {
      section = nextSection;
      selected = nextSelected;
      enabled = nextEnabled;
      refreshLabels();
    },
    traffic: (enabled: boolean) => {
      playing = enabled;
      setPlaying?.(enabled);
    },
    destroy: () => {
      abort.abort();
      observer.disconnect();
      map.off("zoomend", limits);
      map.remove();
    },
  };
}
export type AtlasMap = ReturnType<typeof createMap>;
