import type { MapTexture } from "./map-texture";

// The surveyed foreground is sampled on the original sprite grid. Extend its
// classification two samples beyond the silhouette so fine exterior pixels can
// survive on the clear side of a roof and remain hidden on the blocked side.
type Index = Uint16Array | Uint32Array;
// One visibility bit per non-transparent sample of the clean body, in
// reading order. Station masks interleave the bytes of several poses.
export type PackedMask = { bytes: Uint8Array; column: number; stride: number };
const outlines = new WeakMap<MapTexture, Map<string, Index>>();
// putImageData copies synchronously. A single cutout per packed cell size
// (76 for roads, 224 for the station) can serve every vehicle and heading.
const cutouts = new Map<number, ImageData>();
const neighbours = [-2, -1, 0, 1, 2]
  .flatMap((y) => [-2, -1, 0, 1, 2].map((x) => ({ x, y, d: x * x + y * y })))
  .sort((a, b) => a.d - b.d);

// Give every sample without a source the source of its nearest classified
// neighbour, however far. A cast shadow lies well outside the silhouette and
// is hidden with the part of the body it belongs to.
export function spreadNearest(nearest: Index, size: number) {
  const count = nearest.length;
  const distance = new Float32Array(count);
  for (let i = 0; i < count; i++) distance[i] = nearest[i] ? 0 : 1e9;
  const take = (i: number, j: number, cost: number) => {
    if (distance[j] + cost >= distance[i]) return;
    distance[i] = distance[j] + cost;
    nearest[i] = nearest[j];
  };
  // Two chamfer sweeps, forwards and backwards.
  for (const step of [1, -1]) {
    for (let i = step > 0 ? 0 : count - 1; i >= 0 && i < count; i += step) {
      const x = i % size;
      const row = i - step * size;
      const inside = row >= 0 && row < count;
      if (x - step >= 0 && x - step < size) {
        take(i, i - step, 1);
        if (inside) take(i, row - step, Math.SQRT2);
      }
      if (inside) {
        take(i, row, 1);
        if (x + step >= 0 && x + step < size) take(i, row + step, Math.SQRT2);
      }
    }
  }
  return nearest;
}

function outline(alpha: Uint8ClampedArray, cell: number, packed: boolean) {
  const Offsets = cell * cell <= 65535 ? Uint16Array : Uint32Array;
  const nearest = new Offsets(cell * cell);
  const body: number[] = [];
  for (let i = 0; i < nearest.length; i++) if (alpha[i * 4 + 3]) body.push(i);
  // Only about a tenth of a coach cell is painted. Start at those samples
  // and visit their neighbours in distance order. The first claim wins
  // the same ties as a search from each empty pixel in reading order.
  for (const { x, y } of neighbours) {
    const shift = y * cell + x;
    for (let i = 0; i < body.length; i++) {
      const source = body[i];
      const target = source - shift;
      if (target < 0 || target >= nearest.length || nearest[target]) continue;
      const column = (source % cell) - x;
      if (column >= 0 && column < cell) nearest[target] = (packed ? i : source) + 1;
    }
  }
  return spreadNearest(nearest, cell);
}

export function blockSprite(
  target: CanvasRenderingContext2D,
  image: MapTexture,
  column: number,
  columns: number,
  cell: number,
  baseDensity: number,
  artDensity: number,
  scratch: CanvasRenderingContext2D,
  visible: () => void,
  clean?: () => void,
  // Where the artwork sits in the target when its canvas also holds a shadow.
  [x, y, width, height]: number[] = [0, 0, target.canvas.width, target.canvas.height],
  packed?: PackedMask,
) {
  const shape = outlines.get(image) ?? new Map<string, Index>();
  outlines.set(image, shape);
  const key = `${column}/${cell}/${baseDensity}/${!!packed}`;
  let nearest = shape.get(key);
  const w = image.width / columns;
  const h = image.height;
  const rw = (w * baseDensity) / artDensity,
    rh = (h * baseDensity) / artDensity;
  const left = (cell - rw) / 2,
    top = (cell - rh) / 2;
  if (!nearest) {
    scratch.clearRect(0, 0, cell, cell);
    if (clean) clean();
    else {
      scratch.imageSmoothingEnabled = false;
      scratch.drawImage(image, column * w, 0, w, h, left, top, rw, rh);
      scratch.imageSmoothingEnabled = true;
    }
    const alpha = scratch.getImageData(0, 0, cell, cell).data;
    nearest = outline(alpha, cell, !!packed);
    shape.set(key, nearest);
  }
  const cached = packed && cutouts.get(cell);
  const blocker = cached ?? scratch.createImageData(cell, cell);
  if (packed) {
    if (!cached) cutouts.set(cell, blocker);
    // Cars and trains already carry the visibility bits. Avoid painting
    // the small sprite and reading all its pixels back for every new mask.
    const { bytes, column, stride } = packed;
    for (let i = 0; i < nearest.length; i++) {
      const bit = nearest[i] - 1;
      const keep = bit < 0 ? 1 : (bytes[column + (bit >> 3) * stride] >> (bit & 7)) & 1;
      blocker.data[i * 4 + 3] = 255 * (1 - keep);
    }
  } else {
    scratch.clearRect(0, 0, cell, cell);
    visible();
    const shown = scratch.getImageData(0, 0, cell, cell);
    for (let i = 0; i < nearest.length; i++) {
      const source = nearest[i];
      if (source && !shown.data[(source - 1) * 4 + 3]) blocker.data[i * 4 + 3] = 255;
    }
  }
  scratch.putImageData(blocker, 0, 0);
  target.globalCompositeOperation = "destination-out";
  // Map the whole cell, so the cut also reaches a shadow beside the artwork.
  const scaleX = width / rw,
    scaleY = height / rh;
  target.drawImage(
    scratch.canvas,
    0,
    0,
    cell,
    cell,
    x - left * scaleX,
    y - top * scaleY,
    cell * scaleX,
    cell * scaleY,
  );
  target.globalCompositeOperation = "source-over";
}
