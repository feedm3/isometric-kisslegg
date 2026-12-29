import type * as L from "leaflet";
import atlas from "../data/atlas.json";
import region from "../data/region.json";
import type { CastShadow } from "./cast-shadow";
import { fetchMapAsset } from "./map-asset";
import type { MapClock } from "./map-clock";
import { loadMapTexture } from "./map-texture";
import type { AtlasTiles } from "./map-tiles";
import { type DetailModel, modelPainter } from "./model-art";
import { figureZoom, objectZoom, visibility } from "./scene-visibility";
import { spritePoses } from "./sprite-poses";

// Native map pixels throughout. The anchors in both sprite books are at ground level.
export type View = {
  left: number;
  top: number;
  right: number;
  bottom: number;
  scale?: number;
  // The scale a running zoom ends at. `scale` is the closer of its two ends.
  targetScale?: number;
  density?: number;
  // Live zoom or a short gap between consecutive gesture steps.
  zooming?: boolean;
  // Keep the original Retina artwork during a zoom out, but use the base
  // sheet for newly exposed actors until the camera settles or reverses.
  deferDetail?: boolean;
  padding?: number;
};
// Current world phase in seconds, independent of when this view was opened.
export type StreetScene = ((elapsed: number, view: View) => void) & {
  // Self-contained scenery can be recreated from immutable local assets.
  unloadable?: boolean;
  hide?: () => void;
  active?: () => boolean;
  tap?: (x: number, y: number, clock: MapClock, view: View, tiles: AtlasTiles) => boolean;
};
type Book = {
  cell: number;
  columns: number;
  fixed?: boolean;
  frame?: {
    left: number;
    top: number;
    width: number;
    height: number;
    motion?: number[];
    order?: number[];
  };
  routes: { offset: number; length: number; returnOffset?: number }[];
};

// Project the shared view before dispatching individual scenes. Keeping this
// entry point on the common sprite module also lets the static build ship
// one painter instead of embedding it in each lazy scene bundle.
export function spriteViewport(
  map: L.Map,
  center: L.LatLng,
  zoom: number,
  startingDensity: number,
): View {
  const scale = 2 ** (zoom - atlas.nativeZoom);
  const density = scale * window.devicePixelRatio;
  const at = map.project(center, atlas.nativeZoom);
  const half = map.getSize().divideBy(2 * scale);
  const margin = 32 / scale + 16;
  return {
    density: Math.max(startingDensity, density),
    deferDetail: density < startingDensity,
    padding: margin,
    left: at.x - half.x - margin,
    top: at.y - half.y - margin,
    right: at.x + half.x + margin,
    bottom: at.y + half.y + margin,
  };
}

// Keep every ground anchor above flat scenery, also north of the town's origin.
export function groundOrder(y: number) {
  return String(Math.round((y - region.bounds[1]) * 4) + 1);
}

// Camera and artwork must interpolate the same signed ground coordinates.
export function spritePoint(
  data: DataView,
  positionScale: number,
  pose: number,
  next: number,
  mix: number,
  point = [0, 0],
) {
  for (let axis = 0; axis < 2; axis++) {
    const start = data.getInt16(pose * 6 + axis * 2, true);
    const end = mix ? data.getInt16(next * 6 + axis * 2, true) : start;
    point[axis] = (start + mix * (end - start)) / positionScale;
  }
  return point;
}

// Copy one frame of a sprite sheet to its place in the cell.
export function copySheetFrame(
  target: CanvasRenderingContext2D,
  {
    sheet,
    cell,
    columns,
    frame: crop,
  }: Pick<Book, "cell" | "columns" | "frame"> & {
    sheet: CanvasImageSource;
  },
  frame: number,
  left = 0,
  top = 0,
) {
  const region = crop ?? { left: 0, top: 0, width: cell, height: cell };
  target.drawImage(
    sheet,
    (frame % columns) * region.width,
    Math.floor(frame / columns) * region.height,
    region.width,
    region.height,
    region.left - left,
    region.top - top,
    region.width,
    region.height,
  );
}

export async function loadSprites(
  manifest: Book,
  positions: string,
  artwork: string,
  signal: AbortSignal,
) {
  const lastEntry = Math.max(
    ...manifest.routes.map((route) => (route.returnOffset ?? route.offset) + route.length),
  );
  const [buffer, sheet] = await Promise.all([
    manifest.fixed ? new ArrayBuffer(0) : fetchMapAsset(positions, { signal }).then(spritePoses),
    // A base sheet blocks the first pose. Give it the same priority as
    // the positions, even on browsers that decode it with a detached image.
    loadMapTexture(artwork, signal, "high"),
  ]);
  signal.throwIfAborted();
  if (!manifest.fixed && buffer.byteLength !== lastEntry * 6)
    throw new Error(`Incomplete poses in ${positions}`);
  return { data: new DataView(buffer), sheet, ...manifest };
}

