import { type CastShadow, paintShadow, shadowBounds, shadowRasterDensity } from "./cast-shadow";
import { fetchMapAsset } from "./map-asset";
import { loadMapTexture, type MapTexture } from "./map-texture";
import { blockSprite } from "./sprite-occlusion";

// The baker centres each tight crop on its ground anchor at this sample density.
export const vehicleArtDensity = 16;
export type DetailModel = {
  path: string;
  clipped?: boolean;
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
};
const headings = new Map<string, ModelImage>();
const pixelBudget = 4 * 1024 * 1024;
let cachedPixels = 0;

export function modelImage(key: string) {
  const cached = headings.get(key);
  if (cached && (!cached.failedAt || performance.now() - cached.failedAt < 30000)) {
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
    },
  );
  return heading;
}

// Town walkers and junction cars deduplicate the low-detail frames independently
// of their close-up models. Fetch the signed frame-to-model table on first use.
export function detailCodes(path: string, signal: AbortSignal, refresh: () => void) {
  let codes: DataView | undefined;
  let pending = false;
  let retryAfter = 0;
  return (frame: number) => {
    if (codes) return frame * 2 + 2 <= codes.byteLength ? codes.getInt16(frame * 2, true) : 0;
    if (!pending && !signal.aborted && performance.now() >= retryAfter) {
      pending = true;
      void fetchMapAsset(path, { signal })
        .then(async (response) => {
          if (!response.ok) throw new Error("Missing model index");
          codes = new DataView(await response.arrayBuffer());
          if (!signal.aborted) refresh();
        })
        .catch(() => {
          retryAfter = performance.now() + 30000;
        })
        .finally(() => {
          pending = false;
        });
    }
    return 0;
  };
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

  function paint(frame: number, requested: number, pose = 0) {
    const detail = requested > baseDensity ? model(frame, pose) : undefined;
    const artDensity = detail?.density ?? vehicleArtDensity;
    const density = Math.min(artDensity, Math.max(baseDensity, Math.ceil(requested)));
    if (previous === frame && samples === density && lastDetail === detail?.path) return;
    if (lastDetail !== detail?.path) currentImage = undefined;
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
    if (!heading.failedAt) currentImage = heading;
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
        );
      }
    }
    if (heading.image) {
      draw(heading.image);
    } else {
      ground(frame, cast);
      if (!heading.failedAt)
        void heading.ready.then(() => {
          if (generation === revision && heading.image && !canvas.hidden && canvas.isConnected)
            draw(heading.image);
          else if (generation === revision) {
            currentImage = undefined;
            previous = -1;
          }
        });
    }
  }
  function release() {
    if (previous < 0) return;
    revision++;
    previous = -1;
    if (canvas.width !== cell || canvas.height !== cell) canvas.width = canvas.height = cell;
    canvas.style.padding = "";
    mask = undefined;
    unmasked = undefined;
    currentImage = undefined;
  }
  return Object.assign(paint, { release });
}
