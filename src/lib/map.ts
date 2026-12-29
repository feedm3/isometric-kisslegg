import * as L from "leaflet";
import atlas from "../data/atlas.json";
import footprint from "../data/footprint.json";
import region from "../data/region.json";
import settlements from "../data/settlements.json";
import { CloudDetail } from "./cloud-detail";
import { cloudShadows } from "./cloud-shadows";
import { homeView } from "./home-view";
import { type MapActivity, mapActivities, type SceneBounds } from "./map-activities";
import { actorPicker } from "./map-actor";
import { mapAsset } from "./map-asset";
import { deferBackdrops, MapBackdrop, paintTouchBackdrop } from "./map-backdrop";
import { mapClock } from "./map-clock";
import { followCamera, type Tracking } from "./map-follow";
import { containsPoint, limitToLand, needsClouds } from "./map-footprint";
import { activateMarker } from "./map-marker";
import { highlightDiameter, mapSelection, sceneCircle } from "./map-selection";
import { maximumTileZoom } from "./map-tile-source";
import { AtlasTiles } from "./map-tiles";
import {
  type MapView,
  mapViewAt,
  maximumZoom,
  minimumZoom,
  replaceMapView,
  zoomAround,
} from "./map-url";
import { NetworkTracks } from "./network-tracks";
import { type PlaceId, places, points } from "./places";
import type { RouteState, routePreview } from "./route-preview";
import type { sceneIdeaLayer } from "./scene-idea-layer";
import { figureZoom, storyZoom, visibility } from "./scene-visibility";
import { streetLife } from "./street-life";
import { surprisePicker } from "./surprise";
import { enableWheelZoom } from "./wheel-zoom";

const villages = region.villages.filter(({ point: [x, y] }) => containsPoint(x, y));
const visibleSettlements = settlements.filter(({ point: [x, y] }) => containsPoint(x, y));

// Leaflet 1.9 routes keyboard, inertia and setView through _getBoundsOffset.
// Pointer drags use the draggable's predrag event before the pane is painted.
const leafletMap = L.Map.prototype as L.Map & {
  _getBoundsOffset(view: L.Bounds, bounds: L.LatLngBounds, zoom: number): L.Point;
  _animateZoom(center: L.LatLng, zoom: number, startAnim?: boolean, noUpdate?: boolean): void;
  _onPanTransitionStep(): void;
  _moveStart(zoomChanged: boolean, noMoveStart?: boolean): L.Map;
  _move(center: L.LatLng, zoom?: number, data?: { pinch?: boolean }, silent?: boolean): L.Map;
  _moveEnd(zoomChanged: boolean): L.Map;
};
function touchWebKit() {
  return (
    L.Browser.webkit && !L.Browser.chrome && window.matchMedia("(any-pointer: coarse)").matches
  );
}

