// Runtime shadows for vehicles, cast by the same sun as the baked scenery.
// scripts/map/landscape.py displaces a roof's shadow 0.55 m east and 0.35 m
// north per metre of height. scripts/map/raster.py holds the camera.
export const sun = { east: 0.55, north: 0.35 };
const scale = 3.8;
const azimuth = (25 * Math.PI) / 180;
const elevation = (38 * Math.PI) / 180;
const a = Math.cos(azimuth);
const b = Math.sin(azimuth);
const c = Math.sin(elevation);

// Native map pixels for a ground offset in metres.
export function groundPixels(east: number, north: number) {
  return [scale * (a * east - b * north), -scale * c * (b * east + a * north)];
}

// Metres on level ground for an offset in native map pixels.
export function groundMetres(x: number, y: number) {
  const p = x / scale;
  const q = -y / (scale * c);
  return [a * p + b * q, a * q - b * p];
}

// Where the shadow of a point this many metres above the ground lands, in
// native pixels from the spot directly below it.
export function shadowReach(height: number) {
  return groundPixels(sun.east * height, sun.north * height);
}

// Metres along the vehicle, to its left, and above the road. A fourth entry
// keeps a coupled end from throwing its shadow along the train onto a neighbour.
export type Solid = readonly (readonly [number, number, number, boolean?])[];

function ring(length: number, halfWidth: number, height: number): Solid {
  const half = length / 2;
  return [
    [-half, -halfWidth, height],
    [-half, halfWidth, height],
    [half, halfWidth, height],
    [half, -halfWidth, height],
  ];
}

// The outlines follow scripts/map/traffic.py and lorry.py.
const car: Solid = [
  [-2.2, -0.65, 0.72],
  [-2.2, 0.65, 0.72],
  [-1.88, -0.87, 0.88],
  [-1.88, 0.87, 0.88],
  [1.87, -0.83, 0.88],
  [1.87, 0.83, 0.88],
  [2.2, -0.64, 0.68],
  [2.2, 0.64, 0.68],
];
export const solids = {
  car: [...car, [-0.91, -0.65, 1.45], [-0.91, 0.65, 1.45], [0.34, -0.65, 1.45], [0.34, 0.65, 1.45]],
  // The delivery hatchback: the same body at 0.88 of the length and 0.94 of
  // the width, under a longer and higher roof.
  punto: [
    ...car.map(([along, side, height]) => [along * 0.88, side * 0.94, height] as const),
    [-1.31, -0.61, 1.53],
    [-1.31, 0.61, 1.53],
    [0.31, -0.61, 1.53],
    [0.31, 0.61, 1.53],
  ],
  wagon: [
    ...car,
    [-1.39, -0.65, 1.54],
    [-1.39, 0.65, 1.54],
    [0.34, -0.65, 1.54],
    [0.34, 0.65, 1.54],
  ],
  truck: [
    ...ring(6.9, 1.02, 1.07),
    [1.36, -0.99, 2.77],
    [1.36, 0.99, 2.77],
    [3.16, -0.99, 2.77],
    [3.16, 0.99, 2.77],
    [3.48, -1.11, 1.86],
    [3.48, 1.11, 1.86],
    // The mixing drum, widest and highest over the tandem axle.
    [-3.0, 0, 3.07],
    [-2.23, 0, 3.31],
    [-1.08, 0, 3.26],
    [0.18, 0, 2.89],
    [-2.23, -0.89, 2.42],
    [-2.23, 0.89, 2.42],
    [-1.08, -1.05, 2.21],
    [-1.08, 1.05, 2.21],
  ],
} satisfies Record<string, Solid>;

// A carriage body 0.3 m shorter than its length over couplers
// (scripts/map/train_models.py). The roof shoulder is bevelled.
export function coachSolid(length: number, rearCoupled: boolean, frontCoupled: boolean): Solid {
  const half = (length - 0.3) / 2;
  const points: [number, number, number, boolean][] = [];
  for (const [end, coupled] of [
    [-half, rearCoupled],
    [half, frontCoupled],
  ] as const) {
    for (const side of [-1, 1]) {
      points.push([end, side * 1.4, 3.5, coupled], [end, side * 1.1, 3.9, coupled]);
    }
  }
  return points;
}

