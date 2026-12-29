import { type CastShadow, paintShadow, shadowBounds, shadowRasterDensity } from "./cast-shadow";
import { fetchMapAsset } from "./map-asset";
import { loadMapTexture, type MapTexture } from "./map-texture";
import { blockSprite, type PackedMask } from "./sprite-occlusion";

// The baker centres each tight crop on its ground anchor at this sample density.
export const vehicleArtDensity = 16;
export type DetailModel = {
  path: string;
  // A baked sprite supplies its visible pixels. Road and station models
  // can instead supply the underlying bits for the same cut.
  clipped?: boolean | PackedMask;
  // The model's entire lower edge lies inside its cast footprint.
  trimBelowShadow?: boolean;
  columns?: number;
  column?: number;
  density?: number;
};

type ModelImage = {
  image?: MapTexture;
  ready: Promise<void>;
  pixels: number;
  failedAt?: number;
  retry?: ReturnType<typeof retryNotice>;
};
const retryDelay = 30_000;

function retryDue(failedAt: number) {
  return (
    performance.now() - failedAt >= retryDelay && navigator.onLine !== false && !document.hidden
  );
}

// A paused camera has no future tick to notice a failed asset. Share one
// wake-up among the actors waiting for it, even across a small pan.
// Give a transient error one timed attempt. After that, wait for an
// actual reconnection instead of polling a permanently unavailable file.
function retryNotice(failedAt: number, timed: boolean) {
  const waiting = new Set<() => void>();
  let timer: ReturnType<typeof setTimeout> | undefined;
  function cancel() {
    clearTimeout(timer);
    timer = undefined;
    window.removeEventListener("online", resume);
    document.removeEventListener("visibilitychange", resume);
  }
  function resume() {
    if (navigator.onLine === false) return;
    if (document.hidden) {
      document.addEventListener("visibilitychange", resume);
      return;
    }
    cancel();
    for (const repaint of waiting) repaint();
    waiting.clear();
  }
  return (repaint: () => void) => {
    if (!waiting.size) {
      if (timed) timer = setTimeout(resume, Math.max(0, failedAt + retryDelay - performance.now()));
      window.addEventListener("online", resume);
    }
    waiting.add(repaint);
    return () => {
      waiting.delete(repaint);
      if (!waiting.size) cancel();
    };
  };
}

const headings = new Map<string, ModelImage>();
const pixelBudget = 4 * 1024 * 1024;
let cachedPixels = 0;
const aliases: [string, string][] = JSON.parse(process.env.NEXT_PUBLIC_MAP_SHARED_MODELS || "[]");

// Resolve before looking in the cache so the two scenes also share the
// decoded image and any pending request. Pose indices stay scene-specific.
function sharedPath(path: string) {
  if (path.endsWith(".webp")) {
    for (const [from, to] of aliases) {
      if (path.startsWith(from)) return to + path.slice(from.length);
    }
  }
  return path;
}

// A reconnect may replace the failed entry early. A second actor must join
// the request already started by its neighbour, even for an aliased page.
export function modelImage(path: string, retry = false) {
  const key = sharedPath(path);
  const cached = headings.get(key);
  if (
    cached &&
    (cached.failedAt === undefined || (!retry && performance.now() - cached.failedAt < retryDelay))
  ) {
    headings.delete(key);
    headings.set(key, cached);
    return cached;
  }
  const heading: ModelImage = { pixels: 0, ready: Promise.resolve() };
  headings.set(key, heading);
  heading.ready = loadMapTexture(key).then(
    (image) => {
      heading.image = image;
      heading.pixels = image.width * image.height;
      cachedPixels += heading.pixels;
      for (const [id, entry] of headings) {
        if (cachedPixels <= pixelBudget) break;
        if (!entry.pixels || entry === heading) continue;
        headings.delete(id);
        cachedPixels -= entry.pixels;
      }
    },
    () => {
      heading.failedAt = performance.now();
      heading.retry = retryNotice(heading.failedAt, !retry);
    },
  );
  return heading;
}

