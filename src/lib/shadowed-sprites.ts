import { type CastShadow, paintShadow } from "./cast-shadow";
import { spreadNearest } from "./sprite-occlusion";

type Offsets = Uint16Array | Uint32Array;
type Frame = { image: ImageData; pixels: Offsets; owners: Offsets };

// For each sample, one more than the position of its nearest body sample in
// the order a clipping mask counts them.
export function maskOwners(alpha: Uint8ClampedArray, size: number) {
  const owners = new (alpha.length <= 65536 * 4 ? Uint16Array : Uint32Array)(size * size);
  let body = 0;
  for (let i = 0; i < owners.length; i++) if (alpha[i * 4 + 3]) owners[i] = ++body;
  return spreadNearest(owners, size);
}

// A clipped vehicle keeps its shadow at the cost of its usual masked copy.
// The glazed body and its shadow are composed once per heading. Every shadow
// sample then follows the mask bit of the nearest body sample.
export function shadowedSprites(
  cell: number,
  density: number,
  paintClean: (ctx: CanvasRenderingContext2D, base: number) => void,
) {
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = cell;
  const context = canvas.getContext("2d", { willReadFrequently: true });
  if (!context) throw new Error("Canvas unavailable");
  const reader = context;
  const frames = new Map<string, Frame>();
  let scratch: ImageData | undefined;
  function compose(base: number, glaze: string | undefined, cast: CastShadow) {
    paintClean(reader, base);
    const owners = maskOwners(reader.getImageData(0, 0, cell, cell).data, cell);
    if (glaze) {
      reader.globalCompositeOperation = "source-atop";
      reader.fillStyle = glaze;
      reader.fillRect(0, 0, cell, cell);
      reader.globalCompositeOperation = "source-over";
    }
    paintShadow(reader, cast, density, cell / 2, cell / 2);
    const image = reader.getImageData(0, 0, cell, cell);
    const painted: number[] = [];
    for (let i = 3; i < image.data.length; i += 4) if (image.data[i]) painted.push(i);
    const Offsets = image.data.length <= 65536 ? Uint16Array : Uint32Array;
    return {
      image,
      pixels: Offsets.from(painted),
      owners: Offsets.from(painted.map((i) => owners[(i - 3) / 4] - 1)),
    };
  }
  return {
    draw(
      ctx: CanvasRenderingContext2D,
      base: number,
      glaze: string | undefined,
      cast: CastShadow,
      bytes: Uint8Array,
      offset: number,
    ) {
      const key = `${base}/${glaze}`;
      let frame = frames.get(key);
      if (!frame) {
        // A lap revisits the same few headings behind the same roofs.
        if (frames.size >= 96) frames.delete(frames.keys().next().value as string);
        frame = compose(base, glaze, cast);
        frames.set(key, frame);
      }
      const { image, pixels, owners } = frame;
      scratch ??= new ImageData(cell, cell);
      scratch.data.set(image.data);
      for (let k = 0; k < pixels.length; k++) {
        const j = owners[k];
        if (!(bytes[offset + (j >> 3)] & (1 << (j & 7)))) scratch.data[pixels[k]] = 0;
      }
      ctx.putImageData(scratch, 0, 0);
    },
  };
}