function hull(points: number[][]) {
  const sorted = points.toSorted((p, q) => p[0] - q[0] || p[1] - q[1]);
  const cross = (o: number[], p: number[], q: number[]) =>
    (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0]);
  const half = (list: number[][]) => {
    const chain: number[][] = [];
    for (const point of list) {
      while (
        chain.length > 1 &&
        cross(chain[chain.length - 2], chain[chain.length - 1], point) <= 0
      )
        chain.pop();
      chain.push(point);
    }
    chain.pop();
    return chain;
  };
  return [...half(sorted), ...half(sorted.toReversed())];
}

export type CastShadow = {
  // Convex outline in native pixels around the ground anchor.
  outline: number[][];
  // Whether a roof or crown hides part of this pose.
  clipped?: boolean;
  // For pre-cut models, the visible ground relative to the same anchor.
  groundClip?: Path2D;
};

// Ground footprint joined with its sun-displaced silhouette.
export function castShadow(solid: Solid, angle: number): CastShadow {
  const co = Math.cos(angle);
  const si = Math.sin(angle);
  const points: number[][] = [];
  for (const [along, side, height, coupled] of solid) {
    const east = along * co - side * si;
    const north = along * si + side * co;
    points.push(groundPixels(east, north));
    let dx = sun.east * height;
    let dy = sun.north * height;
    if (coupled) {
      // Keep only the part of the displacement across the vehicle.
      const across = -dx * si + dy * co;
      dx = -across * si;
      dy = across * co;
    }
    points.push(groundPixels(east + dx, north + dy));
  }
  return { outline: hull(points) };
}

const cache = new Map<string, CastShadow>();
export function vehicleShadow(kind: keyof typeof solids, heading: number, headings: number) {
  const key = `${kind}/${heading}/${headings}`;
  let shadow = cache.get(key);
  if (!shadow) {
    shadow = castShadow(solids[kind], (heading * 2 * Math.PI) / headings);
    cache.set(key, shadow);
  }
  return shadow;
}

// The same outline for a frame that a roof or crown partly hides.
const hidden = new WeakMap<CastShadow, CastShadow>();
export function clippedShadow(shadow: CastShadow) {
  let twin = hidden.get(shadow);
  if (!twin) {
    twin = { outline: shadow.outline, clipped: true };
    hidden.set(shadow, twin);
  }
  return twin;
}

// Which base frames of a looping scene's sheet show a vehicle. The baker
// (scripts/map/cast_frames.py) lists, per solid, triples of first frame,
// frame count and heading out of 32. The first frame of a run shows the whole
// vehicle. The others lack the samples that scenery hides.
export type SheetCasts = Partial<Record<keyof typeof solids, readonly number[]>>;
export function sheetCasts(runs: SheetCasts) {
  const shadows: (CastShadow | undefined)[] = [];
  const whole: number[] = [];
  for (const kind of Object.keys(runs) as (keyof typeof solids)[]) {
    const list = runs[kind] ?? [];
    for (let i = 0; i + 2 < list.length; i += 3) {
      const first = list[i];
      const shadow = vehicleShadow(kind, list[i + 2], 32);
      shadows[first] = shadow;
      whole[first] = first;
      for (let frame = first + 1; frame < first + list[i + 1]; frame++) {
        shadows[frame] = clippedShadow(shadow);
        whole[frame] = first;
      }
    }
  }
  return {
    shadow: (frame: number) => shadows[frame],
    // The unclipped frame of the same vehicle, or undefined for other actors.
    whole: (frame: number) => whole[frame],
  };
}

// Train headings count 256 steps per turn. The cab of a rear car faces backwards.
export function coachShadow(
  length: number,
  heading: number,
  rearCoupled: boolean,
  frontCoupled: boolean,
) {
  const key = `coach/${length}/${heading}/${rearCoupled}/${frontCoupled}`;
  let shadow = cache.get(key);
  if (!shadow) {
    shadow = castShadow(
      coachSolid(length, rearCoupled, frontCoupled),
      (heading * 2 * Math.PI) / 256,
    );
    cache.set(key, shadow);
  }
  return shadow;
}

// Move every edge of a convex outline outwards by the same distance.
function grow(outline: number[][], distance: number) {
  if (!distance) return outline;
  const n = outline.length;
  return outline.map((point, i) => {
    const before = outline[(i + n - 1) % n];
    const after = outline[(i + 1) % n];
    const normal = (p: number[], q: number[]) => {
      const length = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1;
      return [(q[1] - p[1]) / length, (p[0] - q[0]) / length];
    };
    const [ax, ay] = normal(before, point);
    const [bx, by] = normal(point, after);
    // Limit the mitre at the sharp ends of a long shadow.
    const d = Math.max(0.5, 1 + ax * bx + ay * by);
    return [point[0] + ((ax + bx) * distance) / d, point[1] + ((ay + by) * distance) / d];
  });
}

