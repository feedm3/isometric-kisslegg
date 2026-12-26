import * as L from "leaflet";
import type { MapActivity } from "./map-activities";
import type { MapClock } from "./map-clock";
import type { FollowPoint, followCamera } from "./map-follow";
import type { mapSelection } from "./map-selection";
import { type Interval, routeTime, traceRoute, visiblePoint } from "./route-section";

export type RouteState = {
  time: number;
  status: string;
  playing: boolean;
  speed: number;
  following: boolean;
  intervals: Interval[];
  ready: boolean;
};

function overlay(coord: (point: number[]) => L.LatLng, at: FollowPoint) {
  const { paths, intervals, stops } = traceRoute(at);
  const group = L.layerGroup();
  function line(className: string, color: string, dashArray?: string) {
    return L.polyline([], {
      className,
      color,
      weight: 3.5,
      dashArray,
      interactive: false,
      lineCap: "round",
      lineJoin: "round",
    }).addTo(group);
  }
  const past = line("route-past", "#205c83");
  const future = line("route-future", "#ab421b", "7 7");
  const bounds = L.latLngBounds([]);
  const tracks = paths.map((path) =>
    path.map(({ point, start }) => {
      const location = coord(point);
      bounds.extend(location);
      return { location, start };
    }),
  );
  function mark(point: number[], className: string, html: string) {
    return L.marker(coord(point), {
      icon: L.divIcon({ className, html, iconSize: [0, 0] }),
      interactive: false,
      keyboard: false,
    }).addTo(group);
  }
  // Space the arrows by distance along the road, skipping gaps and waits.
  const edges = paths.flatMap((path) =>
    path.slice(1).map(({ point, start }, i) => {
      const from = path[i].point;
      const dx = point[0] - from[0],
        dy = point[1] - from[1];
      return { point, start, angle: Math.atan2(dy, dx), length: Math.hypot(dx, dy) };
    }),
  );
  const spacing = edges.reduce((total, e) => total + e.length, 0) / 9;
  const arrows: { marker: L.Marker; start: number }[] = [];
  let remaining = spacing / 2;
  for (const edge of edges) {
    remaining -= edge.length;
    if (remaining > 0) continue;
    remaining = spacing;
    arrows.push({
      marker: mark(edge.point, "route-arrow", `<i style="transform:rotate(${edge.angle}rad)"></i>`),
      start: edge.start,
    });
  }
  const labels = new Map<string, { point: number[]; durations: number[] }>();
  for (const { point, start, end } of stops) {
    const key = point.map(Math.round).join(",");
    const label = labels.get(key) ?? { point, durations: [] };
    label.durations.push(end - start);
    labels.set(key, label);
  }
  for (const { point, durations } of labels.values()) {
    const duration = durations.reduce((sum, n) => sum + n, 0);
    mark(
      point,
      "route-stop",
      `<span>${durations.length > 1 ? "Σ " : ""}${routeTime(Math.round(duration))}</span>`,
    );
  }
  function draw(time: number) {
    const before: L.LatLng[][] = [],
      after: L.LatLng[][] = [];
    for (const path of tracks) {
      const split = path.findIndex((p) => p.start > time);
      if (split !== 0)
        before.push((split < 0 ? path : path.slice(0, split)).map((p) => p.location));
      if (split >= 0) after.push(path.slice(Math.max(0, split - 1)).map((p) => p.location));
    }
    past.setLatLngs(before);
    future.setLatLngs(after);
    for (const { marker, start } of arrows)
      marker.getElement()?.classList.toggle("passed", start <= time);
  }
  return { group, draw, intervals, bounds };
}

