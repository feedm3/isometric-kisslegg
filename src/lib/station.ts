import { bindActor } from "./map-actor";
import { fetchMapAsset, mapAsset, mapImage } from "./map-asset";
import { maskedSprites } from "./masked-sprites";
import { restorePoseBytes } from "./sprite-poses";
import { groundOrder, type StreetScene, streetSprite, type View } from "./street-sprites";
import { trains } from "./train-routes";

type Index = {
  step: number;
  cell: number;
  density: number;
  columns: number;
  maskBytes: number[];
  models: string[];
  platformModels?: Record<string, string>;
  frame: { left: number; top: number; width: number; height: number };
  routes: { offset: number; length: number }[];
  decor: {
    density: number;
    file: string;
    left: number;
    top: number;
    width: number;
    height: number;
  }[];
};

async function asset(name: string, signal: AbortSignal) {
  const response = await fetchMapAsset(`station/${name}`, { signal });
  if (!response.ok) throw new Error(`Missing station asset: ${name}`);
  return response;
}

export async function stationTrains(pane: HTMLElement, signal: AbortSignal): Promise<StreetScene> {
  const sheet = mapImage();
  sheet.src = mapAsset("station/trains.webp");
  const [index, raw] = await Promise.all([
    asset("index.json", signal).then((r) => r.json() as Promise<Index>),
    asset("trains.pack", signal).then((r) => {
      if (!r.body) throw new Error("Missing train poses");
      return new Response(r.body.pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();
    }),
    sheet.decode(),
  ]);
  signal.throwIfAborted();
  const header = new DataView(raw);
  const bytes = new Uint8Array(raw);
  const poses = header.getUint32(0, true);
  const last = index.routes.at(-1);
  if (!last || poses !== 6 * (last.offset + last.length)) throw new Error("Incomplete train route");
  if (
    index.routes.length !== trains.length * 3 ||
    trains.some(({ length, routeIndex }) =>
      index.routes
        .slice(routeIndex * 3, routeIndex * 3 + 3)
        .some((route) => (route.length - 1) * index.step !== length),
    )
  )
    throw new Error("Train timetable and poses belong to different exports");
  const data = new DataView(raw, 4, poses);
  restorePoseBytes(bytes.subarray(4, 4 + poses));
  const frame = index.frame;
  if (
    sheet.naturalWidth !== index.columns * frame.width ||
    sheet.naturalHeight !== Math.ceil(index.maskBytes.length / index.columns) * frame.height
  )
    throw new Error("Train sheet and manifest belong to different exports");
  const templates = maskedSprites(
    sheet,
    index.columns,
    frame.width,
    frame.height,
    index.maskBytes.length,
  );
  const variants: { base: number; mask?: Uint8Array; column: number; stride: number }[] = [];
  let cursor = 4 + poses;
  for (const [base, size] of index.maskBytes.entries()) {
    const count = header.getUint16(cursor, true);
    cursor += 2;
    variants.push({ base, column: 0, stride: 1 });
    const length = count * size;
    if (cursor + length > raw.byteLength) throw new Error("Incomplete train masks");
    const mask = bytes.subarray(cursor, cursor + length);
    for (let column = 0; column < count; column++)
      variants.push({ base, mask, column, stride: count });
    cursor += length;
  }
  if (cursor !== raw.byteLength) throw new Error("Unexpected train mask data");
  const book = {
    ...index,
    data,
    sheet,
    cleanFrame(ctx: CanvasRenderingContext2D, i: number) {
      templates.draw(ctx, variants[i].base, frame.left, frame.top);
    },
    model(i: number, pose: number) {
      const stopped = index.platformModels?.[pose];
      if (stopped) return { path: `station/${stopped}` };
      const { base, mask } = variants[i];
      return { path: `vehicle-art/${index.models[base]}.webp`, clipped: !!mask };
    },
    paintFrame(ctx: CanvasRenderingContext2D, i: number) {
      const { base, mask, column, stride } = variants[i];
      templates.draw(ctx, base, frame.left, frame.top, mask, column, stride);
    },
  };
  const tracks = new Map<string, HTMLImageElement>();
  let previous: View | undefined;
  function showTracks(view: View) {
    if (previous === view) return;
    previous = view;
    const density = (view.density ?? 2) > 2 ? 16 : 2;
    const wanted = new Set<string>();
    for (const { file, density: level, left, top, width, height } of index.decor) {
      if (
        level !== density ||
        left > view.right ||
        left + width < view.left ||
        top > view.bottom ||
        top + height < view.top
      )
        continue;
      wanted.add(file);
      if (tracks.has(file)) continue;
      const img = mapImage();
      img.alt = "";
      img.className = "station-track";
      img.decoding = "async";
      img.src = mapAsset(`station/${file}`);
      img.style.cssText = `left:${left}px;top:${top}px;width:${width}px;height:${height}px`;
      tracks.set(file, img);
      pane.prepend(img);
    }
    for (const [file, img] of tracks)
      if (!wanted.has(file)) {
        img.remove();
        tracks.delete(file);
      }
  }
  const services = trains.map(
    ({ id, actor, pitch, platformY, cars, position, routeIndex, length }) => {
      const spacing = (cars - 1) / 2;
      // These disjoint tracks never cross. Order the formations at the common
      // platform cross section, then sort cars within their own train by depth.
      const formation = document.createElement("div");
      formation.style.position = "absolute";
      formation.style.zIndex = groundOrder(platformY);
      pane.append(formation);
      const coaches = Array.from({ length: cars }, (_, j) => {
        const draw = streetSprite(book, formation, "train-car", id, {
          density: index.density,
          positionScale: 4,
          viewPadding: index.cell / (2 * index.density),
        });
        bindActor(draw.canvas, actor);
        return {
          shift: (j - spacing) * pitch,
          offset: index.routes[3 * routeIndex + (j === 0 ? 0 : j === cars - 1 ? 2 : 1)].offset,
          draw,
        };
      });
      return { position, coaches, length };
    },
  );
  const paint: StreetScene = (elapsed, view) => {
    showTracks(view);
    for (const { position, coaches, length } of services) {
      const center = position(elapsed);
      for (const { shift, offset, draw } of coaches) {
        const distance = center + shift;
        if (distance < 0 || distance > length) {
          draw.hide();
          continue;
        }
        const pose = distance / index.step;
        const whole = Math.floor(pose);
        draw(
          offset + whole,
          1,
          view,
          offset + Math.min(whole + 1, length / index.step),
          pose - whole,
        );
      }
    }
  };
  paint.hide = () => {
    previous = undefined;
    for (const track of tracks.values()) track.remove();
    tracks.clear();
    for (const { coaches } of services) for (const coach of coaches) coach.draw.hide();
  };
  return paint;
}