// Baked building and tree shadows darken the ground by 26 % and 22 %, blurred
// over about 0.4 m. Stacked layers reach the same weight through a soft rim.
const rim = 0.8;
const weight = 0.24;
export const shadowMargin = rim;

export function shadowBounds({ outline }: CastShadow) {
  let left = Infinity;
  let top = Infinity;
  let right = -Infinity;
  let bottom = -Infinity;
  for (const [x, y] of outline) {
    left = Math.min(left, x);
    top = Math.min(top, y);
    right = Math.max(right, x);
    bottom = Math.max(bottom, y);
  }
  return {
    left: left - shadowMargin,
    top: top - shadowMargin,
    right: right + shadowMargin,
    bottom: bottom + shadowMargin,
  };
}

function fillLayers(
  ctx: CanvasRenderingContext2D,
  shadow: CastShadow,
  density: number,
  x: number,
  y: number,
) {
  // One layer per two canvas samples keeps the rim smooth in close views.
  const layers = Math.min(8, Math.max(2, Math.ceil((rim * density) / 2))) + 1;
  ctx.fillStyle = "#000";
  ctx.globalAlpha = 1 - (1 - weight) ** (1 / layers);
  for (let layer = 0; layer < layers; layer++) {
    ctx.beginPath();
    for (const [px, py] of grow(shadow.outline, rim * (1 - layer / (layers - 1))))
      ctx.lineTo(x + px * density, y + py * density);
    ctx.closePath();
    ctx.fill();
  }
  ctx.globalAlpha = 1;
}

// Every actor with the same solid and heading copies one raster at the
// densities of the overview sheets. A turning car then repaints with a single
// blit and without building outlines. Closer views fill the layers directly:
// few vehicles are in sight and their rasters would be large.
type Raster = { canvas: HTMLCanvasElement; density: number; left: number; top: number };
const rasters = new Map<number[][], Raster[]>();
export const shadowRasterDensity = 4;
const rasterBudget = 1024 * 1024;
let rasterSamples = 0;

function shadowRaster(shadow: CastShadow, density: number) {
  let list = rasters.get(shadow.outline);
  if (list) for (const raster of list) if (raster.density === density) return raster;
  const bounds = shadowBounds(shadow);
  const left = Math.floor(bounds.left * density);
  const top = Math.floor(bounds.top * density);
  const canvas = document.createElement("canvas");
  canvas.width = Math.ceil(bounds.right * density) - left;
  canvas.height = Math.ceil(bounds.bottom * density) - top;
  const ctx = canvas.getContext("2d");
  if (!ctx) throw new Error("Canvas unavailable");
  fillLayers(ctx, shadow, density, -left, -top);
  const raster = { canvas, density, left, top };
  if (!list) {
    list = [];
    rasters.set(shadow.outline, list);
  }
  list.push(raster);
  rasterSamples += canvas.width * canvas.height;
  // Long trains pass through many headings. Drop the oldest outlines first.
  for (const [outline, old] of rasters) {
    if (rasterSamples <= rasterBudget || old === list) break;
    for (const entry of old) rasterSamples -= entry.canvas.width * entry.canvas.height;
    rasters.delete(outline);
  }
  return raster;
}

// Paint beneath whatever the canvas already shows. `density` is canvas
// samples per native pixel and (x, y) the ground anchor in canvas samples.
export function paintShadow(
  ctx: CanvasRenderingContext2D,
  shadow: CastShadow,
  density: number,
  x: number,
  y: number,
) {
  ctx.save();
  if (shadow.groundClip) {
    ctx.setTransform(density, 0, 0, density, x, y);
    ctx.clip(shadow.groundClip, "evenodd");
  }
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.globalCompositeOperation = "destination-over";
  if (density <= shadowRasterDensity && Number.isInteger(x) && Number.isInteger(y)) {
    const raster = shadowRaster(shadow, density);
    ctx.drawImage(raster.canvas, x + raster.left, y + raster.top);
  } else {
    fillLayers(ctx, shadow, density, x, y);
  }
  ctx.restore();
}
