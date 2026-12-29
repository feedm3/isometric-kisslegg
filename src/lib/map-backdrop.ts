import * as L from "leaflet";

// Under graphics-memory pressure Chromium can present a frame with missing
// raster tiles in several Leaflet panes at once, including the overview pane.
// Keep one opaque, viewport-sized surface below those panes on touch screens.
export function paintTouchBackdrop(
  map: L.Map,
  layers: { region: MapBackdrop; town: MapBackdrop; clouds: MapBackdrop },
  signal: AbortSignal,
  townPending = false,
) {
  if (!window.matchMedia("(any-pointer: coarse)").matches) return;
  const canvas = document.createElement("canvas");
  const ctx = canvas.getContext("2d", { alpha: false });
  if (!ctx) return;
  canvas.setAttribute("aria-hidden", "true");
  canvas.className = "touch-backdrop";
  const container = map.getContainer();
  const sky = getComputedStyle(container).backgroundColor;
  container.prepend(canvas);
  const paintings = [layers.region, layers.town, layers.clouds];
  type Artwork = { source: HTMLImageElement | ImageBitmap; decoded: boolean };
  const sources = new WeakMap<HTMLImageElement, Artwork | null>();
  // A deferred opening still starts in town and needs no extra bitmap.
  const townVisibleAtStart = townPending || map.hasLayer(layers.town);
  let townBitmap: ImageBitmap | undefined;

  async function prepare(layer: MapBackdrop, image: HTMLImageElement) {
    let source: HTMLImageElement | ImageBitmap = image;
    if (!townVisibleAtStart && layer === layers.town && typeof createImageBitmap === "function") {
      // Chromium can decode the full WebP again when it flushes a canvas draw,
      // even after img.decode(). Avoid that spike when first reaching town in a
      // gesture. Maps that open in town need no extra bitmap.
      try {
        const response = await fetch(image.src, {
          mode: "same-origin",
          cache: "only-if-cached",
          signal,
        });
        if (response.ok) {
          const bitmap = await createImageBitmap(await response.blob());
          if (signal.aborted) {
            bitmap.close();
            return;
          }
          townBitmap = bitmap;
          source = bitmap;
        }
      } catch {
        // Cache-only reads are unavailable in some browsers. Reuse the loaded image.
      }
    }
    if (signal.aborted) return;
    let decoded = true;
    if (source === image) {
      try {
        await image.decode();
      } catch {
        // A loaded image can still be drawable. Trying decode on every move stalls the map.
        decoded = false;
      }
    }
    if (signal.aborted) return;
    sources.set(image, { source, decoded });
    if (map.hasLayer(layer)) paint();
  }

  function artwork(layer: MapBackdrop) {
    if (!map.hasLayer(layer)) return;
    const image = layer.getElement();
    if (!image?.complete || !image.naturalWidth) return;
    if (!sources.has(image)) {
      sources.set(image, null);
      void prepare(layer, image);
    }
    return sources.get(image);
  }

  function frame(layer: MapBackdrop) {
    const bounds = layer.getBounds();
    const nw = map.latLngToContainerPoint(bounds.getNorthWest());
    const se = map.latLngToContainerPoint(bounds.getSouthEast());
    return { nw, se };
  }

  function draw({ source }: Artwork, { nw, se }: ReturnType<typeof frame>) {
    ctx?.drawImage(source, nw.x, nw.y, se.x - nw.x, se.y - nw.y);
  }

  function paint() {
    const { x: width, y: height } = map.getSize();
    if (!ctx || !width || !height) return;
    // This is the fallback beneath the Retina tiles. One sample per CSS pixel
    // keeps its graphics allocation independent of the phone's pixel density.
    if (canvas.width !== width) canvas.width = width;
    if (canvas.height !== height) canvas.height = height;
    // Keep decoding the region ahead of a pinch. A decoded town overview is
    // opaque, so skip both layers beneath it when even a one-pixel border is
    // covered. Follow cameras can put its edges at fractional CSS pixels.
    const region = artwork(layers.region);
    const town = artwork(layers.town);
    const box = town && frame(layers.town);
    const covered =
      town?.decoded &&
      box &&
      box.nw.x <= -1 &&
      box.nw.y <= -1 &&
      box.se.x >= width + 1 &&
      box.se.y >= height + 1;
    if (!covered) {
      ctx.fillStyle = sky;
      ctx.fillRect(0, 0, width, height);
      if (region) draw(region, frame(layers.region));
    }
    if (town && box) draw(town, box);
    const clouds = artwork(layers.clouds);
    if (clouds) draw(clouds, frame(layers.clouds));
  }
  map.on("move resize", paint);
  for (const layer of paintings) layer.on("load add remove", paint);
  canvas.addEventListener("contextrestored", paint, { signal });
  paint();
  signal.addEventListener(
    "abort",
    () => {
      map.off("move resize", paint);
      for (const layer of paintings) layer.off("load add remove", paint);
      townBitmap?.close();
      canvas.remove();
    },
    { once: true },
  );
}

