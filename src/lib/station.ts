import { maskedSprites } from "./masked-sprites";
import { groundOrder, type StreetScene, streetSprite } from "./street-sprites";
import { trains } from "./train-routes";

type Index = {
  step: number;
  cell: number;
  density: number;
  columns: number;
  maskBytes: number[];
  frame: { left: number; top: number; width: number; height: number };
  routes: { offset: number; length: number }[];
  decor: { file: string; left: number; top: number; width: number; height: number }[];
};

async function asset(name: string, signal: AbortSignal) {
  const response = await fetch(`/map/station/${name}`, { signal });
  if (!response.ok) throw new Error(`Missing station asset: ${name}`);
  return response;
}

export async function stationTrains(pane: HTMLElement, signal: AbortSignal): Promise<StreetScene> {
  const sheet = new Image();
  sheet.src = "/map/station/trains.png";
  const [index, raw] = await Promise.all([
    asset("index.json", signal).then((r) => r.json() as Promise<Index>),
    asset("trains.pack", signal).then((r) => {
      if (!r.body) throw new Error("Missing train poses");
      return new Response(r.body.pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();
    }),
    sheet.decode(),
  ]);
  const tracks = await Promise.all(
    index.decor.map(async ({ file, left, top, width, height }) => {
      const img = new Image();
      img.alt = "";
      img.className = "station-track";
      img.src = `/map/station/${file}`;
      img.style.cssText = `left:${left}px;top:${top}px;width:${width}px;height:${height}px`;
      await img.decode();
      return img;
    }),
  );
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
  const variants: { base: number; mask?: Uint8Array }[] = [];
  for (let cursor = 4 + poses; cursor < raw.byteLength; ) {
    const base = header.getUint16(cursor, true);
    const size = header.getUint16(cursor + 2, true);
    cursor += 4;
    if (
      base >= templates.count ||
      (size && size !== index.maskBytes[base]) ||
      cursor + size > raw.byteLength
    )
      throw new Error("Invalid train mask");
    variants.push({ base, mask: size ? bytes.subarray(cursor, cursor + size) : undefined });
    cursor += size;
  }
  const book = {
    ...index,
    data,
    sheet,
    paintFrame(ctx: CanvasRenderingContext2D, i: number) {
      const { base, mask } = variants[i];
      templates.draw(ctx, base, frame.left, frame.top, mask);
    },
  };
  pane.append(...tracks);
  const services = trains.map(({ id, pitch, platformY, cars, position, routeIndex }) => {
    const spacing = (cars - 1) / 2;
    // These disjoint tracks never cross. Order the formations at the common
    // platform cross section, then sort cars within their own train by depth.
    const formation = document.createElement("div");
    formation.style.position = "absolute";
    formation.style.zIndex = groundOrder(platformY);
    pane.append(formation);
    const coaches = Array.from({ length: cars }, (_, j) => ({
      shift: (j - spacing) * pitch,
      offset: index.routes[3 * routeIndex + (j === 0 ? 0 : j === cars - 1 ? 2 : 1)].offset,
      draw: streetSprite(book, formation, "train-car", id, {
        density: index.density,
        positionScale: 4,
        viewPadding: index.cell / (2 * index.density),
      }),
    }));
    return { position, coaches };
  });
  return (elapsed, view) => {
    for (const { position, coaches } of services) {
      const center = position(elapsed);
      for (const { shift, offset, draw } of coaches) {
        const pose = (center + shift) / index.step;
        const whole = Math.floor(pose);
        draw(offset + whole, 1, view, offset + whole + 1, pose - whole);
      }
    }
  };
}