export function routePreview(
  map: L.Map,
  coord: (point: number[]) => L.LatLng,
  clock: MapClock,
  tracking: ReturnType<typeof followCamera>,
  selection: ReturnType<typeof mapSelection>,
  motion: (value: boolean) => void,
  frameRoute: (bounds: L.LatLngBounds, zoom: number) => void,
  changed: (state: RouteState | null) => void,
) {
  let request: AbortController | undefined;
  let layer: ReturnType<typeof overlay> | undefined;
  let enabled = true;
  let closeZoom = 0;
  let overview = false;
  let previousTick = -1;
  let state: RouteState;
  map.on("zoomstart", () => {
    overview = false;
  });
  function publish() {
    changed({ ...state });
  }
  function fitRoute() {
    if (!layer?.bounds.isValid()) return;
    state.following = false;
    frameRoute(layer.bounds, closeZoom);
    overview = true;
    publish();
  }
  function seek(time: number, playing = false) {
    if (!layer) return;
    state.time = time;
    state.playing = playing;
    previousTick = -1;
    clock.inspect(time, playing ? state.speed : 0);
    motion(playing);
  }
  function setPreview(value: boolean) {
    enabled = value;
    if (!layer) return;
    if (enabled) {
      layer.group.addTo(map);
      layer.draw(state.time);
    } else layer.group.remove();
  }
  async function start(
    activity: MapActivity,
    pointAt: FollowPoint,
    zoom: number,
    time = clock.seconds(),
  ) {
    const controller = new AbortController();
    request = controller;
    closeZoom = zoom;
    state = {
      time,
      status: "Strecke wird geladen …",
      playing: false,
      speed: 1,
      following: false,
      intervals: [],
      ready: false,
    };
    clock.inspect(state.time, 0);
    publish();
    try {
      const at = (await activity.picked?.loadRoute?.(controller.signal)) ?? pointAt;
      if (controller.signal.aborted) return;
      layer = overlay(coord, at);
      state.intervals = layer.intervals;
      state.ready = true;
      previousTick = -1;
      setPreview(enabled);
      fitRoute();
      motion(false);
      tracking.start(
        (seconds) => {
          const time = state.playing ? seconds : state.time;
          const point = visiblePoint(at, time);
          if (point) selection.show(point);
          else selection.hide();
          // The ring follows every animation frame. Keep React and the full
          // polyline redraw bounded even during accelerated playback.
          const tick = Math.floor(time * Math.min(4, 12 / state.speed));
          if (previousTick !== tick) {
            previousTick = tick;
            state.time = time;
            const drive = activity.drive;
            const local = drive ? (seconds + drive.phase) % drive.period : 0;
            const stop = state.intervals.find(
              (i) => i.kind === "stop" && time >= i.start && time <= i.end,
            );
            const status =
              activity.landmarkAt?.(seconds) ??
              activity.storyAt?.(seconds).status ??
              drive?.stops.find((s) => local >= s.start && local < s.end)?.label;
            if (!point) state.status = "Außerhalb der Karte";
            else if (stop) {
              const duration = routeTime(Math.round(stop.end - stop.start));
              state.status = status ? `${status} · Halt ${duration}` : `Halt ${duration}`;
            } else state.status = status ?? "Unterwegs";
            if (enabled) layer?.draw(time);
            publish();
          }
          return point;
        },
        -Infinity,
        () => state.following,
      );
    } catch {
      if (controller.signal.aborted) return;
      controller.abort();
      layer?.group.remove();
      layer = undefined;
      state.status = "Strecke konnte nicht geladen werden. Bitte erneut auswählen.";
      state.ready = false;
      publish();
    }
  }
  function clear() {
    if (!request) return;
    request.abort();
    overview = false;
    request = undefined;
    layer?.group.remove();
    layer = undefined;
    clock.release();
    changed(null);
  }
  return {
    active: () => !!request,
    start,
    clear,
    setPreview,
    fit: fitRoute,
    seek,
    resize() {
      if (overview) fitRoute();
    },
    detach() {
      overview = false;
      if (request && state.following) {
        state.following = false;
        publish();
      }
    },
    follow() {
      if (!layer) return;
      overview = false;
      state.following = true;
      map.setZoom(closeZoom, { animate: false });
      tracking.play(state.playing);
      publish();
    },
    toggle() {
      seek(state.playing ? clock.seconds() : state.time, !state.playing);
    },
    speed(rate: number) {
      state.speed = rate;
      seek(state.playing ? clock.seconds() : state.time, state.playing);
    },
  };
}
