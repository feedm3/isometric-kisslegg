import { fetchMapAsset, mapAsset, mapImage } from "./map-asset";
import { blockSprite } from "./sprite-occlusion";

// The baker centres each tight crop on its ground anchor at this sample density.
export const vehicleArtDensity = 16;
export type DetailModel = {
  path: string;
  clipped?: boolean;
  columns?: number;
  column?: number;
  density?: number;
};

type ModelImage = {
  image: HTMLImageElement;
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
  const image = mapImage();
  image.src = mapAsset(key);
  const heading: ModelImage = { image, pixels: 0, ready: Promise.resolve() };
  headings.set(key, heading);
  heading.ready = image.decode().then(
    () => {
      heading.pixels = image.naturalWidth * image.naturalHeight;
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
  paintBase: (ctx: CanvasRenderingContext2D, frame: number) => void,
  model: (frame: number, pose: number) => DetailModel | undefined,
  glaze?: string,
  cleanFrame?: (ctx: CanvasRenderingContext2D, frame: number) => void,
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

  function base(frame: number) {
    if (canvas.width !== cell || canvas.height !== cell) {
      canvas.width = canvas.height = cell;
    }
    canvas.style.padding = "";
    ctx.clearRect(0, 0, cell, cell);
    paintBase(ctx, frame);
  }

  function tint() {
    if (!glaze) return;
    ctx.globalCompositeOperation = "source-atop";
    ctx.fillStyle = glaze;
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.globalCompositeOperation = "source-over";
  }

  function paint(frame: number, requested: number, pose = 0) {
    const detail = requested > baseDensity ? model(frame, pose) : undefined;
    const artDensity = detail?.density ?? vehicleArtDensity;
    const density = Math.min(artDensity, Math.max(baseDensity, Math.ceil(requested)));
    if (previous === frame && samples === density && lastDetail === detail?.path) return;
    if (lastDetail !== detail?.path) currentImage = undefined;
    lastDetail = detail?.path;
    previous = frame;
    samples = density;
    const generation = ++revision;
    if (!detail) {
      base(frame);
      tint();
      return;
    }
    const heading = currentImage ?? modelImage(detail.path);
    if (!heading.failedAt) currentImage = heading;
    function draw(image: HTMLImageElement) {
      // CSS padding keeps the original ground anchor and hit box. Only the
      // rectangle occupied by this heading allocates a high-resolution canvas.
      const sourceWidth = image.naturalWidth / (detail?.columns ?? 1);
      const width = sourceWidth / artDensity;
      const height = image.naturalHeight / artDensity;
      const size = cell / baseDensity;
      const pw = Math.ceil(width * density);
      const ph = Math.ceil(height * density);
      if (canvas.width !== pw || canvas.height !== ph) {
        canvas.width = pw;
        canvas.height = ph;
      } else {
        ctx.clearRect(0, 0, pw, ph);
      }
      canvas.style.boxSizing = "border-box";
      canvas.style.padding = `${(size - height) / 2}px ${(size - width) / 2}px`;
      ctx.drawImage(
        image,
        (detail?.column ?? 0) * sourceWidth,
        0,
        sourceWidth,
        image.naturalHeight,
        0,
        0,
        pw,
        ph,
      );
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
        );
      }
      tint();
    }
    if (heading.pixels) {
      draw(heading.image);
    } else {
      base(frame);
      tint();
      if (!heading.failedAt)
        void heading.ready.then(() => {
          if (generation === revision && heading.pixels && !canvas.hidden && canvas.isConnected)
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
    currentImage = undefined;
  }
  return Object.assign(paint, { release });
}
