import * as L from "leaflet";
import atlas from "../data/atlas.json";
import footprint from "../data/footprint.json";
import {
  type CloudRaster,
  cloudLapSeconds,
  cloudPeriod,
  cloudRaster,
  cloudTexels,
  cloudTile,
} from "./cloud-field";
import { mapAsset, mapImage } from "./map-asset";
import type { MapClock } from "./map-clock";

const shade = 0.2;

export function cloudShadows(map: L.Map, clock: MapClock, signal: AbortSignal) {
  const pane = map.createPane("weather");
  pane.classList.add("leaflet-zoom-animated");
  pane.style.cssText = "pointer-events:none;transform-origin:0 0;z-index:470";
  // Shade the painted terrain only. The mist image ends short of a tall screen.
  const land = document.createElement("div");
  land.className = "cloud-shadow-land";
  const canvas = document.createElement("canvas");
  canvas.className = "cloud-shadows";
  canvas.setAttribute("aria-hidden", "true");
  canvas.width = canvas.height = 1;
  canvas.hidden = true;
  land.append(canvas);
  pane.append(land);
  const [west, north, east, south] = footprint.bounds;
  const origin = map.unproject(L.point(0, 0), atlas.nativeZoom);
  const texture = mapImage();
  const reduced = new Map<number, CanvasImageSource>();
  let ready = false;
  let playing = false;
  let raster: CloudRaster | undefined;
  let requestedTile = 0;
  let layoutScale = 1;
  let drift: Animation | undefined;

  const scaleAt = (zoom: number) => 2 ** (zoom - atlas.nativeZoom);
  function viewport(center: L.LatLng, zoom: number) {
    const at = map.project(center, atlas.nativeZoom);
    const half = map.getSize().divideBy(2 * scaleAt(zoom));
    return {
      left: Math.max(west, at.x - half.x),
      top: Math.max(north, at.y - half.y),
      right: Math.min(east, at.x + half.x),
      bottom: Math.min(south, at.y + half.y),
    };
  }
  function covers(view: ReturnType<typeof viewport>) {
    return (
      !!raster &&
      raster.left + cloudPeriod <= view.left &&
      raster.top <= view.top &&
      raster.left + raster.width * raster.step >= view.right &&
      raster.top + raster.height * raster.step >= view.bottom
    );
  }
  // Halve the texture in exact steps. Each sample then averages its sources
  // and the tile still repeats without a seam.
  function tileImage(tile: number) {
    let image = reduced.get(tile);
    if (image) return image;
    image = texture;
    for (let size = cloudTexels / 2; size >= tile; size /= 2) {
      const smaller = document.createElement("canvas");
      smaller.width = smaller.height = size;
      smaller.getContext("2d")?.drawImage(image, 0, 0, size, size);
      image = smaller;
    }
    reduced.set(tile, image);
    return image;
  }
  function sync() {
    if (!drift) return;
    const time = clock.seconds() * 1000;
    // Leave a running compositor animation alone while it agrees with the clock.
    const current = Number(drift.currentTime ?? Number.NaN) % (cloudLapSeconds * 1000);
    if (!(Math.abs(current - time) < 40)) drift.currentTime = time;
    if (playing && !document.hidden) drift.play();
    else drift.pause();
  }
  function position(point: L.Point, scale: number) {
    const translation = `translate(${point.x}px,${point.y}px)`;
    pane.style.transform =
      scale === layoutScale ? translation : `${translation} scale(${scale / layoutScale})`;
  }
  function align() {
    position(map.latLngToLayerPoint(origin), scaleAt(map.getZoom()));
  }
  function layout(view: ReturnType<typeof viewport>, tile: number) {
    const ctx = canvas.getContext("2d");
    if (!ctx || view.right <= view.left || view.bottom <= view.top) return;
    // Leave a quarter screen around the view so ordinary pans reuse the canvas.
    const padX = (view.right - view.left) / 4;
    const padY = (view.bottom - view.top) / 4;
    const next = cloudRaster(
      {
        left: view.left - padX,
        top: view.top - padY,
        right: view.right + padX,
        bottom: view.bottom + padY,
      },
      tile,
    );
    raster = next;
    requestedTile = tile;
    layoutScale = scaleAt(map.getZoom());
    land.style.cssText = `left:${west * layoutScale}px;top:${north * layoutScale}px;width:${
      (east - west) * layoutScale
    }px;height:${(south - north) * layoutScale}px`;
    canvas.width = next.width;
    canvas.height = next.height;
    canvas.style.width = `${next.width}px`;
    canvas.style.height = `${next.height}px`;
    canvas.dataset.raster = [next.left, next.top, next.step, next.offsetX, next.offsetY].join(",");
    const pattern = ctx.createPattern(tileImage(next.tile), "repeat");
    if (!pattern) return;
    pattern.setTransform(new DOMMatrix().translate(-next.offsetX, -next.offsetY));
    ctx.globalAlpha = shade;
    ctx.fillStyle = pattern;
    ctx.fillRect(0, 0, next.width, next.height);
    // Only the transform changes afterwards. The compositor stretches and
    // slides this small texture without painting or running script per frame.
    const zoom = next.step * layoutScale;
    const y = (next.top - north) * layoutScale;
    const at = (x: number) => `translate(${(x - west) * layoutScale}px,${y}px) scale(${zoom})`;
    drift?.cancel();
    drift = canvas.animate(
      [{ transform: at(next.left) }, { transform: at(next.left + cloudPeriod) }],
      { duration: cloudLapSeconds * 1000, iterations: Infinity },
    );
    canvas.hidden = false;
    align();
    sync();
  }
  function update() {
    if (!ready || signal.aborted) return;
    const zoom = map.getZoom();
    const view = viewport(map.getCenter(), zoom);
    const tile = cloudTile(scaleAt(zoom));
    if (requestedTile !== tile || layoutScale !== scaleAt(zoom) || !covers(view))
      layout(view, tile);
    else sync();
  }
  // A drag or pinch can leave the padded canvas before it settles.
  function moved() {
    if (ready && !covers(viewport(map.getCenter(), map.getZoom()))) update();
  }
  // Leaflet scales the pane in CSS. Cover the wider end of the zoom first.
  function zooming(event: L.ZoomAnimEvent) {
    const from = viewport(map.getCenter(), map.getZoom());
    const to = viewport(event.center, event.zoom);
    const both = {
      left: Math.min(from.left, to.left),
      top: Math.min(from.top, to.top),
      right: Math.max(from.right, to.right),
      bottom: Math.max(from.bottom, to.bottom),
    };
    if (ready && !covers(both)) {
      layout(both, cloudTile(Math.min(scaleAt(map.getZoom()), scaleAt(event.zoom))));
    }
    const center = map.containerPointToLayerPoint(map.getSize().divideBy(2));
    position(center.subtract(map.project(event.center, event.zoom)).round(), scaleAt(event.zoom));
  }
  map
    .on("viewreset zoom moveend", align)
    .on("move", moved)
    .on("moveend zoomend resize", update)
    .on("zoomanim", zooming);
  document.addEventListener("visibilitychange", sync, { signal });
  window.addEventListener("pageshow", sync, { signal });
  signal.addEventListener(
    "abort",
    () => {
      drift?.cancel();
      map
        .off("viewreset zoom moveend", align)
        .off("move", moved)
        .off("moveend zoomend resize", update)
        .off("zoomanim", zooming);
      pane.remove();
    },
    { once: true },
  );
  texture.src = mapAsset("weather/cloud-shadow.webp");
  texture.decode().then(
    () => {
      ready = true;
      update();
    },
    () => {
      // The map stays complete without weather.
    },
  );
  return (value: boolean) => {
    playing = value;
    sync();
  };
}
