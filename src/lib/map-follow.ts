import * as L from "leaflet";
import { containsPoint, limitToLand } from "./map-footprint";

export type Tracking = false | "following" | "waiting";
// A temporary gap waits for the same actor. A completed trip ends in place.
export type FollowPoint = (elapsed: number) => number[] | undefined | null;

export function followCamera(
  map: L.Map,
  seconds: () => number,
  coordinate: (xy: number[]) => L.LatLng,
  signal: AbortSignal,
  changed: (state: Tracking) => void,
  finished: () => void,
) {
  let selected: { point: FollowPoint; minZoom: number; follow: () => boolean } | undefined;
  let frame = 0;
  let moved = false;
  let lastSettle = 0;
  const pane = map.getPane("mapPane");
  if (!pane) throw new Error("Missing Leaflet map pane");
  const mapPane = pane;
  let playing = false;
  let zooming = false;
  let mouseDown = false;
  const contacts = new Set<number>();
  let gesture: AbortController | undefined;
  let state: Tracking = false;
  function publish(value: Tracking) {
    if (state !== value) changed(value);
    state = value;
  }
  function settle() {
    if (!moved) return;
    moved = false;
    lastSettle = performance.now();
    map.fire("moveend");
  }
  function update() {
    cancelAnimationFrame(frame);
    if (!selected || document.hidden || signal.aborted || zooming) return;
    // The map can temporarily cross a visibility threshold during a pinch.
    // Release only once the settled view can no longer draw this actor.
    const point = map.getZoom() < selected.minZoom ? null : selected.point(seconds());
    if (point === null) {
      stop();
      finished();
      return;
    }
    // Following an actor moves the pane directly, bypassing normal pan limits.
    // Wait at the last clear position while it crosses a bank of mist.
    const land = point && containsPoint(point[0], point[1]) && limitToLand(point[0], point[1]);
    const inside = point && land && land.x === point[0] && land.y === point[1];
    publish(inside ? "following" : "waiting");
    if (inside && selected.follow() && !contacts.size && !mouseDown) {
      const target = map.project(coordinate(point));
      const bounds = map.options.maxBounds;
      if (bounds instanceof L.LatLngBounds) {
        const half = map.getSize().divideBy(2);
        const low = map.project(bounds.getNorthWest()).add(half);
        const high = map.project(bounds.getSouthEast()).subtract(half);
        for (const axis of ["x", "y"] as const) {
          target[axis] =
            low[axis] > high[axis]
              ? (low[axis] + high[axis]) / 2
              : Math.max(low[axis], Math.min(high[axis], target[axis]));
        }
      }
      const offset = target.subtract(map.project(map.getCenter()));
      if (!map.getSize().contains(offset)) {
        // Reacquire after a route wrap or a long background interval.
        map.panTo(map.unproject(target), { animate: false });
      } else if (offset.distanceTo([0, 0]) > 0.01) {
        // panBy rounds to whole pixels and ends the move on every call.
        // Shift Leaflet's own pane continuously, as during a drag. Tile and
        // label layers still get bounded moveend updates on longer journeys.
        const position = map.getPixelOrigin().add(map.getSize().divideBy(2)).subtract(target);
        L.DomUtil.setPosition(mapPane, position);
        moved = true;
        map.fire("move");
      }
    }
    if (!playing || performance.now() - lastSettle >= 150) settle();
    if (playing) frame = requestAnimationFrame(update);
  }
  function resetTouches() {
    gesture?.abort();
    gesture = undefined;
    contacts.clear();
  }
  function ended(event: Event) {
    for (const contact of (event as TouchEvent).changedTouches) contacts.delete(contact.identifier);
    if (!contacts.size) {
      resetTouches();
      if (!playing) update();
    }
  }
  function started(event: TouchEvent) {
    if (!selected) return;
    gesture ??= new AbortController();
    for (const contact of event.changedTouches) {
      contacts.add(contact.identifier);
      // Touch events keep their original target. Leaflet may remove a pin
      // after the other finger lifts and finishes the pinch.
      for (const type of ["touchend", "touchcancel"])
        contact.target.addEventListener(type, ended, {
          capture: true,
          passive: true,
          signal: gesture.signal,
        });
    }
  }
  const node = map.getContainer();
  // Leaflet captures its drag origin on mousedown, before dragstart.
  node.addEventListener(
    "mousedown",
    (event) => {
      if (selected && event.button === 0) mouseDown = true;
    },
    { capture: true, signal },
  );
  const releaseMouse = () => {
    mouseDown = false;
  };
  window.addEventListener("mouseup", releaseMouse, { capture: true, signal });
  window.addEventListener("blur", releaseMouse, { signal });
  node.addEventListener("touchstart", started, { capture: true, passive: true, signal });
  const zoomStart = () => {
    zooming = true;
  };
  const zoomEnd = () => {
    zooming = false;
    // Let the renderers refresh the visible road patches before sampling.
    if (selected) {
      cancelAnimationFrame(frame);
      frame = requestAnimationFrame(update);
    }
  };
  map.on("zoomstart", zoomStart).on("zoomend", zoomEnd);
  function stop() {
    if (!selected) return publish(false);
    selected = undefined;
    mouseDown = false;
    resetTouches();
    cancelAnimationFrame(frame);
    settle();
    publish(false);
  }
  const visible = () => {
    mouseDown = false;
    resetTouches();
    update();
  };
  document.addEventListener("visibilitychange", visible, { signal });
  window.addEventListener("pageshow", visible, { signal });
  signal.addEventListener(
    "abort",
    () => {
      resetTouches();
      cancelAnimationFrame(frame);
      map.off("zoomstart", zoomStart).off("zoomend", zoomEnd);
    },
    { once: true },
  );
  return {
    // A second switch can arrive while a zoom still holds the first.
    active: () => !!selected || state === "waiting",
    pending: () => publish("waiting"),
    start(point: FollowPoint, minZoom = -Infinity, follow = () => true) {
      resetTouches();
      selected = { point, minZoom, follow };
      update();
    },
    stop,
    play(value: boolean) {
      playing = value;
      update();
    },
  };
}
