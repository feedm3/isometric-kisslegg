import * as L from "leaflet";
import { cloudMargin, containsPoint, tileCoverage } from "./map-footprint";
import type { trains } from "./train-routes";
import { servicePeriod } from "./train-service";

type Train = (typeof trains)[number];

export function clearTrainTime(train: Train, elapsed: number) {
  // At the wrap a formation can be beyond the paper edge or under its clouds.
  // Seek both ends of a short viewing window inland so the first frame lasts.
  const halfLength = (train.cars * train.pitch) / 2;
  const clear = (time: number) => {
    const center = train.position(time);
    const head = train.railPose(center + halfLength);
    const tail = train.railPose(center - halfLength);
    return (
      tileCoverage(
        Math.min(head.x, tail.x) - cloudMargin,
        Math.min(head.y, tail.y) - cloudMargin,
        Math.max(head.x, tail.x) + cloudMargin,
        Math.max(head.y, tail.y) + cloudMargin,
      ) === "inside"
    );
  };
  for (let delay = 0; delay < servicePeriod; delay++)
    if (clear(elapsed + delay) && clear(elapsed + delay + 5)) return elapsed + delay;
  return elapsed;
}

export type Tracking = false | "following" | "waiting";

export function followCamera(
  map: L.Map,
  seconds: () => number,
  coordinate: (xy: number[]) => L.LatLng,
  signal: AbortSignal,
  changed: (state: Tracking) => void,
) {
  let selected: ((elapsed: number) => number[]) | undefined;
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
    if (!selected || document.hidden || signal.aborted) return;
    const elapsed = seconds();
    const point = selected(elapsed);
    const inside = containsPoint(point[0], point[1]);
    publish(inside ? "following" : "waiting");
    if (inside && !zooming && !contacts.size && !mouseDown) {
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
    if (!playing) update();
  };
  map.on("zoomstart", zoomStart).on("zoomend", zoomEnd);
  function stop() {
    if (!selected) return;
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
    active: () => !!selected,
    start(point: (elapsed: number) => number[]) {
      resetTouches();
      selected = point;
      update();
    },
    stop,
    play(value: boolean) {
      playing = value;
      update();
    },
  };
}
