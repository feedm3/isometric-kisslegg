import type { MapTexture } from "./map-texture";

// The surveyed foreground is sampled on the original sprite grid. Extend its
// classification two samples beyond the silhouette so fine exterior pixels can
// survive on the clear side of a roof and remain hidden on the blocked side.
type Index = Uint16Array | Uint32Array;
const outlines = new WeakMap<MapTexture, Map<string, Index>>();
const neighbours = [-2, -1, 0, 1, 2]
  .flatMap((y) => [-2, -1, 0, 1, 2].map((x) => ({ x, y, d: x * x + y * y })))
  .sort((a, b) => a.d - b.d);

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
) {
  const shape = outlines.get(image) ?? new Map<string, Index>();
  outlines.set(image, shape);
  const key = `${column}/${cell}/${baseDensity}`;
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
    const Offsets = cell * cell <= 65535 ? Uint16Array : Uint32Array;
    nearest = new Offsets(cell * cell);
    for (let i = 0; i < nearest.length; i++) {
      if (alpha[i * 4 + 3]) {
        nearest[i] = i + 1;
        continue;
      }
      const x = i % cell,
        y = Math.floor(i / cell);
      for (const delta of neighbours) {
        const c = x + delta.x,
          r = y + delta.y;
        if (c < 0 || r < 0 || c >= cell || r >= cell) continue;
        const j = r * cell + c;
        if (alpha[j * 4 + 3]) {
          nearest[i] = j + 1;
          break;
        }
      }
    }
    shape.set(key, nearest);
  }
  scratch.clearRect(0, 0, cell, cell);
  visible();
  const shown = scratch.getImageData(0, 0, cell, cell);
  const blocker = scratch.createImageData(cell, cell);
  for (let i = 0; i < nearest.length; i++) {
    const source = nearest[i];
    if (source && !shown.data[(source - 1) * 4 + 3]) blocker.data[i * 4 + 3] = 255;
  }
  scratch.putImageData(blocker, 0, 0);
  target.globalCompositeOperation = "destination-out";
  target.drawImage(
    scratch.canvas,
    left,
    top,
    rw,
    rh,
    0,
    0,
    target.canvas.width,
    target.canvas.height,
  );
  target.globalCompositeOperation = "source-over";
}