let scratch: CanvasRenderingContext2D | null | undefined;

// The painted size of a frame in sheet pixels. Cells are mostly transparent.
function paintedExtent(
  book: Pick<Book, "cell" | "columns" | "frame"> & { sheet: CanvasImageSource },
  frame: number,
) {
  const { cell } = book;
  scratch ??= document.createElement("canvas").getContext("2d", { willReadFrequently: true });
  if (!scratch) return 0;
  if (scratch.canvas.width !== cell || scratch.canvas.height !== cell)
    scratch.canvas.width = scratch.canvas.height = cell;
  else scratch.clearRect(0, 0, cell, cell);
  copySheetFrame(scratch, book, frame);
  const { data } = scratch.getImageData(0, 0, cell, cell);
  let left = cell,
    top = cell,
    right = -1,
    bottom = -1;
  for (let i = 3, pixel = 0; i < data.length; i += 4, pixel++) {
    if (data[i] < 128) continue;
    const x = pixel % cell,
      y = Math.floor(pixel / cell);
    left = Math.min(left, x);
    right = Math.max(right, x);
    top = Math.min(top, y);
    bottom = Math.max(bottom, y);
  }
  return Math.max(right - left, bottom - top) + 1;
}

export function streetSprite(
  book: Awaited<ReturnType<typeof loadSprites>> & {
    paintFrame?: (ctx: CanvasRenderingContext2D, frame: number) => void;
    model?: (frame: number, pose: number) => DetailModel | undefined;
    needsDetail?: (frame: number, x: number, y: number, view: View) => boolean;
    cleanFrame?: (ctx: CanvasRenderingContext2D, frame: number) => void;
    shadow?: (frame: number, pose: number) => CastShadow | undefined;
    // Paints a clipped vehicle together with its shadow and returns true.
    castFrame?: (ctx: CanvasRenderingContext2D, frame: number) => boolean;
  },
  pane: HTMLElement,
  className: string,
  route: string,
  {
    density = 1,
    positionScale = 1,
    anchorX = book.cell / 2,
    anchorY = book.cell / 2,
    glaze,
    viewPadding = 0,
    activity,
    fixedPoint,
    poses,
    actorScope = className,
  }: {
    density?: number;
    positionScale?: number;
    anchorX?: number;
    anchorY?: number;
    glaze?: string;
    viewPadding?: number;
    activity?: { id: string; title: string };
    fixedPoint?: number[];
    // The poses of this route. With them a wide view drops the sprite once it
    // is too small to make out.
    poses?: { offset: number; length: number };
    actorScope?: string;
  } = {},
) {
  const { data, sheet, cell, columns } = book;
  const region = book.frame ?? { left: 0, top: 0, width: cell, height: cell };
  // Plain sheets already bound every pose, including moving actors. Keep
  // their ground anchor, but don't clear, upload or retain transparent margins.
  // Model and mask painters still address the entire cell.
  const cropped = !book.model && !book.paintFrame && !book.castFrame;
  const left = cropped ? region.left : 0;
  const top = cropped ? region.top : 0;
  const width = cropped ? region.width : cell;
  const height = cropped ? region.height : cell;
  const node = document.createElement("canvas");
  node.className = className;
  node.dataset.route = route;
  node.dataset.actor = `${actorScope}:${route}`;
  node.width = width;
  node.height = height;
  node.style.width = `${(book.fixed ? width : cell) / density}px`;
  node.style.height = `${(book.fixed ? height : cell) / density}px`;
  if (!book.fixed && (width < cell || height < cell)) {
    // Preserve the full CSS box around the moving actor for focus and follow.
    node.style.padding = [top, cell - left - width, cell - top - height, left]
      .map((margin) => `${margin / density}px`)
      .join(" ");
  }
  const offsetX = (anchorX - (book.fixed ? left : 0)) / density;
  const offsetY = (anchorY - (book.fixed ? top : 0)) / density;
  if (activity) {
    node.dataset.mapActivity = activity.id;
    node.setAttribute("role", "button");
    node.setAttribute("aria-label", activity.title);
    node.title = activity.title;
    node.tabIndex = 0;
  } else {
    node.setAttribute("aria-hidden", "true");
  }
  const context = node.getContext("2d");
  if (!context) throw new Error("Canvas unavailable");
  const ctx = context;
  // A motion sheet can already contain visible scenery while the rest
  // of the scene loads. Keep it off the map until the first placement.
  node.hidden = true;
  pane.append(node);
  // Fixed miniatures may share a background above the moving crop grid.
  const motion = book.fixed && book.frame?.motion;
  if (motion) ctx.drawImage(sheet, 0, 0, width, height, 0, 0, width, height);
  function paintBase(target: CanvasRenderingContext2D, frame: number) {
    if (book.castFrame?.(target, frame)) return true;
    if (book.paintFrame) {
      book.paintFrame(target, frame);
      return;
    }
    if (motion) {
      const [x, y, w, h] = motion;
      target.clearRect(x, y, w, h);
      target.drawImage(
        sheet,
        (frame % columns) * w,
        height + Math.floor(frame / columns) * h,
        w,
        h,
        x,
        y,
        w,
        h,
      );
      return;
    }
    target.clearRect(0, 0, width, height);
    copySheetFrame(target, book, frame, left, top);
  }
  const detail =
    book.model &&
    modelPainter(node, cell, density, paintBase, book.model, glaze, book.cleanFrame, book.shadow);
  let lastFrame = -1;
  let detailActive = false;
  let lastX = Number.NaN,
    lastY = Number.NaN,
    lastAlpha = Number.NaN;
  const anchor = [0, 0];
  // A fixed scene can hold the same pose for several samples. Its clock
  // still addresses the full cycle, including holds across the loop seam.
  const order = book.frame?.order;
  const frameAt = (pose: number) =>
    fixedPoint ? (order?.[pose] ?? pose) : data.getUint16(pose * 6 + 4, true);
  let limit: number | undefined;
  function widestZoom() {
    if (limit !== undefined || !poses) return limit ?? -Infinity;
    let extent = book.fixed ? Math.max(width, height) : 0;
    // Trees hide parts of a walk. The largest of a few poses is the whole figure.
    // A driver spends most of the trip unseen in the car, so look closer then.
    for (const samples of [5, 40]) {
      if (extent) break;
      for (let i = 0; i < samples; i++) {
        const pose = poses.offset + Math.floor(((i + 0.5) / samples) * poses.length);
        extent = Math.max(extent, paintedExtent(book, frameAt(pose)));
      }
    }
    limit = extent ? objectZoom(extent / density) : figureZoom;
    return limit;
  }
  let sizedView: View | undefined;
  let sizeAlpha = 1;
  let tooSmall = false;
  function sizeVisibility(scale: number) {
    const zoom = atlas.nativeZoom + Math.log2(scale);
    return zoom < figureZoom ? visibility(zoom, widestZoom()) : 1;
  }
  function draw(pose: number, alpha: number, view: View, next = pose, mix = 0) {
    if (sizedView !== view) {
      sizedView = view;
      const scale = view.scale ?? 1;
      // Zooming out fades a sprite on the way and removes it on arrival.
      tooSmall = !sizeVisibility(scale);
      sizeAlpha = sizeVisibility(view.targetScale ?? scale);
    }
    alpha *= sizeAlpha;
    const [x, y] = fixedPoint ?? spritePoint(data, positionScale, pose, next, mix, anchor);
    const hidden =
      tooSmall ||
      x < view.left - viewPadding ||
      x > view.right + viewPadding ||
      y < view.top - viewPadding ||
      y > view.bottom + viewPadding;
    if (hidden) {
      if (!node.hidden) node.hidden = true;
      detailActive = false;
      detail?.release();
      return;
    }
    if (x !== lastX || y !== lastY) {
      node.style.transform = `translate(${x - offsetX}px,${y - offsetY}px)`;
      node.style.zIndex = groundOrder(y);
      lastX = x;
      lastY = y;
    }
    if (alpha !== lastAlpha) {
      node.style.opacity = String(alpha);
      lastAlpha = alpha;
    }
    if (node.hidden) node.hidden = false;
    const sampled = mix < 0.5 ? pose : next;
    const frame = frameAt(sampled);
    if (detail) {
      if (!view.deferDetail) detailActive = book.needsDetail?.(frame, x, y, view) ?? true;
      detail(frame, detailActive ? (view.density ?? density) : density, sampled);
      return;
    }
    if (lastFrame === frame) return;
    lastFrame = frame;
    paintBase(ctx, frame);
    if (glaze) {
      ctx.globalCompositeOperation = "source-atop";
      ctx.fillStyle = glaze;
      ctx.fillRect(0, 0, cell, cell);
      ctx.globalCompositeOperation = "source-over";
    }
  }
  return Object.assign(draw, {
    canvas: node,
    widestZoom,
    hide() {
      if (!node.hidden) node.hidden = true;
      detailActive = false;
      detail?.release();
    },
  });
}
