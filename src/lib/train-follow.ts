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

export function trainFollow(
  map: L.Map,
  seconds: () => number,
  coordinate: (xy: number[]) => L.LatLng,
  signal: AbortSignal,
  changed: (state: Tracking) => void,
) {
  let selected: Train | undefined;
  let timer: ReturnType<typeof setTimeout>;
  let playing = false;
  let zooming = false;
  const contacts = new Set<number>();
  let gesture: AbortController | undefined;
  let state: Tracking = false;
  function publish(value: Tracking) {
    if (state !== value) changed(value);
    state = value;
  }
  function update() {
    clearTimeout(timer);
    if (!selected || document.hidden || signal.aborted) return;
    const elapsed = seconds();
    const point = selected.point(elapsed);
    const inside = containsPoint(point[0], point[1]);
    publish(inside ? "following" : "waiting");
    let interval = 250;
    if (inside && !zooming && !contacts.size) {
      const target = map.project(coordinate(point));
      if (playing) {
        // Sample more often at close zoom and on fast rural legs. The route
        // advances by about eight screen pixels per update down to 30 Hz.
        const ahead = map.project(coordinate(selected.point(elapsed + 0.25)));
        interval = Math.max(1000 / 30, 250 / Math.max(1, target.distanceTo(ahead) / 8));
      }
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
      const offset = target.subtract(map.project(map.getCenter())).round();
      if (offset.x || offset.y) map.panBy(offset, { animate: false });
    }
    if (playing) timer = setTimeout(update, interval);
  }
  function resetTouches() {
    gesture?.abort();
    gesture = undefined;
    contacts.clear();
  }
  function ended(event: Event) {
    for (const contact of (event as TouchEvent).changedTouches) contacts.delete(contact.identifier);
    if (!contacts.size) resetTouches();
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
  node.addEventListener("touchstart", started, { capture: true, passive: true, signal });
  const zoomStart = () => {
    zooming = true;
  };
  const zoomEnd = () => {
    zooming = false;
  };
  map.on("zoomstart", zoomStart).on("zoomend", zoomEnd);
  function stop() {
    if (!selected) return;
    selected = undefined;
    resetTouches();
    clearTimeout(timer);
    publish(false);
  }
  const visible = () => {
    resetTouches();
    update();
  };
  document.addEventListener("visibilitychange", visible, { signal });
  signal.addEventListener(
    "abort",
    () => {
      resetTouches();
      clearTimeout(timer);
      map.off("zoomstart", zoomStart).off("zoomend", zoomEnd);
    },
    { once: true },
  );
  return {
    active: () => !!selected,
    start(train: Train) {
      resetTouches();
      selected = train;
      update();
    },
    stop,
    play(value: boolean) {
      playing = value;
      update();
    },
  };
}
