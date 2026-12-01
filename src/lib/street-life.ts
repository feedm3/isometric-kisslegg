import type * as L from "leaflet";
import atlas from "../data/atlas.json";
import ducks from "../data/ducks.json";
import party from "../data/party.json";
import region from "../data/region.json";
import walks from "../data/walks.json";
import { atlasPane } from "./atlas-pane";
import { loopingScene } from "./looping-scene";
import { parkParty } from "./park-party";
import { regionalTraffic } from "./regional-traffic";
import type { StreetScene, View } from "./street-sprites";
import { vehicleLayer } from "./vehicle-layer";
import { walkers } from "./walkers";

export type StreetActivity = "ducks" | "cars" | "walkers" | "party" | "region";

export function streetLife(
  map: L.Map,
  signal: AbortSignal,
  reportFailure: (kind: StreetActivity, failed: boolean) => void,
) {
  const pane = atlasPane(map, "traffic", 450, signal);
  const groups = [
    { kind: "cars", load: vehicleLayer, minZoom: 0, bounds: atlas.traffic.bounds },
    {
      kind: "walkers",
      load: walkers,
      minZoom: 1,
      bounds: walks.routes.map((route) => route.bounds),
    },
    { kind: "region", load: regionalTraffic, minZoom: 1.5, bounds: [region.bounds] },
    {
      kind: "ducks",
      load: loopingScene(ducks, "ducks", undefined, "pond-duck"),
      minZoom: 3,
      bounds: [ducks.bounds],
    },
    { kind: "party", load: parkParty, minZoom: 2.5, bounds: [party.bounds] },
  ] as const;
  const scenes = groups.map((group) => ({
    ...group,
    requested: false,
    failedLoad: false,
    visible: false,
    paint: undefined as StreetScene | undefined,
    container: document.createElement("div"),
  }));
  for (const scene of scenes) pane.append(scene.container);
  let timer: ReturnType<typeof setTimeout> | undefined;
  let cameraFrame = 0;
  let previous = 0;
  let playing = false;
  let view: View;
  let transition: { view: View; zoom: number } | undefined;

  function tick() {
    const now = performance.now();
    const dt = Math.min(0.15, (now - previous) / 1000);
    previous = now;
    for (const scene of scenes) if (scene.visible) scene.paint?.(dt, view);
    timer = setTimeout(tick, 1000 / 24);
  }
  function viewport(center: L.LatLng, zoom: number): View {
    const scale = 2 ** (zoom - atlas.nativeZoom);
    const at = map.project(center, atlas.nativeZoom);
    const half = map.getSize().divideBy(2 * scale);
    const margin = 32 / scale + 16;
    return {
      left: at.x - half.x - margin,
      top: at.y - half.y - margin,
      right: at.x + half.x + margin,
      bottom: at.y + half.y + margin,
    };
  }
  function zooming(event: L.ZoomAnimEvent) {
    // Leaflet animates the pane in CSS. Prepare both edges before it starts moving.
    const from = viewport(map.getCenter(), map.getZoom());
    const to = viewport(event.center, event.zoom);
    transition = {
      zoom: Math.max(map.getZoom(), event.zoom),
      view: {
        left: Math.min(from.left, to.left),
        top: Math.min(from.top, to.top),
        right: Math.max(from.right, to.right),
        bottom: Math.max(from.bottom, to.bottom),
      },
    };
    sync();
  }
  function zoomed() {
    transition = undefined;
    sync();
  }
  function sync() {
    cancelAnimationFrame(cameraFrame);
    cameraFrame = 0;
    if (document.hidden || signal.aborted) {
      clearTimeout(timer);
      timer = undefined;
      return;
    }
    const zoom = map.getZoom();
    view = transition?.view ?? viewport(map.getCenter(), zoom);
    const visibleZoom = transition?.zoom ?? zoom;
    for (const scene of scenes) {
      scene.visible =
        visibleZoom >= scene.minZoom &&
        scene.bounds.some(
          ([left, top, right, bottom]) =>
            right >= view.left && bottom >= view.top && left <= view.right && top <= view.bottom,
        );
      scene.container.hidden = !scene.visible;
      if (!scene.visible) {
        scene.paint?.hide?.();
        if (scene.failedLoad) scene.requested = false;
        continue;
      }
      scene.paint?.(0, view);
      if (scene.requested) continue;
      scene.requested = true;
      scene
        .load(scene.container, signal, sync, (failed: boolean) => reportFailure(scene.kind, failed))
        .then((paint) => {
          if (signal.aborted) return;
          scene.failedLoad = false;
          reportFailure(scene.kind, false);
          scene.paint = paint;
          sync();
        })
        .catch(() => {
          scene.container.replaceChildren();
          if (signal.aborted) return;
          scene.failedLoad = true;
          if (!scene.visible) scene.requested = false;
          reportFailure(scene.kind, true);
        });
    }
    pane.style.visibility = scenes.some((scene) => scene.visible) ? "visible" : "hidden";
    if (
      playing &&
      scenes.some((scene) => scene.visible && scene.paint && (scene.paint.active?.() ?? true))
    ) {
      if (timer === undefined) {
        previous = performance.now();
        timer = setTimeout(tick, 1000 / 24);
      }
    } else {
      clearTimeout(timer);
      timer = undefined;
    }
  }
  function cameraMoved() {
    if (!cameraFrame) cameraFrame = requestAnimationFrame(sync);
  }
  map
    .on("move", cameraMoved)
    .on("moveend resize", sync)
    .on("zoomanim", zooming)
    .on("zoomend", zoomed);
  document.addEventListener("visibilitychange", sync, { signal });
  signal.addEventListener(
    "abort",
    () => {
      clearTimeout(timer);
      cancelAnimationFrame(cameraFrame);
      map
        .off("move", cameraMoved)
        .off("moveend resize", sync)
        .off("zoomanim", zooming)
        .off("zoomend", zoomed);
    },
    { once: true },
  );
  sync();
  return (value: boolean) => {
    playing = value;
    sync();
  };
}
