// Clear poses can be copied straight from the sheet. Only a clipped heading
// needs CPU-readable pixels. All actors drawing this sheet share one scratch image.
export function maskedSprites(
  sheet: HTMLImageElement,
  columns: number,
  width: number,
  height: number,
  count: number,
) {
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const reader = canvas.getContext("2d", { willReadFrequently: true });
  if (!reader) throw new Error("Canvas unavailable");
  const frames = new Map<number, { image: ImageData; pixels: Uint16Array | Uint32Array }>();
  let scratch: ImageData | undefined;
  function copy(ctx: CanvasRenderingContext2D, base: number, x: number, y: number) {
    ctx.clearRect(x, y, width, height);
    ctx.drawImage(
      sheet,
      (base % columns) * width,
      Math.floor(base / columns) * height,
      width,
      height,
      x,
      y,
      width,
      height,
    );
  }
  const template = (base: number) => {
    const cached = frames.get(base);
    if (cached) return cached;
    copy(reader, base, 0, 0);
    const image = reader.getImageData(0, 0, width, height);
    const pixels: number[] = [];
    for (let i = 3; i < image.data.length; i += 4) if (image.data[i]) pixels.push(i);
    const Offsets = image.data.length <= 65536 ? Uint16Array : Uint32Array;
    const frame = { image, pixels: Offsets.from(pixels) };
    frames.set(base, frame);
    return frame;
  };
  return {
    count,
    maskSize: (base: number) => Math.ceil(template(base).pixels.length / 8),
    draw(
      context: CanvasRenderingContext2D,
      base: number,
      x: number,
      y: number,
      bytes?: Uint8Array,
      offset = 0,
      stride = 1,
    ) {
      if (!bytes) {
        copy(context, base, x, y);
        return;
      }
      const { image, pixels } = template(base);
      scratch ??= new ImageData(width, height);
      scratch.data.set(image.data);
      for (let j = 0; j < pixels.length; j++)
        if (!(bytes[offset + (j >> 3) * stride] & (1 << (j & 7)))) scratch.data[pixels[j]] = 0;
      context.putImageData(scratch, x, y);
    },
  };
}