function reducedMotion() {
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

class AtlasViewport extends L.Map {
  private correction?: { frame: number; finish: () => void };
  private pendingZoomEnd = false;

  zoomInProgress() {
    return !!this.correction || this.getPane("mapPane")?.classList.contains("leaflet-zoom-anim");
  }

  finishZoom() {
    this.correction?.finish();
  }

  override remove() {
    if (this.correction) cancelAnimationFrame(this.correction.frame);
    this.correction = undefined;
    return super.remove();
  }

  private landOffset(center: L.Point, zoom: number) {
    const scale = this.getZoomScale(zoom, atlas.nativeZoom);
    const target = limitToLand(center.x / scale, center.y / scale);
    return L.point(target.x * scale, target.y * scale).subtract(center);
  }
  _getBoundsOffset(view: L.Bounds, bounds: L.LatLngBounds, zoom = this.getZoom()) {
    const offset = leafletMap._getBoundsOffset.call(this, view, bounds, zoom);
    return offset.add(this.landOffset(view.getCenter().add(offset), zoom));
  }

  // TouchZoom retains its own destination. It can cancel the final pinch
  // frame and send that raw destination directly to either zoom path.
  private landCenter(center: L.LatLng) {
    const p = this.project(center, atlas.nativeZoom);
    const target = limitToLand(p.x, p.y);
    return p.x === target.x && p.y === target.y
      ? center
      : this.unproject(L.point(target.x, target.y), atlas.nativeZoom);
  }

  _animateZoom(center: L.LatLng, zoom: number, startAnim?: boolean, noUpdate?: boolean) {
    // A document touchend or a queued button zoom can outlive the map.
    if (!this.getPane("mapPane")) return;
    if (!touchWebKit()) {
      leafletMap._animateZoom.call(this, this.landCenter(center), zoom, startAnim, noUpdate);
      return;
    }

    // On iOS Leaflet's CSS transition can blank the whole scene pane. Use
    // the live pinch path for releases, buttons and double taps alike.
    this.finishZoom();
    const from = this.getCenter();
    const initial = this.getZoom();
    const finish = () => {
      if (this.correction) cancelAnimationFrame(this.correction.frame);
      this.correction = undefined;
      // Even at an exact snap, reproject the final center, restore Retina
      // detail and pair zoomstart with zoomend so following can resume.
      this._move(center, zoom, undefined, true);
      this.fire("zoom").fire("move");
      this._moveEnd(true);
    };
    if (initial === zoom || reducedMotion()) return finish();

    const start = performance.now();
    const ratio = this.getZoomScale(zoom, initial);
    const step = () => {
      const t = (performance.now() - start) / 140;
      if (t >= 1) return finish();
      const progress = 1 - (1 - t) ** 3;
      const scale = 1 + (ratio - 1) * progress;
      // Interpolate in screen space to keep a double tap's anchor fixed.
      const mix = (progress * ratio) / scale;
      const at = L.latLng(
        from.lat + (center.lat - from.lat) * mix,
        from.lng + (center.lng - from.lng) * mix,
      );
      correction.frame = requestAnimationFrame(step);
      this._move(at, this.getScaleZoom(scale, initial), { pinch: true });
    };
    const correction = { frame: requestAnimationFrame(step), finish };
    this.correction = correction;
  }

  // With reduced motion a pinch ends via Leaflet's _resetView. At an exact
  // snap it sees no further change, but the live zoom still needs its zoomend.
  // Resize also emits moveend, without going through this gesture boundary.
  _moveStart(zoomChanged: boolean, noMoveStart?: boolean) {
    if (zoomChanged) this.pendingZoomEnd = true;
    return leafletMap._moveStart.call(this, zoomChanged, noMoveStart);
  }

  _moveEnd(zoomChanged: boolean) {
    const finishZoom = zoomChanged || this.pendingZoomEnd;
    this.pendingZoomEnd = false;
    return leafletMap._moveEnd.call(this, finishZoom);
  }

  _move(center: L.LatLng, zoom = this.getZoom(), data?: { pinch?: boolean }, silent?: boolean) {
    if (!this.getPane("mapPane")) return this;
    return leafletMap._move.call(this, this.landCenter(center), zoom, data, silent);
  }

  private limitPane(position: L.Point) {
    const center = this.getPixelOrigin().add(this.getSize().divideBy(2)).subtract(position);
    const offset = this.landOffset(center, this.getZoom());
    // Keep Leaflet's subpixel easing intact on the approach to a stop.
    return offset.x || offset.y ? position.subtract(offset) : position;
  }

  // A fling between two inland endpoints can still cross a concave bay.
  _onPanTransitionStep() {
    const pane = this.getPane("mapPane");
    if (pane) L.DomUtil.setPosition(pane, this.limitPane(L.DomUtil.getPosition(pane)));
    leafletMap._onPanTransitionStep.call(this);
  }

  constrainDrag() {
    const drag = (this.dragging as L.Handler & { _draggable: L.Draggable & { _newPos: L.Point } })
      ._draggable;
    drag.on("predrag", () => {
      drag._newPos = this.limitPane(drag._newPos);
    });
  }

  sharedView?: MapView;

  // Make room for a shared center at the target scale before Leaflet clamps it.
  sharedFrame(zoom: number, size: L.Point) {
    if (!this.sharedView) return;
    const { x, y } = this.sharedView;
    const center = L.point(x, y).multiplyBy(this.getZoomScale(zoom, atlas.nativeZoom));
    const half = size.divideBy(2);
    return L.latLngBounds(
      this.unproject(center.subtract(half), zoom),
      this.unproject(center.add(half), zoom),
    );
  }

  allowSharedFrame(zoom: number, size: L.Point) {
    const current = this.options.maxBounds;
    const frame = this.sharedFrame(zoom, size);
    if (frame && current instanceof L.LatLngBounds && !current.contains(frame)) {
      this.setMaxBounds(
        L.latLngBounds(current.getSouthWest(), current.getNorthEast()).extend(frame),
      );
    }
  }

  override setView(center: L.LatLngExpression, zoom?: number, options?: L.ZoomPanOptions) {
    this.finishZoom();
    if (this.sharedView && zoom !== undefined) {
      const target = Math.max(this.getMinZoom(), Math.min(this.getMaxZoom(), zoom));
      this.allowSharedFrame(target, this.getSize());
    }
    return super.setView(center, zoom, options);
  }
}

type Options = {
  sceneBounds: SceneBounds;
  editor: { routePreview: typeof routePreview; sceneIdeaLayer: typeof sceneIdeaLayer } | null;
  initial: string;
  initialView: MapView | null;
  pickActivity: (activity: MapActivity) => void;
  routeChanged: (state: RouteState | null) => void;
  emptyTap: () => void;
  village: () => void;
  cancelLocation: () => void;
  manualPan: () => void;
  sceneError: (message: string, failed: boolean) => void;
  trackingChanged: (state: Tracking) => void;
  zoomChanged: (canIn: boolean, canOut: boolean) => void;
};
export function createMap(node: HTMLElement, options: Options) {
  const abort = new AbortController();
  const clock = mapClock();
  const map = new AtlasViewport(node, {
    crs: L.CRS.Simple,
    zoomControl: false,
    doubleClickZoom: !options.editor,
    scrollWheelZoom: false,
    trackResize: false, // The ResizeObserver also tracks changes to the guide width.
    attributionControl: false,
    minZoom: minimumZoom,
    maxZoom: maximumZoom,
    bounceAtZoomLimits: false,
    zoomSnap: 0.25,
    zoomDelta: 0.5,
    // Route exact snaps through _animateZoom even with reduced motion.
    // Leaflet's _resetView skips zoomend when the last live zoom matches.
    zoomAnimation: touchWebKit() || !reducedMotion(),
    fadeAnimation: false,
    maxBoundsViscosity: 1,
    keyboard: false, // Handle keys once, including before the map has focus.
  });
  // Finish before Leaflet reads the starting scale and anchor of a new gesture.
  node.addEventListener(
    "touchstart",
    () => {
      // The first finger of a new pinch can arrive before the second.
      if (map.zoomInProgress()) map.fire("zoompreview");
      map.finishZoom();
    },
    {
      capture: true,
      passive: true,
      signal: abort.signal,
    },
  );
  map.constrainDrag();
  const coord = (pixel: number[]) => map.unproject(L.point(pixel[0], pixel[1]), atlas.nativeZoom);
  const selection = mapSelection(map, coord);
  let placing = !!options.editor;
  const tracking = followCamera(
    map,
    clock.seconds,
    coord,
    abort.signal,
    options.trackingChanged,
    () => {
      selection.clear();
      options.manualPan();
      saveView();
    },
  );
  let liveMotion = false;
  function motion(value: boolean) {
    life.motion(value);
    setCloudShadows(value);
    tracking.play(value);
  }
  const route = options.editor
    ? options.editor.routePreview(
        map,
        coord,
        clock,
        tracking,
        selection,
        motion,
        frameRoute,
        options.routeChanged,
      )
    : undefined;
  let previousView: { center: L.LatLng; zoom: number } | undefined;
  const activities = mapActivities(options.sceneBounds);
  const surprise = surprisePicker(activities);
  const bounds = L.latLngBounds(coord([0, atlas.height]), coord([atlas.width, 0]));
  // Frame the original survey. Fitting the hidden terrain apron instead
  // would cost a quarter zoom step on common phone and desktop sizes.
  const extent = L.latLngBounds(footprint.outline.map(coord));
  // The mist can also clear over a surveyed yard beyond the traffic cut.
  // Keep the overview framing, but let a drag reach the full camera contour.
  const panExtent = L.latLngBounds(footprint.camera.map(coord)).extend(extent);
  const sizeInPixels = map
    .project(extent.getSouthEast(), atlas.nativeZoom)
    .subtract(map.project(extent.getNorthWest(), atlas.nativeZoom));
  const [west, north, east, south] = footprint.bounds;
  const terrain = L.latLngBounds(coord([west, south]), coord([east, north]));
  function fitPanBounds(zoom: number) {
    const allowed = L.latLngBounds(panExtent.getSouthWest(), panExtent.getNorthEast());
    const frame = map.sharedFrame(zoom, map.getSize());
    if (frame) allowed.extend(frame);
    const current = map.options.maxBounds;
    if (!(current instanceof L.LatLngBounds && allowed.equals(current))) map.setMaxBounds(allowed);
  }
  // Leaflet ignores setView during its CSS zoom. Apply relative inputs in order
  // once settled. An explicit destination supersedes previously queued motion.
  let interactive = false;
  let destination: (() => void) | undefined;
  const cameraActions: Array<() => void> = [];
  let cameraFrame = 0;
  function scheduleView() {
    if ((!destination && !cameraActions.length) || cameraFrame) return;
    cameraFrame = requestAnimationFrame(() => {
      cameraFrame = 0;
      if (map.zoomInProgress()) return;
      const action = destination ?? cameraActions.shift();
      destination = undefined;
      action?.();
      scheduleView();
    });
  }
  function queueMotion(action: () => void) {
    cameraActions.push(action);
    scheduleView();
  }
  const endWheelGesture = enableWheelZoom(map, abort.signal, queueMotion);
  let urlTimer: number | undefined;
  let locationView = false;
  let panStart: L.LatLng | undefined;
  function saveView() {
    if (locationView || tracking.active() || route?.active()) return;
    replaceMapView(mapViewAt(map.project(map.getCenter(), atlas.nativeZoom), map.getZoom()));
  }
  function scheduleMapUrl() {
    if (panStart && map.project(panStart).distanceTo(map.project(map.getCenter())) > 1)
      locationView = false;
    panStart = undefined;
    window.clearTimeout(urlTimer);
    const href = window.location.href;
    urlTimer = window.setTimeout(() => {
      if (window.location.href !== href) return;
      saveView();
    }, 100);
  }
  function stopWatching() {
    options.cancelLocation();
    // Closing a selection during a zoom must also cancel its pending camera
    // move. Keep any relative zoom steps the visitor requested after it.
    destination = undefined;
    tracking.stop();
    selection.clear();
    if (route?.active()) {
      route.clear();
      motion(liveMotion);
    }
  }
  function navigate(action: () => void, keepUrl = false) {
    stopWatching();
    window.clearTimeout(urlTimer);
    endWheelGesture();
    cameraActions.length = 0;
    const apply = () => {
      locationView = false;
      panStart = undefined;
      const leavingSharedView = keepUrl && map.sharedView !== undefined;
      if (leavingSharedView) {
        map.sharedView = undefined;
        // setMaxBounds would start panning the old view before the destination is applied.
        map.options.maxBounds = panExtent;
      }
      action();
      if (leavingSharedView) limits();
      // Named destinations own their URL. Locating keeps the device fix private.
      if (keepUrl) window.clearTimeout(urlTimer);
    };
    if (interactive) {
      destination = apply;
      scheduleView();
    } else apply();
  }
  map.on("zoomend", scheduleView);
  abort.signal.addEventListener("abort", () => cancelAnimationFrame(cameraFrame), { once: true });
  const home = () =>
    navigate(
      () => map.setView(coord([homeView.x, homeView.y]), homeView.zoom, { animate: false }),
      true,
    );
  function showFrame(view: MapView) {
    view = { ...view, ...limitToLand(view.x, view.y) };
    map.sharedView = view;
    map.setMinZoom(Math.min(map.getMinZoom(), view.zoom));
    map.setView(coord([view.x, view.y]), view.zoom, { animate: false });
  }
  const restore = (view: MapView) => navigate(() => showFrame(view));
  function frameRoute(bounds: L.LatLngBounds, closeZoom: number) {
    // At region scale, ordinary pan limits can push the far end of a
    // route under the timeline. Allow this frame just like a shared view.
    const short = window.matchMedia("(max-height: 540px)").matches;
    const top = short ? 68 : 85;
    const bottom = short ? 147 : 255;
    map.setMinZoom(minimumZoom);
    const padding = L.point(64, Math.min(map.getSize().y - 1, top + bottom));
    const zoom = Math.min(closeZoom, map.getBoundsZoom(bounds, false, padding));
    const center = map.project(bounds.getCenter(), zoom).add([0, (bottom - top) / 2]);
    showFrame(mapViewAt(map.project(map.unproject(center, zoom), atlas.nativeZoom), zoom));
    limits();
  }
  const showTownOverview = () => {
    const size = map.getSize();
    const zoom = Math.max(
      map.getMinZoom(),
      Math.min(3, atlas.nativeZoom + Math.log2(Math.max(size.x / 3150, size.y / 2250))),
    );
    navigate(() => map.setView(coord([1920, 1470]), zoom, { animate: false }));
  };
  let overviewActive = false;
  function showRegion() {
    navigate(() => {
      map.fitBounds(extent, { padding: [12, 12], animate: false });
      overviewActive = true;
    }, true);
  }
  map.on("movestart", () => {
    overviewActive = false;
    window.clearTimeout(urlTimer);
  });
  function activityZoom(view: Extract<MapActivity["view"], { point: number[] }>, size: L.Point) {
    return zoomAround(
      view.point,
      view.zoom,
      view.around,
      size.x,
      view.reframeOnPick ? size.y : undefined,
    );
  }
  function watch(activity: MapActivity) {
    // When switching vehicles, inspect the instant the user picked on the map.
    const pickedTime = route && activity.picked ? clock.seconds() : undefined;
    // A repeat tap on a centred aircraft must keep a manual close-up.
    // Capture the current selection before navigate clears it.
    const switchingFlight = tracking.active() && activity.landmarkAt && activity.pointAt;
    const sameRide = tracking.active() && selection.matches(activity.id);
    navigate(() => {
      const { view, pointAt, storyAt } = activity;
      const scene = activities.find((entry) => entry.id === activity.id);
      // A place outlasts its figures on the way out. Follow them only while they show.
      const minZoom = Math.max(
        (scene?.routeLayer ?? scene?.layer)?.minZoom ?? -Infinity,
        activity.picked?.minZoom ?? -Infinity,
        activity.followMinZoom ?? (storyAt ? figureZoom : -Infinity),
      );
      const anchor = selection.select(
        activity,
        route && pointAt ? -Infinity : minZoom,
        scene?.groupBounds,
      );
      if ("point" in view) {
        const framed = activityZoom(view, map.getSize());
        const zoom =
          activity.picked && (sameRide || !view.reframeOnPick)
            ? Math.max(map.getZoom(), framed)
            : framed;
        if (route && pointAt) {
          if (!interactive) map.setView(coord(view.point), zoom, { animate: false });
          else {
            previousView ??= { center: map.getCenter(), zoom: map.getZoom() };
            motion(false);
          }
          void route.start(activity, pointAt, zoom, pickedTime);
          return;
        }
        const elapsed = clock.seconds();
        const point = storyAt?.(elapsed).point ?? pointAt?.(elapsed);
        const inAtlas = point && containsPoint(point[0], point[1]);
        // An actor due within 45 seconds is awaited where the camera picks it
        // up. A longer wait is spent at the scene's own place.
        const wait = (!point && activity.arrival?.(elapsed)) || 0;
        const pickup = wait > 0 && wait <= 45 ? pointAt?.(elapsed + wait + 0.1) : undefined;
        map.setView(coord(inAtlas ? point : (pickup ?? view.point)), zoom, { animate: false });
        if (!activity.id) saveView();
        if (pointAt) {
          tracking.start((time) => {
            const story = storyAt?.(time);
            const target = story?.point ?? pointAt(time);
            if (target && containsPoint(target[0], target[1]))
              selection.show(target, !story || !!story.actor);
            else selection.hide();
            return target;
          }, minZoom);
        } else if (anchor) selection.show(anchor);
      } else {
        const [l, t, r, b] = view.bounds;
        map.fitBounds(L.latLngBounds(coord([l, t]), coord([r, b])), {
          padding: [30, 45],
          maxZoom: map.getMaxZoom(),
          animate: false,
        });
      }
    }, true);
    // Keep the focused camera switch mounted until the map can change
    // views after a zoom. Cancelling the queued visit also ends the wait.
    if (switchingFlight && destination) tracking.pending();
  }
  const pick = actorPicker(
    node,
    activities,
    clock.seconds,
    options.pickActivity,
    abort.signal,
    () => !placing,
  );
  map.on("click", (event: L.LeafletMouseEvent) =>
    pick.click(
      event.originalEvent,
      () => {
        options.emptyTap();
        if (!options.editor) life.tap(event.latlng, tiles);
      },
      () => {
        if (map.doubleClickZoom.enabled())
          map.setZoomAround(event.containerPoint, map.getZoom() + (map.options.zoomDelta ?? 0.5));
      },
    ),
  );
  map.on("dblclick zoomstart dragstart", pick.cancel);
  const initialActivity = activities.find((activity) => activity.id === options.initial);
  const initialPlace = places.find((place) => place.id === options.initial);
  if (initialActivity) watch(initialActivity);
  else if (options.initial === "region") showRegion();
  else if (initialPlace) map.setView(coord(points[initialPlace.id]), 3, { animate: false });
  else if (options.initialView) restore(options.initialView);
  else home();
  fitPanBounds(map.getZoom());
  map.createPane("overview").style.zIndex = "150";
  const regionPreview = new MapBackdrop(mapAsset("region-overview.webp"), terrain, {
    pane: "overview",
    interactive: false,
    alt: "",
  });
  const [cloudWest, cloudNorth, cloudEast, cloudSouth] = footprint.cloudBounds;
  const cloudPane = map.createPane("clouds");
  cloudPane.style.zIndex = "480";
  cloudPane.style.pointerEvents = "none";
  const clouds = new MapBackdrop(
    mapAsset("clouds.webp"),
    L.latLngBounds(coord([cloudWest, cloudSouth]), coord([cloudEast, cloudNorth])),
    { pane: "clouds", interactive: false, alt: "" },
  );
  const cloudLayers = L.layerGroup([
    clouds,
    new CloudDetail(clouds, mapAsset("cloud-detail.webp")),
  ]);
  function updateClouds() {
    // Preload the feathered bank while approaching the edge. Keep its large image
    // out of the street-level compositor while the whole viewport is inland.
    // Keep a viewport of lead for a fast drag or pinch. Individual texture
    // tiles still test their own bounds so a clear farm needs no canvases.
    const view = map.getBounds().pad(1);
    const nw = map.project(view.getNorthWest(), atlas.nativeZoom);
    const se = map.project(view.getSouthEast(), atlas.nativeZoom);
    if (!needsClouds(nw.x, nw.y, se.x, se.y)) cloudLayers.remove();
    else if (!map.hasLayer(cloudLayers)) cloudLayers.addTo(map);
  }
  map.on("move resize", updateClouds);
  updateClouds();
  const townPreview = new MapBackdrop(mapAsset("overview.webp"), bounds, {
    pane: "overview",
    interactive: false,
    alt: "",
  });
  function warmTownPreview() {
    if (map.getZoom() < 0.75 || !map.getBounds().intersects(bounds)) return;
    townPreview.addTo(map);
    map.off("moveend", warmTownPreview);
  }
  // Deep in town the opaque town painting covers three viewports across.
  // Give the outer painting a head start at the first gesture or any failure.
  const inTown = map.getZoom() >= 0.75 && bounds.contains(map.getBounds().pad(1));
  function warmRegion() {
    map.off("movestart move resize", warmRegion);
    node.removeEventListener("pointerdown", warmRegion);
    townPreview.off("error", warmRegion);
    if (!abort.signal.aborted && !map.hasLayer(regionPreview))
      regionPreview.addTo(map).bringToBack();
  }
  if (inTown) {
    // Follow cameras can pan without movestart, and a pinch can span several
    // zoom levels before Leaflet settles on the next tile grid.
    map.on("movestart move resize", warmRegion);
    node.addEventListener("pointerdown", warmRegion, { once: true, signal: abort.signal });
    townPreview.once("error", warmRegion);
  }
  window.addEventListener(
    "online",
    () => {
      for (const layer of [regionPreview, townPreview, clouds]) {
        const image = layer.getElement();
        if (map.hasLayer(layer) && image?.complete && !image.naturalWidth) layer.setUrl(image.src);
      }
    },
    { signal: abort.signal },
  );
  const lifeReady = deferBackdrops(
    map,
    map.getPane("overview") ?? node,
    () => {
      if (!inTown) warmRegion();
      map.on("moveend", warmTownPreview);
      warmTownPreview();
    },
    abort.signal,
  );
  paintTouchBackdrop(
    map,
    { region: regionPreview, town: townPreview, clouds },
    abort.signal,
    !!lifeReady,
  );
  const tiles = new AtlasTiles({
    bounds: terrain,
    noWrap: true,
    minZoom: minimumZoom,
    maxZoom: maximumZoom,
    maxNativeZoom: maximumTileZoom,
    tileSize: 256,
    keepBuffer: 1,
    updateWhenIdle: false,
  });
  if (lifeReady) tiles.once("tileerror", lifeReady.reveal);
  if (inTown) tiles.once("tileerror", warmRegion);
  tiles.addTo(map);
  // Drop the opening patch once the real grid paints or the camera leaves it.
  const opening = node.querySelector(".opening-map")?.shadowRoot;
  if (opening) {
    const clearOpening = () => {
      opening.replaceChildren();
      tiles.off("load", clearOpening);
      map.off("movestart resize", clearOpening);
    };
    tiles.on("load", clearOpening);
    map.on("movestart resize", clearOpening);
  }
  new NetworkTracks().addTo(map);
  const labels = L.layerGroup().addTo(map);
  const major = new Set(villages.map((v) => v.name));
  let namesEnabled = true;
  // Reserve the entire motion envelope, including props that disappear
  // between poses. An OSM settlement node can sit right inside a scene.
  const stories = activities.flatMap(({ groupBounds, layer }) =>
    groupBounds ? [{ ...sceneCircle(groupBounds), minZoom: layer.minZoom }] : [],
  );
  let nameCenter: L.Point | undefined;
  let nameZoom: number | undefined;
  function refreshNames() {
    const center = map.project(map.getCenter());
    const unchangedScale = nameZoom === map.getZoom();
    if (
      tracking.active() &&
      unchangedScale &&
      namesEnabled &&
      nameCenter &&
      (center.distanceTo(nameCenter) < 80 ||
        document.activeElement?.classList.contains("village-pin"))
    )
      return;
    nameCenter = center;
    nameZoom = map.getZoom();
    labels.clearLayers();
    const zoom = map.getZoom();
    if (!namesEnabled || zoom >= 4) return;
    const occupied: L.Bounds[] = [];
    if (zoom < 0.75) {
      const anchors = villages.map((v) => map.latLngToContainerPoint(coord(v.point)));
      occupied.push(...anchors.map((p) => L.bounds(p.subtract([4, 4]), p.add([4, 4]))));
      const size = map.getSize();
      for (const [i, village] of villages.entries()) {
        const point = anchors[i];
        const anchor = coord(village.point);
        const label = document.createElement("span");
        label.textContent = village.name;
        const marker = L.marker(anchor, {
          interactive: !options.editor,
          keyboard: !options.editor,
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
        marker.addTo(labels);
        if (!options.editor)
          activateMarker(marker, () => {
            navigate(() => map.setView(anchor, 2, { animate: false }));
            options.village();
            node.focus({ preventScroll: true });
          });
        // The font and padding determine the actual space this label occupies.
        const width = label.offsetWidth,
          height = label.offsetHeight;
        const gap = 8;
        const offsets = [
          [gap, -height / 2],
          [-width - gap, -height / 2],
          [-width / 2, -height - gap],
          [-width / 2, gap],
          [0, -height - gap],
          [-width, -height - gap],
          [0, gap],
          [-width, gap],
        ];
        label.hidden = true;
        for (const [x, y] of offsets) {
          const left = point.x + x,
            top = point.y + y;
          const right = left + width,
            bottom = top + height;
          if (left < 2 || right > size.x - 2 || top < 2 || bottom > size.y - 2) continue;
          const box = L.bounds([left - 2, top - 2], [right + 2, bottom + 2]);
          if (occupied.some((b) => b.intersects(box))) continue;
          // Even a collision-free label can appear to belong to its neighbour.
          if (
            anchors.some(
              (p) =>
                p !== point &&
                Math.hypot(
                  Math.max(left - p.x, p.x - right, 0),
                  Math.max(top - p.y, p.y - bottom, 0),
                ) <
                  gap + 5,
            )
          )
            continue;
          occupied.push(box);
          label.style.left = `calc(50% + ${x}px)`;
          label.style.top = `calc(50% + ${y}px)`;
          label.hidden = false;
          break;
        }
      }
    }
    if (zoom >= -1.75) {
      const view = map.getBounds().pad(0.08);
      const scale = map.getZoomScale(zoom, atlas.nativeZoom);
      for (const settlement of visibleSettlements) {
        if (zoom < 0.75 && major.has(settlement.name)) continue;
        if (zoom < 0.25 && ["isolated_dwelling", "neighbourhood"].includes(settlement.kind))
          continue;
        const at = coord(settlement.point);
        if (!view.contains(at)) continue;
        const p = map.latLngToContainerPoint(at);
        const [x, y] = settlement.point;
        const width = settlement.name.length * 8 + 9;
        let offset = 0;
        for (const story of stories) {
          if (!visibility(zoom, story.minZoom)) continue;
          // The highlight ring has a minimum size. A wide view only keeps the
          // artwork itself clear, so that names stay close to their place.
          const diameter =
            zoom < storyZoom ? story.span * scale : highlightDiameter(story.span, scale);
          const radius = diameter / 2;
          const dx = (story.x - x) * scale,
            dy = (story.y - y) * scale;
          if (dx - radius > width || dx + radius < -5) continue;
          if (dy - radius <= 4 && dy + radius >= -17)
            offset = Math.max(offset, Math.ceil(dy + radius) + 26);
        }
        const box = L.bounds(p.add([-5, offset - 17]), p.add([width, offset + 4]));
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
            iconAnchor: [0, 14 - offset],
          }),
        }).addTo(labels);
      }
    }
  }
  function limits() {
    const size = map.getSize();
    const fit =
      atlas.nativeZoom +
      Math.log2(
        Math.min(
          Math.max(1, size.x - 24) / sizeInPixels.x,
          Math.max(1, size.y - 24) / sizeInPixels.y,
        ),
      );
    const minimum = Math.max(minimumZoom, Math.min(1, Math.floor(fit * 4) / 4));
    map.setMinZoom(Math.min(minimum, map.sharedView?.zoom ?? minimum));
    fitPanBounds(map.getZoom());
    options.zoomChanged(map.getZoom() < map.getMaxZoom(), map.getZoom() > map.getMinZoom());
  }
  function resizeStory(before: L.Point, after: L.Point) {
    // Rotation should preserve the whole cast, but never undo a manual zoom.
    const id = window.location.hash.slice(1);
    if (!selection.matches(id) || map.zoomInProgress()) return;
    const view = activities.find((activity) => activity.id === id)?.view;
    if (!view || !("point" in view) || !view.around || !view.reframeOnPick) return;
    const zoom = activityZoom(view, after);
    if (zoom !== map.getZoom() && map.getZoom() === activityZoom(view, before)) {
      map.setView(coord(view.point), zoom, { animate: false });
    }
  }
  function resize() {
    panStart = undefined;
    const wasOverview = overviewActive;
    const previousSize = map.getSize();
    map.allowSharedFrame(map.getZoom(), L.point(node.clientWidth, node.clientHeight));
    map.invalidateSize();
    limits();
    const size = map.getSize();
    const changed = !previousSize.equals(size);
    if (changed && window.location.hash) {
      resizeStory(previousSize, size);
      window.clearTimeout(urlTimer);
    }
    if (wasOverview && !destination) showRegion();
    else if (changed) route?.resize();
  }
  const observer = new ResizeObserver(resize);
  observer.observe(node);
  map.on("zoomend", limits).on("moveend resize", refreshNames);
  limits();
  const life = streetLife(map, activities, abort.signal, options.sceneError, clock, lifeReady);
  const setCloudShadows = cloudShadows(map, clock, abort.signal);
  const traffic = map.getPane("traffic");
  function setPlacing(value: boolean) {
    placing = value;
    if (traffic) traffic.inert = value;
    if (value && previousView) {
      const { center, zoom } = previousView;
      previousView = undefined;
      stopWatching();
      showFrame(mapViewAt(map.project(center, atlas.nativeZoom), zoom));
      limits();
    }
    if (value) map.doubleClickZoom.disable();
    else map.doubleClickZoom.enable();
  }
  if (options.editor) setPlacing(placing);
  function leaveRoomForGuide() {
    if (window.matchMedia("(max-width:760px)").matches) {
      map.panBy([0, Math.round(map.getSize().y * 0.26)], { animate: false });
    }
  }
  // Locating, resizing, and zooming in place keep the device fix out of URLs.
  // An intentional pan or a new destination starts sharing the map again.
  function startManualPan() {
    if (route?.active()) {
      route.detach();
      return;
    }
    stopWatching();
    options.manualPan();
    if (locationView) panStart = map.getCenter();
  }
  map.on("dragstart", startManualPan);
  map.on("zoomstart", () => {
    panStart = undefined;
  });
  function zoom(inward: boolean) {
    endWheelGesture();
    queueMotion(() => (inward ? map.zoomIn() : map.zoomOut()));
  }
  const directions = new Map<string, L.PointTuple>([
    ["ArrowLeft", [-1, 0]],
    ["ArrowRight", [1, 0]],
    ["ArrowUp", [0, -1]],
    ["ArrowDown", [0, 1]],
  ]);
  node.tabIndex = 0;
  document.addEventListener(
    "keydown",
    (event) => {
      if (event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey) return;
      const { target, key } = event;
      // Leave typing, dialogs and keyboard navigation between actors alone.
      if (
        target !== document.body &&
        target !== node &&
        !(
          target instanceof Element &&
          target.matches(".zoom-tools button, .scene-row, .brand, .surprise-button")
        )
      )
        return;
      if (key === "+" || key === "=" || key === "-") {
        event.preventDefault();
        if (!event.repeat || !map.zoomInProgress()) zoom(key !== "-");
        return;
      }
      const direction = directions.get(key);
      if (!direction) return;
      event.preventDefault();
      startManualPan();
      const offset = L.point(direction).multiplyBy(event.shiftKey ? 240 : 80);
      queueMotion(() => {
        const center = map.project(map.getCenter()).add(offset);
        map.panTo(map.unproject(center), { animate: !reducedMotion(), duration: 0.12 });
      });
    },
    { signal: abort.signal },
  );
  map.on("moveend", scheduleMapUrl);
  interactive = true;
  let location: L.CircleMarker | undefined;
  return {
    editor:
      options.editor && route
        ? {
            setPlacing,
            route,
            ...options.editor.sceneIdeaLayer(
              map,
              () => placing,
              ({ x, y, zoom }) =>
                navigate(() => {
                  map.setView(coord([x, y]), zoom, { animate: false });
                  leaveRoomForGuide();
                }),
            ),
          }
        : null,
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
      navigate(() => {
        locationView = true;
        map.setView(position, Math.max(3, map.getZoom()), { animate: false });
      }, true);
    },
    home,
    restore,
    saveView: () => {
      stopWatching();
      saveView();
    },
    showTownOverview,
    zoom,
    focus: (id: PlaceId) =>
      navigate(() => {
        map.setView(coord(points[id]), Math.max(3, map.getZoom()), {
          animate: false,
        });
        leaveRoomForGuide();
      }, true),
    showRegion,
    activities,
    seconds: clock.seconds,
    surprise: (current?: string) => surprise(clock.seconds(), current, liveMotion),
    watch,
    showNames: (enabled: boolean) => {
      namesEnabled = enabled;
      nameCenter = undefined;
      refreshNames();
    },
    motion: (playing: boolean) => {
      liveMotion = playing;
      clock.play(playing);
      if (!route?.active()) motion(playing);
    },
    destroy: () => {
      node.removeAttribute("tabindex");
      map.off("moveend", scheduleMapUrl);
      window.clearTimeout(urlTimer);
      route?.clear();
      abort.abort();
      observer.disconnect();
      map.off("zoomend", limits);
      map.remove();
    },
  };
}
export type AtlasMap = ReturnType<typeof createMap>;
