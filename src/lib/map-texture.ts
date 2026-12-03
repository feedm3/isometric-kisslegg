import { fetchMapAsset, mapAsset, mapImage } from "./map-asset";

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

export async function loadMapTexture(path: string, signal?: AbortSignal): Promise<MapTexture> {
  if (await straightAlphaNeeded(path)) {
    const response = await fetchMapAsset(path, { signal });
    if (!response.ok) throw Error(`Missing map texture: ${path}`);
    const texture = await createImageBitmap(await response.blob(), {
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
  signal?.throwIfAborted();
  const image = mapImage();
  image.src = mapAsset(path);
  const cancel = () => image.removeAttribute("src");
  signal?.addEventListener("abort", cancel, { once: true });
  try {
    await image.decode();
    return image;
  } finally {
    signal?.removeEventListener("abort", cancel);
  }
}