// Town walkers and junction cars deduplicate the low-detail frames independently
// of their close-up models. Fetch the signed frame-to-model table on first use.
export function detailCodes(path: string, signal: AbortSignal, refresh: () => void) {
  let codes: DataView | undefined;
  let pending = false;
  let visible = false;
  let failedAt: number | undefined;
  let refreshing = false;
  let cancel: (() => void) | undefined;
  function schedule(timed: boolean) {
    if (!visible || cancel || signal.aborted || failedAt === undefined) return;
    signal.addEventListener("abort", hide, { once: true });
    cancel = retryNotice(
      failedAt,
      timed,
    )(() => {
      signal.removeEventListener("abort", hide);
      cancel = undefined;
      failedAt = undefined;
      // artworkReady paints synchronously. A wide view or an empty patch
      // may no longer ask for the index. Only count an actual retry.
      refreshing = true;
      try {
        refresh();
      } finally {
        refreshing = false;
      }
    });
  }
  function hide() {
    visible = false;
    if (cancel) signal.removeEventListener("abort", hide);
    cancel?.();
    cancel = undefined;
  }
  async function load(retry: boolean) {
    pending = true;
    try {
      const response = await fetchMapAsset(path, { signal });
      if (!response.ok) throw new Error("Missing model index");
      codes = new DataView(await response.arrayBuffer());
    } catch {
      failedAt = performance.now();
      schedule(!retry);
    } finally {
      pending = false;
    }
    if (codes && visible && !signal.aborted) refresh();
  }
  function code(frame: number) {
    if (codes) return frame * 2 + 2 <= codes.byteLength ? codes.getInt16(frame * 2, true) : 0;
    visible = true;
    if (pending || cancel || signal.aborted) return 0;
    if (failedAt !== undefined) {
      if (!retryDue(failedAt)) {
        schedule(true);
        return 0;
      }
      failedAt = undefined;
    }
    void load(refreshing);
    return 0;
  }
  return Object.assign(code, { hide });
}

