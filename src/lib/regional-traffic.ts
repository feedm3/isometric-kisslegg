import { fetchMapAsset, mapAsset, mapImage } from "./map-asset";
import { containsPoint, tileCoverage } from "./map-footprint";
import { maskedSprites } from "./masked-sprites";
import { modelPainter } from "./model-art";
import { groundOrder, type StreetScene, type View } from "./street-sprites";

type Patch = [string, number, number, number, number];
type RoadIndex = {
  cell: number;
  headings: number;
  kinds: string[];
  step: number;
  positionScale: number;
  patches: Patch[];
};
type Lane = {
  offset: number;
  length: number;
  first: number;
  total: number;
  phase: number;
  run: number;
  kind: string;
  ref: string | null;
  name: string;
};
type Header = { origin: [number, number]; poses: number; routes: Lane[] };

const directory = "road-life";

async function file(name: string, signal: AbortSignal) {
  const response = await fetchMapAsset(`${directory}/${name}`, { signal });
  if (!response.ok) throw new Error(`Missing regional traffic asset: ${name}`);
  return response;
}

// A corridor has one stream of vehicles across every spatial pack. A local
// canvas pool only needs enough slots for the short section in this pack.
export function laneFlow(
  lane: Pick<Lane, "length" | "first" | "total" | "phase" | "kind" | "ref">,
  step: number,
) {
  const end = lane.total - 1;
  const intervalMetres = lane.kind === "truck" ? 280 : 132;
  const count = lane.ref ? Math.max(1, Math.round((end * step) / intervalMetres)) : 1;
  const spacing = end / count;
  const speed = lane.ref ? (lane.kind === "truck" ? 6.4 : 8.3) : 4.1;
  return {
    slots: Math.ceil((lane.length - 1) / spacing),
    position(time: number, slot: number) {
      const along = (time * speed) / step + lane.phase * spacing - lane.first;
      const first = along - Math.floor(along / spacing) * spacing;
      return first + slot * spacing;
    },
    opacity(local: number) {
      const global = lane.first + local;
      return Math.min(1, (Math.min(global, end - global) * step) / 10);
    },
  };
}

async function roadPatch(
  pane: HTMLElement,
  name: string,
  atEdge: boolean,
  index: RoadIndex,
  templates: ReturnType<typeof maskedSprites>,
  signal: AbortSignal,
) {
  const stream = (await file(`${name}.pack`, signal)).body;
  if (!stream) throw new Error("Missing road poses");
  const buffer = await new Response(
    stream.pipeThrough(new DecompressionStream("gzip")),
  ).arrayBuffer();
  signal.throwIfAborted();
  const data = new DataView(buffer);
  const bytes = new Uint8Array(buffer);
  const headerSize = data.getUint32(0, true);
  const header: Header = JSON.parse(new TextDecoder().decode(bytes.subarray(4, 4 + headerSize)));
  const start = 4 + headerSize;
  const variants: { base: number; mask: number }[] = [];
  let cursor = start + header.poses * 6;
  while (cursor < bytes.length) {
    const base = bytes[cursor++];
    variants.push({ base, mask: cursor });
    cursor += templates.maskSize(base);
  }
  if (cursor !== bytes.length) throw new Error("Incomplete vehicle clipping mask");

  const actors = header.routes.flatMap((lane) => {
    const flow = laneFlow(lane, index.step);
    return Array.from({ length: flow.slots }, (_, slot) => {
      const canvas = document.createElement("canvas");
      canvas.width = canvas.height = index.cell;
      canvas.className = "road-vehicle";
      canvas.hidden = true;
      canvas.dataset.kind = lane.kind;
      canvas.dataset.road = lane.name;
      if (lane.ref) canvas.dataset.ref = lane.ref;
      canvas.style.width = canvas.style.height = `${index.cell / 2}px`;
      canvas.setAttribute("aria-hidden", "true");
      pane.append(canvas);
      const paint = modelPainter(
        canvas,
        index.cell,
        2,
        (ctx, frame) => {
          if (frame <= templates.count) {
            templates.draw(ctx, frame - 1, 0, 0);
            return;
          }
          const { base, mask } = variants[frame - 1 - templates.count];
          templates.draw(ctx, base, 0, 0, bytes, mask);
        },
        (frame) => {
          const clipped = frame > templates.count;
          const base = clipped ? variants[frame - 1 - templates.count].base : frame - 1;
          return { path: `vehicle-art/road-${base}.webp`, clipped };
        },
        undefined,
        (ctx, frame) => templates.draw(ctx, variants[frame - 1 - templates.count].base, 0, 0),
      );
      let lastOrder = "";
      let lastOpacity = Number.NaN;
      return (time: number, view: View) => {
        const pose = flow.position(time, slot);
        if (pose >= lane.length - 1) {
          if (!canvas.hidden) canvas.hidden = true;
          return;
        }
        const whole = Math.floor(pose);
        const offset = start + 6 * (lane.offset + whole);
        const next = offset + 6;
        const frac = pose - whole;
        const x0 = data.getInt16(offset, true),
          y0 = data.getInt16(offset + 2, true);
        const x =
          header.origin[0] + (x0 + frac * (data.getInt16(next, true) - x0)) / index.positionScale;
        const y =
          header.origin[1] +
          (y0 + frac * (data.getInt16(next + 2, true) - y0)) / index.positionScale;
        const frame = data.getUint16(frac < 0.5 ? offset + 4 : next + 4, true);
        const hidden =
          !frame ||
          x < view.left ||
          x > view.right ||
          y < view.top ||
          y > view.bottom ||
          (atEdge && !containsPoint(x, y));
        if (canvas.hidden !== hidden) canvas.hidden = hidden;
        if (hidden) {
          paint.release();
          return;
        }
        canvas.style.transform = `translate(${x - index.cell / 4}px,${y - index.cell / 4}px)`;
        const order = groundOrder(y);
        if (order !== lastOrder) {
          canvas.style.zIndex = order;
          lastOrder = order;
        }
        const alpha = flow.opacity(pose);
        if (alpha !== lastOpacity) {
          canvas.style.opacity = String(alpha);
          lastOpacity = alpha;
        }
        paint(frame, view.density ?? 2);
      };
    });
  });
  return (time: number, view: View) => {
    for (const draw of actors) draw(time, view);
  };
}

