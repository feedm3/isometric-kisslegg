import coverage from "../data/rail-masks.json";
import station from "../data/station.json";
import { fetchMapAsset } from "./map-asset";

type Part = "rear" | "coach" | "front";
// Erases the hidden samples, each moved by every shift in native pixels.
type Clip = (
  context: CanvasRenderingContext2D,
  width: number,
  height: number,
  shifts?: readonly (readonly [number, number])[],
  prepared?: ImageData,
) => ImageData | undefined;
const inPlace = [[0, 0]] as const;

const slots = 128 * 4;
const cell = station.coachCell;
const partIndex = { rear: 0, coach: 1, front: 2 };
const available: Record<string, Set<number>> = Object.fromEntries(
  Object.entries(coverage).map(([kind, pages]) => [kind, new Set(pages)]),
);
export const hiddenCoach: Clip = (ctx) => {
  ctx.clearRect(0, 0, ctx.canvas.width, ctx.canvas.height);
  return undefined;
};

function readPage(buffer: ArrayBuffer, scratch: HTMLCanvasElement) {
  const bytes = new Uint8Array(buffer);
  const variants = new DataView(buffer);
  const offsets = [0, 0];
  const header = slots * 3 * 2;
  if (bytes.length < header) throw Error("Incomplete rail poses");
  let offset = header;
  while (offset < bytes.length) {
    const [left, top, width, height] = bytes.subarray(offset, offset + 4);
    if (!width || !height || left + width > cell || top + height > cell) {
      throw Error("Invalid coach mask bounds");
    }
    offsets.push(offset);
    offset += 4 + Math.ceil((width * height) / 8);
  }
  if (offset !== bytes.length) throw Error("Incomplete coach mask");
  for (let i = 0; i < header; i += 2) {
    if (variants.getUint16(i, true) >= offsets.length) throw Error("Missing coach mask");
  }
  const masks = new Map<number, Clip>();
  return (pose: number): Clip | undefined => {
    const variant = variants.getUint16(pose * 2, true);
    if (variant === 0) return undefined;
    if (variant === 1) return hiddenCoach;
    const cached = masks.get(variant);
    if (cached) return cached;
    const start = offsets[variant];
    const [x, y, w, h] = bytes.subarray(start, start + 4);
    const clip: Clip = (ctx, width, height, shifts = inPlace, prepared) => {
      // The visible artwork is symmetrically cropped around the ground anchor.
      // Map the cropped 2x visibility sample to the actual output backing store.
      if (scratch.width !== w) scratch.width = w;
      if (scratch.height !== h) scratch.height = h;
      const paint = scratch.getContext("2d");
      if (!paint) return;
      // Reuse the unpacked bits only within this coach paint. Both passes
      // still upload to the shared scratch canvas before compositing.
      const mask = prepared ?? paint.createImageData(w, h);
      if (!prepared)
        for (let i = 0; i < w * h; i++) {
          if (bytes[start + 4 + (i >> 3)] & (1 << (i & 7))) mask.data[i * 4 + 3] = 255;
        }
      paint.putImageData(mask, 0, 0);
      const scaleX = ctx.canvas.width / (2 * width);
      const scaleY = ctx.canvas.height / (2 * height);
      ctx.save();
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.globalCompositeOperation = "destination-out";
      for (const [dx, dy] of shifts)
        ctx.drawImage(
          scratch,
          ctx.canvas.width / 2 + (x + 2 * dx - cell / 2) * scaleX,
          ctx.canvas.height / 2 + (y + 2 * dy - cell / 2) * scaleY,
          w * scaleX,
          h * scaleY,
        );
      ctx.restore();
      return mask;
    };
    masks.set(variant, clip);
    return clip;
  };
}

export function railMasks(signal: AbortSignal, refresh: () => void) {
  const scratch = document.createElement("canvas");
  scratch.width = scratch.height = 1;
  type Page = { abort: AbortController; read?: ReturnType<typeof readPage> };
  // The longest consist spans less than a page. Eight slots can serve three
  // trains straddling a boundary and leave two recent sections warm.
  const pages = new Map<string, Page>();
  function hide() {
    if (!pages.size) return;
    for (const page of pages.values()) page.abort.abort();
    pages.clear();
    scratch.width = scratch.height = 1;
  }
  signal.addEventListener("abort", hide, { once: true });
  return {
    hide,
    at(kind: string, part: Part, distance: number): Clip | undefined {
      if (signal.aborted) return;
      const sample = Math.round(distance * 4);
      const section = Math.floor(sample / slots);
      if (!available[kind]?.has(section)) return;
      const key = `${kind}-${section}`;
      const pose = partIndex[part] * slots + sample - section * slots;
      const cached = pages.get(key);
      if (cached) {
        pages.delete(key);
        pages.set(key, cached);
        return cached.read?.(pose);
      }
      if (pages.size >= 8) {
        const first = pages.keys().next().value;
        if (first !== undefined) {
          pages.get(first)?.abort.abort();
          pages.delete(first);
        }
      }
      const page: Page = { abort: new AbortController() };
      pages.set(key, page);
      fetchMapAsset(`rail-masks/${key}.pack`, { signal: page.abort.signal })
        .then(async (response) => {
          if (!response.ok || !response.body) throw Error("Missing countryside rail mask");
          return new Response(
            response.body.pipeThrough(new DecompressionStream("gzip")),
          ).arrayBuffer();
        })
        .then((buffer) => {
          if (page.abort.signal.aborted) return;
          page.read = readPage(buffer, scratch);
          refresh();
        })
        .catch(() => {
          // A missing optional mask leaves the clean train usable. Requests
          // resume when this page is evicted or the scene comes back into view.
        });
      return undefined;
    },
  };
}
