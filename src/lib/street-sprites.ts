import region from "../data/region.json";

// Native map pixels throughout. The anchors in both sprite books are at ground level.
export type View = { left: number; top: number; right: number; bottom: number };
// Elapsed playing time on the map clock, including time spent outside this view.
export type StreetScene = ((elapsed: number, view: View) => void) & {
  hide?: () => void;
  active?: () => boolean;
};
type Book = {
  cell: number;
  columns: number;
  frame?: { left: number; top: number; width: number; height: number };
  routes: { offset: number; length: number; returnOffset?: number }[];
};

// Keep every ground anchor above flat scenery, also north of the town's origin.
export function groundOrder(y: number) {
  return String(Math.round((y - region.bounds[1]) * 4) + 1);
}

export async function loadSprites(
  manifest: Book,
  positions: string,
  artwork: string,
  signal: AbortSignal,
) {
  const sheet = new Image();
  sheet.src = artwork;
  const [buffer] = await Promise.all([
    fetch(positions, { signal }).then((response) => {
      if (!response.ok) throw new Error(`Missing poses in ${positions}`);
      return response.arrayBuffer();
    }),
    sheet.decode(),
  ]);
  signal.throwIfAborted();
  const lastEntry = Math.max(
    ...manifest.routes.map((route) => (route.returnOffset ?? route.offset) + route.length),
  );
  if (buffer.byteLength !== lastEntry * 6) throw new Error(`Incomplete poses in ${positions}`);
  return { data: new DataView(buffer), sheet, ...manifest };
}

export function streetSprite(
  book: Awaited<ReturnType<typeof loadSprites>> & {
    paintFrame?: (ctx: CanvasRenderingContext2D, frame: number) => void;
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
  }: {
    density?: number;
    positionScale?: number;
    anchorX?: number;
    anchorY?: number;
    glaze?: string;
    viewPadding?: number;
  } = {},
) {
  const { data, sheet, cell, columns } = book;
  const region = book.frame ?? { left: 0, top: 0, width: cell, height: cell };
  const size = cell / density;
  const node = document.createElement("canvas");
  node.className = className;
  node.dataset.route = route;
  node.width = node.height = cell;
  node.style.width = node.style.height = `${size}px`;
  node.setAttribute("aria-hidden", "true");
  const ctx = node.getContext("2d");
  if (!ctx) throw new Error("Canvas unavailable");
  pane.append(node);
  let lastFrame = -1;
  let lastX = Number.NaN,
    lastY = Number.NaN,
    lastAlpha = Number.NaN;
  return (pose: number, alpha: number, view: View, next = pose, mix = 0) => {
    const offset = pose * 6;
    let x = data.getInt16(offset, true),
      y = data.getInt16(offset + 2, true);
    if (mix) {
      x += mix * (data.getInt16(next * 6, true) - x);
      y += mix * (data.getInt16(next * 6 + 2, true) - y);
    }
    x /= positionScale;
    y /= positionScale;
    const hidden =
      x < view.left - viewPadding ||
      x > view.right + viewPadding ||
      y < view.top - viewPadding ||
      y > view.bottom + viewPadding;
    if (node.hidden !== hidden) node.hidden = hidden;
    if (hidden) return;
    if (x !== lastX || y !== lastY) {
      node.style.transform = `translate(${x - anchorX / density}px,${y - anchorY / density}px)`;
      node.style.zIndex = groundOrder(y);
      lastX = x;
      lastY = y;
    }
    if (alpha !== lastAlpha) {
      node.style.opacity = String(alpha);
      lastAlpha = alpha;
    }
    const frame = data.getUint16((mix < 0.5 ? pose : next) * 6 + 4, true);
    if (lastFrame === frame) return;
    lastFrame = frame;
    if (book.paintFrame) {
      book.paintFrame(ctx, frame);
      return;
    }
    ctx.clearRect(0, 0, cell, cell);
    ctx.drawImage(
      sheet,
      (frame % columns) * region.width,
      Math.floor(frame / columns) * region.height,
      region.width,
      region.height,
      region.left,
      region.top,
      region.width,
      region.height,
    );
    if (glaze) {
      ctx.globalCompositeOperation = "source-atop";
      ctx.fillStyle = glaze;
      ctx.fillRect(0, 0, cell, cell);
      ctx.globalCompositeOperation = "source-over";
    }
  };
}