export async function regionalTraffic(
  pane: HTMLElement,
  signal: AbortSignal,
  refresh: () => void,
  reportFailure: (failed: boolean) => void,
): Promise<StreetScene> {
  const sheet = mapImage();
  sheet.src = mapAsset(`${directory}/vehicles.webp`);
  const [index] = await Promise.all([
    file("index.json", signal).then((response) => response.json() as Promise<RoadIndex>),
    sheet.decode(),
  ]);
  signal.throwIfAborted();
  const templates = maskedSprites(
    sheet,
    16,
    index.cell,
    index.cell,
    index.headings * index.kinds.length,
  );
  const patches = index.patches.flatMap(([name, l, t, r, b]) => {
    const coverage = tileCoverage(l, t, r, b);
    return coverage === "outside" ? [] : [{ name, l, t, r, b, atEdge: coverage === "edge" }];
  });
  const loaded = new Map<
    string,
    { node: HTMLDivElement; abort: AbortController; draw?: StreetScene }
  >();
  const failed = new Set<string>();
  let reportedFailure = false;
  let previous: View | undefined;
  function clear() {
    for (const patch of loaded.values()) {
      patch.abort.abort();
      patch.node.remove();
    }
    loaded.clear();
    failed.clear();
    previous = undefined;
  }
  signal.addEventListener("abort", clear, { once: true });
  function paint(time: number, view: View) {
    if (previous !== view) {
      previous = view;
      const wanted = new Map(
        patches
          .filter(
            ({ l, t, r, b }) =>
              l <= view.right && r >= view.left && t <= view.bottom && b >= view.top,
          )
          .map(({ name, atEdge }) => [name, atEdge]),
      );
      for (const name of failed) if (!wanted.has(name)) failed.delete(name);
      for (const [name, patch] of loaded) {
        if (wanted.has(name)) continue;
        patch.abort.abort();
        patch.node.remove();
        loaded.delete(name);
      }
      for (const [name, atEdge] of wanted) {
        if (loaded.has(name) || failed.has(name)) continue;
        const patch = {
          node: document.createElement("div"),
          abort: new AbortController(),
          draw: undefined as StreetScene | undefined,
        };
        loaded.set(name, patch);
        pane.append(patch.node);
        roadPatch(patch.node, name, atEdge, index, templates, patch.abort.signal)
          .then((draw) => {
            if (patch.abort.signal.aborted) return;
            patch.draw = draw;
            if (reportedFailure && failed.size === 0) {
              reportedFailure = false;
              reportFailure(false);
            }
            refresh();
          })
          .catch(() => {
            if (patch.abort.signal.aborted) return;
            failed.add(name);
            patch.node.remove();
            loaded.delete(name);
            if (!reportedFailure) {
              reportedFailure = true;
              reportFailure(true);
            }
          });
      }
    }
    for (const patch of loaded.values()) patch.draw?.(time, view);
  }
  return Object.assign(paint, {
    hide: clear,
    active: () => Array.from(loaded.values()).some((patch) => patch.draw),
  });
}
