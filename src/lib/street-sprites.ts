import region from "../data/region.json";
import type { CastShadow } from "./cast-shadow";
import { fetchMapAsset } from "./map-asset";
import { loadMapTexture } from "./map-texture";
import { type DetailModel, modelPainter } from "./model-art";
import { spritePoses } from "./sprite-poses";

// Native map pixels throughout. The anchors in both sprite books are at ground level.
export type View = {
  left: number;
  top: number;
  right: number;
  bottom: number;
  scale?: number;
  density?: number;
  // Keep the original Retina artwork during a zoom out, but use the base
  // sheet for newly exposed actors until the camera settles or reverses.
  deferDetail?: boolean;
  padding?: number;
};
// Current world phase in seconds, independent of when this view was opened.
export type StreetScene = ((elapsed: number, view: View) => void) & {
  hide?: () => void;
  active?: () => boolean;
};
type Book = {
  cell: number;
  columns: number;
  fixed?: boolean;
  frame?: { left: number; top: number; width: number; height: number; motion?: number[] };
  routes: { offset: number; length: number; returnOffset?: number }[];
};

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
    loadMapTexture(artwork, signal),
  ]);
  signal.throwIfAborted();
  if (!manifest.fixed && buffer.byteLength !== lastEntry * 6)
    throw new Error(`Incomplete poses in ${positions}`);
  return { data: new DataView(buffer), sheet, ...manifest };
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
    actorScope?: string;
  } = {},
) {
  const { data, sheet, cell, columns } = book;
  const region = book.frame ?? { left: 0, top: 0, width: cell, height: cell };
  // A fixed sprite's baked crop contains every pose and its foreground mask.
  // Keep the ground anchor when trimming the transparent canvas backing.
  const left = book.fixed ? region.left : 0;
  const top = book.fixed ? region.top : 0;
  const width = book.fixed ? region.width : cell;
  const height = book.fixed ? region.height : cell;
  const node = document.createElement("canvas");
  node.className = className;
  node.dataset.route = route;
  node.dataset.actor = `${actorScope}:${route}`;
  node.width = width;
  node.height = height;
  node.style.width = `${width / density}px`;
  node.style.height = `${height / density}px`;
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
  function draw(pose: number, alpha: number, view: View, next = pose, mix = 0) {
    const [x, y] = fixedPoint ?? spritePoint(data, positionScale, pose, next, mix, anchor);
    const hidden =
      x < view.left - viewPadding ||
      x > view.right + viewPadding ||
      y < view.top - viewPadding ||
      y > view.bottom + viewPadding;
    if (node.hidden !== hidden) node.hidden = hidden;
    if (hidden) {
      detailActive = false;
      detail?.release();
      return;
    }
    if (x !== lastX || y !== lastY) {
      node.style.transform = `translate(${x - (anchorX - left) / density}px,${y - (anchorY - top) / density}px)`;
      node.style.zIndex = groundOrder(y);
      lastX = x;
      lastY = y;
    }
    if (alpha !== lastAlpha) {
      node.style.opacity = String(alpha);
      lastAlpha = alpha;
    }
    const sampled = mix < 0.5 ? pose : next;
    const frame = fixedPoint ? sampled : data.getUint16(sampled * 6 + 4, true);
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
    hide() {
      node.hidden = true;
      detailActive = false;
      detail?.release();
    },
  });
}