// Keep the overview and cloud paintings at their decoded size. Resizing a
// map-wide image at every pinch frame makes mobile browsers repaint the land
// behind the tiles just when it is needed to cover newly exposed ground.
export class MapBackdrop extends L.ImageOverlay {
  override onAdd(map: L.Map) {
    this.on("load", this._reset, this);
    const layer = super.onAdd(map);
    const image = this.getElement();
    if (image) image.decoding = "async";
    return layer;
  }

  override onRemove(map: L.Map) {
    this.off("load", this._reset, this);
    return super.onRemove(map);
  }

  // Leaflet 1.9 calls these hooks on add, zoom, viewreset and zoomanim.
  protected _reset() {
    this.position(
      this._map.latLngToLayerPoint(this.getBounds().getNorthWest()),
      this._map.getZoom(),
    );
  }

  protected _animateZoom({ center, zoom }: L.ZoomAnimEvent) {
    const map = this._map;
    const centerPoint = map.containerPointToLayerPoint(map.getSize().divideBy(2));
    const origin = map.project(center, zoom).subtract(centerPoint).round();
    this.position(map.project(this.getBounds().getNorthWest(), zoom).subtract(origin), zoom);
  }

  private position(topLeft: L.Point, zoom: number) {
    const image = this.getElement();
    if (!image?.naturalWidth) return;
    const bounds = this.getBounds();
    const size = this._map
      .project(bounds.getSouthEast(), zoom)
      .subtract(this._map.project(bounds.getNorthWest(), zoom));
    image.style.transformOrigin = "0 0";
    image.style.transform = `translate3d(${topLeft.x}px,${topLeft.y}px,0) scale(${size.x / image.naturalWidth},${size.y / image.naturalHeight})`;
  }
}

// The inline opening patch already paints a first visit to the town centre, and
// Leaflet reuses those tiles from the cache. Both overview paintings then sit
// unseen below the grid. Hold them back until the first actors have their
// artwork, so 265 kB of covered pixels do not compete with them on a slow link.
// Any camera change needs the paintings at once and shows them again, and so
// does an opening tile that fails or is still missing at the time limit.
export function deferBackdrops(
  map: L.Map,
  pane: HTMLElement,
  show: () => void,
  signal: AbortSignal,
  limit = 10_000,
) {
  const node = map.getContainer();
  const patch = node.querySelector(".opening-map")?.shadowRoot?.querySelectorAll("img");
  const frame = node.getBoundingClientRect();
  let left = Infinity,
    top = Infinity,
    right = -Infinity,
    bottom = -Infinity;
  for (const image of patch ?? []) {
    const box = image.getBoundingClientRect();
    left = Math.min(left, box.left);
    top = Math.min(top, box.top);
    right = Math.max(right, box.right);
    bottom = Math.max(bottom, box.bottom);
  }
  // A wide display reaches beyond the patch. Its outer tiles still need the fallback.
  if (
    left > frame.left ||
    top > frame.top ||
    right < frame.right ||
    bottom < frame.bottom ||
    signal.aborted
  ) {
    show();
    return;
  }
  // A covered image would otherwise count as the largest contentful paint.
  pane.style.visibility = "hidden";
  let pending = true;
  function load() {
    if (!pending) return;
    pending = false;
    window.clearTimeout(timer);
    show();
  }
  function reveal() {
    map.off("movestart resize", reveal);
    pane.style.visibility = "";
    load();
  }
  const images = [...(patch ?? [])];
  const timer = window.setTimeout(() => {
    if (images.every((image) => image.complete && image.naturalWidth)) load();
    else reveal();
  }, limit);
  map.on("movestart resize", reveal);
  for (const image of images) image.addEventListener("error", reveal, { once: true, signal });
  signal.addEventListener(
    "abort",
    () => {
      pending = false;
      window.clearTimeout(timer);
      map.off("movestart resize", reveal);
    },
    { once: true },
  );
  return Object.assign(load, { reveal });
}
