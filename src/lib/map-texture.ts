import { fetchMapAsset, mapAsset, mapImage } from "./map-asset";
import { bundledBytes } from "./map-bundle-loader";

export type MapTexture = HTMLImageElement | HTMLCanvasElement;

let needsStraightAlpha: Promise<boolean> | undefined;

// The same translucent shadow pixel encoded as PNG and lossless WebP. Some
// decoders round differently when premultiplying WebP before compositing.
async function compareAlphaDecoders() {
  const sources = [
    "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGNwtDKwAQACUwDop8EwkwAAAABJRU5ErkJggg==",
    "data:image/webp;base64,UklGRh4AAABXRUJQVlA4TBEAAAAvAAAAEAdQnQYVpjyBiOh/AAA=",
  ];
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 1;
  const ctx = canvas.getContext("2d", { willReadFrequently: true });
  if (!ctx || typeof createImageBitmap !== "function") return false;
  const [png, webp] = await Promise.all(
    sources.map(async (src) => {
      const image = new Image();
      image.src = src;
      await image.decode();
      ctx.fillStyle = "black";
      ctx.fillRect(0, 0, 1, 1);
      ctx.drawImage(image, 0, 0);
      return ctx.getImageData(0, 0, 1, 1).data[1];
    }),
  );
  return png !== webp;
}

function straightAlphaNeeded(path: string) {
  if (!path.endsWith(".rgba.webp")) return false;
  needsStraightAlpha ??= compareAlphaDecoders().catch(() => false);
  return needsStraightAlpha;
}

// Textures that always appear together share one file and one request:
// "folder/mid.pack#1200,3400.rgba.webp" names 3400 bytes from byte 1200.
const packs = new Map<string, Promise<Blob>>();

function packBlob(path: string, priority: RequestPriority) {
  let pack = packs.get(path);
  if (!pack) {
    // Parts are requested together. Later tiers and visits use the HTTP cache.
    pack = fetchMapAsset(path, { priority })
      .then((response) => {
        if (!response.ok) throw Error(`Missing map textures: ${path}`);
        return response.blob();
      })
      .finally(() => packs.delete(path));
    packs.set(path, pack);
  }
  return pack;
}

// Neighbouring cells can enter the view long after the shared fetch finished.
// Retain compressed bytes until the last cell leaves the tier.
type CompanionPack = { bytes: Promise<Blob>; users: number };
const companionPacks = new WeakMap<AbortSignal, Map<string, CompanionPack>>();

export async function loadMapTexture(
  path: string,
  signal?: AbortSignal,
  priority: RequestPriority = "auto",
  scene?: AbortSignal,
): Promise<MapTexture> {
  if (!scene || !signal || !path.startsWith("scene-dressing/") || !path.includes("#"))
    return decodeTexture(path, signal, priority);

  signal.throwIfAborted();
  scene.throwIfAborted();
  const pack = path.slice(0, path.indexOf("#"));
  let cache = companionPacks.get(scene);
  if (!cache) {
    cache = new Map();
    companionPacks.set(scene, cache);
  }
  const entry = cache.get(pack) ?? { bytes: packBlob(pack, priority), users: 0 };
  if (entry.users++ === 0) cache.set(pack, entry);
  const forget = () => {
    if (cache.get(pack) === entry) cache.delete(pack);
  };
  signal.addEventListener(
    "abort",
    () => {
      if (--entry.users === 0) forget();
    },
    { once: true },
  );
  try {
    return await decodeTexture(path, signal, priority, entry.bytes);
  } catch (error) {
    // A corrupt slice must be retried even if another cell decoded successfully.
    if (!signal.aborted) forget();
    throw error;
  }
}

async function packedPart(
  path: string,
  priority: RequestPriority,
  signal: AbortSignal | undefined,
  shared?: Promise<Blob>,
) {
  const bytes = bundledBytes(path, signal, priority);
  if (bytes) return new Blob([await bytes], { type: "image/webp" });
  const [pack, part] = path.split("#");
  if (!part) return;
  const [start, length] = part.split(",").map((value) => Number.parseInt(value, 10));
  const blob = await (shared ?? packBlob(pack, priority));
  if (blob.size < start + length) throw Error(`Incomplete map textures: ${pack}`);
  return blob.slice(start, start + length, "image/webp");
}

async function decodeTexture(
  path: string,
  signal: AbortSignal | undefined,
  priority: RequestPriority,
  shared?: Promise<Blob>,
): Promise<MapTexture> {
  const [straight, part] = await Promise.all([
    straightAlphaNeeded(path),
    packedPart(path, priority, signal, shared),
  ]);
  signal?.throwIfAborted();
  if (straight) {
    let source = part;
    if (!source) {
      const response = await fetchMapAsset(path, { signal, priority });
      if (!response.ok) throw Error(`Missing map texture: ${path}`);
      source = await response.blob();
    }
    const texture = await createImageBitmap(source, {
      premultiplyAlpha: "none",
      colorSpaceConversion: "none",
    });
    if (signal?.aborted) {
      texture.close();
      signal.throwIfAborted();
    }
    // Premultiply once at native resolution, before filtering at fractional zoom.
    // The CPU canvas uses the same integer rounding as the original PNG textures.
    const canvas = document.createElement("canvas");
    canvas.width = texture.width;
    canvas.height = texture.height;
    try {
      const ctx = canvas.getContext("2d", { willReadFrequently: true });
      if (!ctx) throw Error("Canvas unavailable");
      ctx.drawImage(texture, 0, 0);
      return canvas;
    } finally {
      texture.close();
    }
  }
  const image = mapImage();
  const local = part && URL.createObjectURL(part);
  if (!local) image.fetchPriority = priority;
  image.src = local ?? mapAsset(path);
  const cancel = () => image.removeAttribute("src");
  signal?.addEventListener("abort", cancel, { once: true });
  try {
    await image.decode();
    return image;
  } finally {
    signal?.removeEventListener("abort", cancel);
    if (local) URL.revokeObjectURL(local);
  }
}
