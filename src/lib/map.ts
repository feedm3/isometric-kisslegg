import * as L from "leaflet";
import atlas from "../data/atlas.json";
import region from "../data/region.json";
import settlements from "../data/settlements.json";
import { activities, type MapActivity } from "./map-activities";
import { AtlasTiles } from "./map-tiles";
import { type PlaceId, places, points, type Section } from "./places";
import { streetLife } from "./street-life";

import { enableWheelZoom } from "./wheel-zoom";

type Options = {
  initial: string;
  pick: (id: PlaceId) => void;
  village: (name: string) => void;
  sceneError: (message: string, failed: boolean) => void;
  zoomChanged: (canIn: boolean, canOut: boolean) => void;
};
export function createMap(node: HTMLElement, options: Options) {
  const abort = new AbortController();
  const map = L.map(node, {
    crs: L.CRS.Simple,
    zoomControl: false,
    scrollWheelZoom: false,
    attributionControl: false,
    minZoom: -5,
    maxZoom: 5,
    zoomSnap: 0.25,
    zoomDelta: 0.5,
    zoomAnimation: !window.matchMedia("(prefers-reduced-motion: reduce)").matches,
    fadeAnimation: false,
    maxBoundsViscosity: 1,
    keyboard: true,
  });
  const coord = (pixel: number[]) => map.unproject(L.point(pixel[0], pixel[1]), atlas.nativeZoom);
  const bounds = L.latLngBounds(coord([0, atlas.height]), coord([atlas.width, 0]));
  // Leaflet ignores setView during its CSS zoom. Apply relative inputs in order
  // once settled. An explicit destination supersedes previously queued motion.
  let interactive = false;
  const cameraActions: Array<() => void> = [];
  let cameraFrame = 0;
  function scheduleView() {
    if (!cameraActions.length || cameraFrame) return;
    cameraFrame = requestAnimationFrame(() => {
      cameraFrame = 0;
      if (map.getPane("mapPane")?.classList.contains("leaflet-zoom-anim")) return;
      cameraActions.shift()?.();
      scheduleView();
    });
  }
  function queueMotion(action: () => void) {
    cameraActions.push(action);
    scheduleView();
  }
  const endWheelGesture = enableWheelZoom(map, abort.signal, queueMotion);
  function navigate(action: () => void) {
    endWheelGesture();
    cameraActions.length = 0;
    if (interactive) queueMotion(action);
    else action();
  }
  map.on("zoomend", scheduleView);
  abort.signal.addEventListener("abort", () => cancelAnimationFrame(cameraFrame), { once: true });
  // Herrenstraße between the Ochsen and the junction, including the pavement on narrow screens.
  const home = () => navigate(() => map.setView(coord([2300, 1225]), 4, { animate: false }));
  const showTownOverview = () => {
    const size = map.getSize();
    const zoom = Math.max(
      map.getMinZoom(),
      Math.min(3, atlas.nativeZoom + Math.log2(Math.max(size.x / 3150, size.y / 2250))),
    );
    navigate(() => map.setView(coord([1920, 1470]), zoom, { animate: false }));
  };
  const [west, north, east, south] = region.bounds;
  const extent = L.latLngBounds(coord([west, south]), coord([east, north]));
  let overviewActive = false;
  function showRegion() {
    navigate(() => {
      map.fitBounds(extent, { padding: [12, 12], animate: false });
      overviewActive = true;
    });
  }
  map.on("movestart", () => {
    overviewActive = false;
  });
  function watch(activity: MapActivity) {
    navigate(() => {
      const view = activity.view;
      if ("point" in view) {
        map.setView(coord(view.point), view.zoom, { animate: false });
      } else {
        const [l, t, r, b] = view.bounds;
        map.fitBounds(L.latLngBounds(coord([l, t]), coord([r, b])), {
          padding: [30, 45],
          maxZoom: map.getMaxZoom(),
          animate: false,
        });
      }
    });
  }
  const initialActivity = activities.find((activity) => activity.id === options.initial);
  const initialPlace = places.find((place) => place.id === options.initial);
  if (initialActivity) watch(initialActivity);
  else if (options.initial === "region") showRegion();
  else if (initialPlace) map.setView(coord(points[initialPlace.id]), 3, { animate: false });
  else home();
  map.setMaxBounds(extent);
  map.createPane("overview").style.zIndex = "150";
  L.imageOverlay("/map/region-overview.webp", extent, {
    pane: "overview",
    interactive: false,
    alt: "",
  }).addTo(map);
  const townPreview = L.imageOverlay("/map/overview.webp", bounds, {
    pane: "overview",
    interactive: false,
    alt: "",
  });
  function warmTownPreview() {
    if (map.getZoom() < 0.75 || !map.getBounds().intersects(bounds)) return;
    townPreview.addTo(map);
    map.off("moveend", warmTownPreview);
  }
  map.on("moveend", warmTownPreview);
  warmTownPreview();
  new AtlasTiles({
    bounds: extent,
    noWrap: true,
    minZoom: -5,
    maxZoom: 5,
    maxNativeZoom: atlas.nativeZoom + 2,
    tileSize: 256,
    keepBuffer: 1,
    updateWhenIdle: false,
  }).addTo(map);
  const labels = L.layerGroup().addTo(map);
  const pins = L.layerGroup().addTo(map);
  const major = new Set(region.villages.map((v) => v.name));
  let section: Section = "landmark",
    selected: PlaceId | null = null,
    namesEnabled = true,
    pinsEnabled = true;
  function activate(layer: L.LayerGroup, marker: L.Marker, callback: () => void) {
    marker.on("click", callback).addTo(layer);
    marker.getElement()?.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        event.stopPropagation();
        callback();
      }
    });
  }
  function refreshNames() {
    labels.clearLayers();
    const zoom = map.getZoom();
    const occupied: L.Bounds[] = [];
    if (namesEnabled && zoom < 0.75) {
      // Prefer labels nearest their true anchors, avoiding collisions in the small overview.
      occupied.push(
        ...region.villages.map((v) => {
          const p = map.latLngToContainerPoint(coord(v.point));
          return L.bounds(p.subtract([4, 4]), p.add([4, 4]));
        }),
      );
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
          zIndexOffset: 3000,
          title: village.name,
          alt: village.name,
          icon: L.divIcon({
            className: "village-pin",
            html: label,
            iconSize: [10, 10],
            iconAnchor: [5, 5],
          }),
        });
        activate(labels, marker, () => {
          navigate(() => map.setView(anchor, 2, { animate: false }));
          options.village(village.name);
          node.focus({ preventScroll: true });
        });
      }
    }
    if (namesEnabled && zoom >= -1.75) {
      const view = map.getBounds().pad(0.08);
      for (const settlement of settlements) {
        if (zoom < 0.75 && major.has(settlement.name)) continue;
        if (zoom < 0.25 && ["isolated_dwelling", "neighbourhood"].includes(settlement.kind))
          continue;
        const at = coord(settlement.point);
        if (!view.contains(at)) continue;
        const p = map.latLngToContainerPoint(at);
        const box = L.bounds(p.add([-5, -17]), p.add([settlement.name.length * 8 + 9, 4]));
        if (occupied.some((b) => b.intersects(box))) continue;
        occupied.push(box);
        const label = document.createElement("span");
        label.textContent = settlement.name;
        L.marker(at, {
          interactive: false,
          keyboard: false,
          zIndexOffset: -1500,
          icon: L.divIcon({
            className: "settlement-name",
            html: label,
            iconSize: [1, 1],
            iconAnchor: [0, 14],
          }),
        }).addTo(labels);
      }
    }
  }
  function refreshPins() {
    pins.clearLayers();
    if (!pinsEnabled) return;
    const zoom = map.getZoom();
    const visiblePins: L.Point[] = [];
    for (const place of places) {
      if (place.group !== section && place.id !== selected) continue;
      const at = coord(points[place.id]);
      if (zoom < 0.75) {
        const p = map.latLngToContainerPoint(at);
        if (visiblePins.some((v) => v.distanceTo(p) < 34)) continue;
        visiblePins.push(p);
      }
      const isFood = place.group === "food";
      const tooltip = document.createElement("span");
      tooltip.textContent = place.name;
      const marker = L.marker(at, {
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
        permanent: zoom >= 0.75 && (!isFood || selected === place.id),
        direction: place.id === "park" ? "right" : "top",
        offset: place.id === "park" ? [7, 0] : [0, -6],
        className: "atlas-label",
      });
      activate(pins, marker, () => options.pick(place.id));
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
  map.on("zoomend", limits).on("moveend resize", refreshNames).on("zoomend", refreshPins);
  limits();
  const setStreetLife = streetLife(map, abort.signal, options.sceneError);
  function leaveRoomForGuide() {
    if (window.matchMedia("(max-width:760px)").matches) {
      map.panBy([0, Math.round(map.getSize().y * 0.26)], { animate: false });
    }
  }
  interactive = true;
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
      navigate(() => map.setView(position, Math.max(3, map.getZoom()), { animate: false }));
    },
    home,
    showTownOverview,
    zoom: (inward: boolean) => {
      endWheelGesture();
      queueMotion(() => (inward ? map.zoomIn() : map.zoomOut()));
    },
    focus: (id: PlaceId) =>
      navigate(() => {
        map.setView(coord(points[id]), Math.max(3, map.getZoom()), {
          animate: false,
        });
        leaveRoomForGuide();
      }),
    showRegion,
    activities,
    watch,
    focusVillage: (name: string) =>
      navigate(() => {
        const village = region.villages.find((v) => v.name === name);
        if (village) {
          map.setView(coord(village.point), 2, { animate: false });
          leaveRoomForGuide();
        }
      }),
    showPlaces: (
      nextSection: Section,
      nextSelected: PlaceId | null,
      names: boolean,
      pins: boolean,
    ) => {
      section = nextSection;
      selected = nextSelected;
      namesEnabled = names;
      pinsEnabled = pins;
      refreshNames();
      refreshPins();
    },
    motion: setStreetLife,
    destroy: () => {
      abort.abort();
      observer.disconnect();
      map.off("zoomend", limits);
      map.remove();
    },
  };
}
export type AtlasMap = ReturnType<typeof createMap>;
