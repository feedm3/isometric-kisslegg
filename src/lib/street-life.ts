import type * as L from "leaflet";
import atlas from "../data/atlas.json";
import { atlasPane } from "./atlas-pane";
import { framePace, lowEndDevice } from "./frame-pace";
import type { RegisteredActivity } from "./map-activities";
import type { MapClock } from "./map-clock";
import { checkMapRelease } from "./map-release";
import type { AtlasTiles } from "./map-tiles";
import { visibility } from "./scene-visibility";
import { type StreetScene, spriteViewport, type View } from "./street-sprites";
import { shareStreetView } from "./street-view";
import { wheelGestureGap } from "./wheel-zoom";

export function streetLife(
  map: L.Map,
  activities: RegisteredActivity[],
  signal: AbortSignal,
  reportFailure: (message: string, failed: boolean) => void,
  clock: MapClock,
  ready?: () => void,
) {
  const pane = atlasPane(map, "traffic", 450, signal);
  // The three train scenes share one station renderer and one countryside renderer.
  const groups = new Set(
    activities.flatMap(({ layer, routeLayer }) => (routeLayer ? [layer, routeLayer] : [layer])),
  );
  function containerFor(group: RegisteredActivity["layer"]) {
    const container = document.createElement("div");
    container.className = "street-scene";
    const owners = activities.filter((activity) => activity.layer === group);
    if (owners.length === 1) {
      container.dataset.sceneId = owners[0].id;
      container.dataset.sceneTitle = owners[0].title;
    }
    return container;
  }
  const scenes = Array.from(groups, (group) => ({
    ...group,
    requested: false,
    loading: false,
    failedLoad: false,
    hasError: false,
    lifetime: undefined as AbortController | undefined,
    expiry: undefined as number | undefined,
    retry: undefined as ReturnType<typeof setTimeout> | undefined,
    visible: false,
    paint: undefined as StreetScene | undefined,
    container: containerFor(group),
  }));
  for (const scene of scenes) pane.append(scene.container);
  let timer: ReturnType<typeof setTimeout> | undefined;
  let cameraFrame = 0;
  let cameraDirty = false;
  let trafficFrame = 0;
  let playing = false;
  let view: View;
  let transition: { view: View; zoom: number; target: number } | undefined;
  let startingDensity = 0;
  // Wheel steps and interrupted WebKit corrections emit moveend in the
  // middle of a gesture. Allow another step plus two frames of scheduling.
  let previewTimer: number | undefined;
  function holdPreview() {
    window.clearTimeout(previewTimer);
    previewTimer = window.setTimeout(() => {
      previewTimer = undefined;
      if (!startingDensity && view?.zooming) requestSync();
    }, wheelGestureGap + 40);
  }

  // Tell the map once the first visible scenes have their artwork or have failed.
  let loading = 0;
  function settle() {
    if (loading || !ready) return;
    const done = ready;
    ready = undefined;
    done();
  }

  type Scene = (typeof scenes)[number];
  function sceneOpacity(scene: Scene, zoom: number) {
    return scene.handsOver ? Number(zoom >= scene.minZoom) : visibility(zoom, scene.minZoom);
  }
  const animatedScenes: Scene[] = [];
  const trafficScenes: Scene[] = [];
  const crossings: Scene[] = [];
  let approachTimer: number | undefined;
  function checkApproaches() {
    const elapsed = clock.seconds();
    if (crossings.some((scene) => scene.approaching?.(elapsed, view) !== scene.visible))
      requestSync();
  }
  function stopApproaches() {
    window.clearInterval(approachTimer);
    approachTimer = undefined;
  }
  function reportVisibleError(scene: Scene) {
    // Different layers can share the same German message.
    reportFailure(
      scene.error,
      scenes.some((other) => other.visible && other.hasError && other.error === scene.error),
    );
  }
  function setError(scene: Scene, failed: boolean) {
    if (scene.hasError === failed) return;
    scene.hasError = failed;
    if (scene.visible) reportVisibleError(scene);
  }
  function failed(scene: Scene) {
    scene.paint?.hide?.();
    scene.lifetime?.abort();
    scene.paint = undefined;
    scene.container.replaceChildren();
    scene.failedLoad = true;
    if (!scene.visible) scene.requested = false;
    setError(scene, scene.visible);
  }
  // A tour can visit hundreds of actors. Keep quick pans and pinch reversals
  // warm, then drop decoded sheets and meshes for self-contained places.
  // Rail handoffs, road patches and the follow camera own separate caches.
  function leave(scene: Scene) {
    scene.paint?.hide?.();
    if (!scene.paint?.unloadable) return;
    scene.expiry = window.setTimeout(() => {
      scene.expiry = undefined;
      if (scene.visible || signal.aborted) return;
      scene.lifetime?.abort();
      scene.lifetime = undefined;
      scene.paint = undefined;
      scene.requested = false;
      scene.container.replaceChildren();
    }, 24_000);
  }
  function loadFailed(scene: Scene) {
    // Give a transient download one recovery attempt while the visitor stays
    // here. A new visit can still retry immediately, as for the original atlas.
    if (!scene.failedLoad && scene.visible) {
      scene.retry = setTimeout(() => {
        scene.retry = undefined;
        scene.requested = false;
        if (scene.visible && !signal.aborted) sync();
      }, 30_000);
    }
    failed(scene);
  }
  function draw(scene: Scene, elapsed: number) {
    try {
      scene.paint?.(elapsed, view);
    } catch {
      failed(scene);
      queueMicrotask(sync);
    }
  }
  function scheduleTick(started: number) {
    // Measure the interval between pose samples, including time spent painting.
    // Leave room for input even when a slow frame has used the entire interval.
    const interval = 1000 / 24;
    const work = performance.now() - started;
    // On slow devices rest for at least as long as the paint took,
    // up to the original full interval.
    timer = setTimeout(tick, Math.max(interval - work, Math.min(interval, work)));
  }
  function tick() {
    if (cameraDirty) {
      timer = undefined;
      sync();
      return;
    }
    const started = performance.now();
    const elapsed = clock.seconds();
    for (const scene of animatedScenes) draw(scene, elapsed);
    scheduleTick(started);
  }
  // A struggling phone steps display-rate scenes at 30 Hz. See frame-pace.ts.
  // Only Chromium reports a memory class.
  const device = navigator as Navigator & { deviceMemory?: number };
  const pace = framePace(lowEndDevice(device), (reduced) => {
    pane.dataset.pace = reduced ? "reduced" : "display";
  });
  pane.dataset.pace = pace.reduced() ? "reduced" : "display";
  function tickTraffic(now: number) {
    // Every animation frame counts towards the pace, also while the camera moves.
    const due = pace.step(now);
    // When other scenes are active, their 24 Hz tick owns camera culling during a drag.
    if (due && cameraDirty && timer === undefined) {
      trafficFrame = 0;
      sync();
      return;
    }
    if (due) {
      const elapsed = clock.seconds();
      for (const scene of trafficScenes) draw(scene, elapsed);
    }
    trafficFrame = requestAnimationFrame(tickTraffic);
  }
  function zooming(event: L.ZoomAnimEvent) {
    // Leaflet animates the pane in CSS. Prepare both edges before it starts moving.
    const from = spriteViewport(map, map.getCenter(), map.getZoom(), startingDensity);
    const to = spriteViewport(map, event.center, event.zoom, startingDensity);
    transition = {
      zoom: Math.max(map.getZoom(), event.zoom),
      target: event.zoom,
      view: {
        density: Math.max(from.density ?? 1, to.density ?? 1),
        deferDetail: to.deferDetail,
        padding: Math.min(from.padding ?? 0, to.padding ?? 0),
        left: Math.min(from.left, to.left),
        top: Math.min(from.top, to.top),
        right: Math.max(from.right, to.right),
        bottom: Math.max(from.bottom, to.bottom),
      },
    };
    sync();
  }
  function zoomStarted() {
    startingDensity = 2 ** (map.getZoom() - atlas.nativeZoom) * window.devicePixelRatio;
    // A queued artwork callback may run before the first camera sync.
    if (view) view.zooming = true;
  }
  function zoomed() {
    startingDensity = 0;
    transition = undefined;
    // Leaflet immediately emits moveend, which paints the settled view once.
  }
  // Share one pass for nearby sheets and camera moves. When paused,
  // a synchronous moveend cancels the queued move before it can draw twice.
  function requestSync() {
    if (!signal.aborted && !cameraFrame) cameraFrame = requestAnimationFrame(sync);
  }
  function artworkReady(scene: Scene) {
    if (!scene.paint || !scene.visible || document.hidden || signal.aborted) return;
    // Paint the changed scene as soon as its artwork arrives, even between
    // animation frames. Rebuild the shared tick lists only if membership changed.
    draw(scene, clock.seconds());
    const active = scene.displayRate ? trafficScenes : animatedScenes;
    if (playing && active.includes(scene) !== !!(scene.paint && (scene.paint.active?.() ?? true))) {
      requestSync();
    }
  }
  function sync() {
    cancelAnimationFrame(cameraFrame);
    cameraFrame = 0;
    cameraDirty = false;
    if (document.hidden || signal.aborted) {
      stopApproaches();
      clearTimeout(timer);
      timer = undefined;
      cancelAnimationFrame(trafficFrame);
      trafficFrame = 0;
      return;
    }
    const zoom = map.getZoom();
    const wasZooming = view?.zooming;
    view = transition?.view ?? spriteViewport(map, map.getCenter(), zoom, startingDensity);
    // A pinch can dip below a scene boundary and snap straight back to it.
    // Cull layers and their individual actors at the same settled zoom so
    // that a small overshoot doesn't tear down and reload visible artwork.
    // Projection, viewport bounds and display density still follow the fingers.
    const snap = map.options.zoomSnap;
    const settled = (level: number) => (snap ? Math.round(level / snap) * snap : level);
    const visibleZoom = settled(transition?.zoom ?? zoom);
    // A scene that ends at the destination fades while the camera travels.
    const targetZoom = settled(transition?.target ?? zoom);
    view.scale = 2 ** (visibleZoom - atlas.nativeZoom);
    view.targetScale = 2 ** (targetZoom - atlas.nativeZoom);
    view.zooming = startingDensity > 0 || previewTimer !== undefined;
    shareStreetView(view);
    const started = performance.now();
    const elapsed = clock.seconds();
    animatedScenes.length = trafficScenes.length = crossings.length = 0;
    for (const scene of scenes) {
      const wasVisible = scene.visible;
      scene.visible =
        sceneOpacity(scene, visibleZoom) > 0 &&
        scene.bounds.some(
          ([left, top, right, bottom]) =>
            right >= view.left && bottom >= view.top && left <= view.right && top <= view.bottom,
        );
      if (scene.visible && scene.approaching) {
        crossings.push(scene);
        scene.visible = scene.approaching(elapsed, view);
      }
      if (scene.hasError && wasVisible !== scene.visible) reportVisibleError(scene);
      if (scene.container.hidden === scene.visible) scene.container.hidden = !scene.visible;
      if (!scene.visible) {
        if (wasVisible) leave(scene);
        if (scene.failedLoad && !scene.loading) {
          scene.requested = false;
          setError(scene, false);
        }
        continue;
      }
      if (scene.expiry !== undefined) {
        window.clearTimeout(scene.expiry);
        scene.expiry = undefined;
      }
      // Full opacity stays unset: it would give the scene its own stacking
      // context and break the depth order with the traffic around it.
      // A layer that hands over stays whole until the next one takes its actors.
      const opacity = scene.handsOver ? 1 : sceneOpacity(scene, targetZoom);
      const style = opacity < 1 ? String(opacity) : "";
      if (scene.container.style.opacity !== style) scene.container.style.opacity = style;
      draw(scene, elapsed);
      if (scene.paint && (scene.paint.active?.() ?? true)) {
        (scene.displayRate ? trafficScenes : animatedScenes).push(scene);
      }
      if (scene.requested) continue;
      scene.requested = true;
      scene.loading = true;
      clearTimeout(scene.retry);
      scene.retry = undefined;
      loading++;
      const lifetime = new AbortController();
      scene.lifetime = lifetime;
      scene
        .load(
          scene.container,
          lifetime.signal,
          () => artworkReady(scene),
          (failed: boolean) => setError(scene, failed),
        )
        .then((paint) => {
          if (signal.aborted) return;
          scene.failedLoad = false;
          setError(scene, false);
          scene.paint = paint;
          if (scene.visible) artworkReady(scene);
          else leave(scene);
        })
        .catch(() => {
          if (!signal.aborted) {
            checkMapRelease();
            loadFailed(scene);
          }
        })
        .finally(() => {
          scene.loading = false;
          loading--;
          settle();
        });
    }
    settle();
    // Test distant traffic only while the camera overlooks its route. Start
    // its renderer ahead of arrival and release it after the last pass.
    if (playing && crossings.length) approachTimer ??= window.setInterval(checkApproaches, 250);
    else if (approachTimer !== undefined) stopApproaches();
    pane.style.visibility = scenes.some((scene) => scene.visible) ? "visible" : "hidden";
    if (playing && trafficScenes.length) {
      if (!trafficFrame) trafficFrame = requestAnimationFrame(tickTraffic);
    } else {
      cancelAnimationFrame(trafficFrame);
      trafficFrame = 0;
    }
    if (playing && animatedScenes.length) {
      // The settled camera just sampled every pose. Don't let an old zoom
      // tick repaint it immediately while detail is still being restored.
      if (timer === undefined || (wasZooming && !view.zooming)) {
        clearTimeout(timer);
        scheduleTick(started);
      }
    } else {
      clearTimeout(timer);
      timer = undefined;
    }
  }
  function cameraMoved() {
    // Leaflet moves the whole pane during a drag. Cull and repaint its sprites
    // on the next animation tick so panning doesn't schedule a second draw.
    if (trafficFrame || timer !== undefined) cameraDirty = true;
    else requestSync();
  }
  map
    .on("move", cameraMoved)
    .on("moveend resize", sync)
    .on("zoompreview", holdPreview)
    .on("zoomstart", zoomStarted)
    .on("zoomanim", zooming)
    .on("zoomend", zoomed);
  document.addEventListener("visibilitychange", sync, { signal });
  window.addEventListener("pageshow", sync, { signal });
  // A failed initial download has no renderer yet to hear the reconnect.
  // Retry just the visible failures, with one timed attempt on the new link.
  window.addEventListener(
    "online",
    () => {
      let retry = false;
      for (const scene of scenes) {
        if (!scene.visible || !scene.failedLoad) continue;
        scene.failedLoad = false;
        // A retry still on the old connection may fail after this event.
        // Give it the same recovery window without starting a second load.
        if (scene.loading) continue;
        scene.requested = false;
        retry = true;
      }
      if (retry) sync();
    },
    { signal },
  );
  signal.addEventListener(
    "abort",
    () => {
      stopApproaches();
      clearTimeout(timer);
      window.clearTimeout(previewTimer);
      cancelAnimationFrame(cameraFrame);
      cancelAnimationFrame(trafficFrame);
      for (const scene of scenes) {
        clearTimeout(scene.retry);
        window.clearTimeout(scene.expiry);
        // A visible scene can still be waiting for a model after a failed load.
        if (scene.visible) scene.paint?.hide?.();
        scene.lifetime?.abort();
      }
      shareStreetView(undefined);
      map
        .off("move", cameraMoved)
        .off("moveend resize", sync)
        .off("zoompreview", holdPreview)
        .off("zoomstart", zoomStarted)
        .off("zoomanim", zooming)
        .off("zoomend", zoomed);
    },
    { once: true },
  );
  sync();
  return {
    motion(value: boolean) {
      playing = value;
      sync();
    },
    tap(point: L.LatLng, tiles: AtlasTiles) {
      if (!playing || document.hidden || view.zooming) return;
      const { x, y } = map.project(point, atlas.nativeZoom);
      for (const scene of scenes) {
        if (scene.visible && scene.paint?.tap?.(x, y, clock, view, tiles)) {
          artworkReady(scene);
          break;
        }
      }
    },
  };
}