export function modelPainter(
  canvas: HTMLCanvasElement,
  cell: number,
  baseDensity: number,
  // Returns true when the frame already carries its glaze and shadow.
  paintBase: (ctx: CanvasRenderingContext2D, frame: number) => unknown,
  model: (frame: number, pose: number) => DetailModel | undefined,
  glaze?: string,
  cleanFrame?: (ctx: CanvasRenderingContext2D, frame: number) => void,
  shadow?: (frame: number, pose: number) => CastShadow | undefined,
) {
  const context = canvas.getContext("2d");
  if (!context) throw new Error("Canvas unavailable");
  const ctx = context;
  let previous = -1;
  let samples = 0;
  let lastDetail: string | undefined;
  let mask: HTMLCanvasElement | undefined;
  let revision = 0;
  let currentImage: ModelImage | undefined;
  let retry: { cancel: () => void; frame: number; requested: number; pose: number } | undefined;
  // A vehicle can cross dozens of foreground masks without turning. Keep
  // just its current full-resolution body, tint and shadow, before the cut.
  let unmasked: HTMLCanvasElement | undefined;
  let lastCast: CastShadow | undefined;
  let lastColumn: number | undefined;

  function base(frame: number) {
    if (canvas.width !== cell || canvas.height !== cell) {
      canvas.width = canvas.height = cell;
    }
    canvas.style.padding = "";
    ctx.clearRect(0, 0, cell, cell);
    return paintBase(ctx, frame) === true;
  }

  function tint() {
    if (!glaze) return;
    ctx.globalCompositeOperation = "source-atop";
    ctx.fillStyle = glaze;
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.globalCompositeOperation = "source-over";
  }

  // The cast shadow goes beneath the finished sprite. It is painted with the
  // heading, so a moving vehicle only updates its transform. A clipped base
  // frame needs its painter to hide the shadow with the body.
  function ground(frame: number, cast: CastShadow | undefined) {
    if (base(frame)) return;
    tint();
    if (cast && !cast.clipped) paintShadow(ctx, cast, baseDensity, cell / 2, cell / 2);
  }

  function dropHeading() {
    retry?.cancel();
    retry = undefined;
    currentImage = undefined;
  }

  function recover() {
    const next = retry;
    retry = undefined;
    if (!next || !currentImage || !lastDetail || canvas.hidden || !canvas.isConnected) return;
    const generation = revision;
    const heading = modelImage(lastDetail, true);
    currentImage = heading;
    // Keep the existing fallback untouched until the new page has pixels.
    // A newer pose or a released canvas owns its own paint by then.
    void heading.ready.then(() => {
      if (generation !== revision || canvas.hidden || !canvas.isConnected) return;
      if (heading.image) {
        previous = -1;
        paint(next.frame, next.requested, next.pose);
      } else if (heading.retry) {
        retry = { ...next, cancel: heading.retry(recover) };
      }
    });
  }

  function paint(frame: number, requested: number, pose = 0) {
    const detail = requested > baseDensity ? model(frame, pose) : undefined;
    const artDensity = detail?.density ?? vehicleArtDensity;
    const density = Math.min(artDensity, Math.max(baseDensity, Math.ceil(requested)));
    if (lastDetail !== detail?.path) dropHeading();
    else if (currentImage?.failedAt !== undefined && !retry && retryDue(currentImage.failedAt))
      dropHeading();
    else if (previous === frame && samples === density) return;
    const cast = shadow?.(frame, pose);
    // At low densities paintShadow already reuses a small shared raster.
    const sameHeading =
      detail?.clipped &&
      cast &&
      density > shadowRasterDensity &&
      currentImage &&
      samples === density &&
      lastCast === cast &&
      lastColumn === detail.column;
    if (!sameHeading) unmasked = undefined;
    lastCast = cast;
    lastColumn = detail?.column;
    lastDetail = detail?.path;
    previous = frame;
    samples = density;
    const generation = ++revision;
    if (!detail) {
      ground(frame, cast);
      return;
    }
    const heading = currentImage ?? modelImage(detail.path);
    currentImage = heading;
    function draw(image: MapTexture) {
      // CSS padding keeps the original ground anchor and hit box. Only the
      // rectangle occupied by this heading allocates a high-resolution canvas.
      const sourceWidth = image.width / (detail?.columns ?? 1);
      const width = sourceWidth / artDensity;
      const height = image.height / artDensity;
      const size = cell / baseDensity;
      const pw = Math.ceil(width * density);
      const ph = Math.ceil(height * density);
      // A shadow reaches past the tight crop, mostly to the right. Extend the
      // backing store on that side only and keep the ground anchor in place.
      const padX = (size - width) / 2;
      const padY = (size - height) / 2;
      const reach = cast && shadowBounds(cast);
      const extend = (overhang: number, room: number) =>
        Math.ceil(Math.max(0, Math.min(room, overhang)) * density) / density;
      const left = reach ? extend(-reach.left - width / 2, padX) : 0;
      const right = reach ? extend(reach.right - width / 2, padX) : 0;
      const top = reach ? extend(-reach.top - height / 2, padY) : 0;
      // Tall coach roofs leave empty rows below the anchor in symmetric crops.
      // Keep a native pixel beyond the soft shadow. At fractional sample
      // heights, retain the full crop so rounding can't shift the mask.
      const trim =
        detail?.trimBelowShadow && reach && Number.isInteger(height * density)
          ? Math.max(0, Math.floor(height / 2 - reach.bottom - 1))
          : 0;
      const bottom = reach ? extend(reach.bottom - height / 2, padY) - trim : 0;
      const ox = Math.round(left * density);
      const oy = Math.round(top * density);
      const cw = ox + pw + Math.round(right * density);
      const ch = oy + ph + Math.round(bottom * density);
      if (canvas.width !== cw || canvas.height !== ch) {
        canvas.width = cw;
        canvas.height = ch;
      } else {
        ctx.clearRect(0, 0, cw, ch);
      }
      canvas.style.boxSizing = "border-box";
      canvas.style.padding = `${padY - top}px ${padX - right}px ${padY - bottom}px ${padX - left}px`;
      if (unmasked) {
        ctx.drawImage(unmasked, 0, 0);
      } else {
        ctx.drawImage(
          image,
          (detail?.column ?? 0) * sourceWidth,
          0,
          sourceWidth,
          image.height,
          ox,
          oy,
          pw,
          ph,
        );
        tint();
        if (cast) paintShadow(ctx, cast, density, ox + pw / 2, oy + ph / 2);
        // Wait for a second pose so isolated clips and turns need no copy.
        if (sameHeading) {
          const copy = document.createElement("canvas");
          copy.width = cw;
          copy.height = ch;
          const buffer = copy.getContext("2d");
          if (buffer) {
            buffer.drawImage(canvas, 0, 0);
            unmasked = copy;
            copy.addEventListener("contextlost", () => {
              if (unmasked === copy) unmasked = undefined;
            });
          }
        }
      }
      // Always cut the current pose, including its shadow.
      if (detail?.clipped) {
        mask ??= document.createElement("canvas");
        if (mask.width !== cell || mask.height !== cell) mask.width = mask.height = cell;
        const low = mask.getContext("2d", { willReadFrequently: true });
        if (!low) throw new Error("Canvas unavailable");
        blockSprite(
          ctx,
          image,
          detail.column ?? 0,
          detail.columns ?? 1,
          cell,
          baseDensity,
          artDensity,
          low,
          () => paintBase(low, frame),
          cleanFrame && (() => cleanFrame(low, frame)),
          [ox, oy, pw, ph],
          detail.clipped === true ? undefined : detail.clipped,
        );
      }
    }
    if (heading.image) {
      draw(heading.image);
    } else {
      ground(frame, cast);
      if (retry) {
        // A walk cycles through many poses on one page. Keep one subscription
        // and resume on the current column instead of replaying the old pose.
        retry.frame = frame;
        retry.requested = requested;
        retry.pose = pose;
      } else if (heading.failedAt === undefined || heading.retry) {
        void heading.ready.then(() => {
          if (generation !== revision) return;
          if (canvas.hidden || !canvas.isConnected) {
            dropHeading();
            previous = -1;
          } else if (heading.image) {
            draw(heading.image);
          } else if (heading.retry) {
            retry = { cancel: heading.retry(recover), frame, requested, pose };
          }
        });
      }
    }
  }
  function release() {
    if (previous < 0) return;
    dropHeading();
    revision++;
    previous = -1;
    if (canvas.width !== cell || canvas.height !== cell) canvas.width = canvas.height = cell;
    canvas.style.padding = "";
    mask = undefined;
    unmasked = undefined;
  }
  return Object.assign(paint, { release });
}
