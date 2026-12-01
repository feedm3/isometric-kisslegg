import { maskedSprites } from "./masked-sprites";
import { groundOrder, type StreetScene, streetSprite } from "./street-sprites";
import { trainService } from "./train-service";

type Formation = "ice" | "bodo" | "arverio";
type Index = {
  step: number;
  cell: number;
  density: number;
  columns: number;
  maskBytes: number[];
  frame: { left: number; top: number; width: number; height: number };
  routes: { offset: number; length: number }[];
  services: { id: Formation; stop: number; pitch: number; platformY: number }[];
  decor: { file: string; left: number; top: number; width: number; height: number }[];
};

const timetable = {
  ice: { cars: 4, speed: 11, dwell: 12, phase: 1 },
  bodo: { cars: 2, speed: 10, dwell: 10, phase: -9 },
  arverio: { cars: 3, speed: 9, dwell: 14, phase: -8 },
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
  const data = new DataView(raw, 4, poses);
  const frame = index.frame;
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
  const services = index.services.map(({ id, stop, pitch, platformY }, i) => {
    const { cars, speed, dwell, phase } = timetable[id];
    const spacing = (cars - 1) / 2;
    // These disjoint tracks never cross. Order the formations at the common
    // platform cross section, then sort cars within their own train by depth.
    const formation = document.createElement("div");
    formation.style.position = "absolute";
    formation.style.zIndex = groundOrder(platformY);
    pane.append(formation);
    const length = (index.routes[3 * i].length - 1) * index.step;
    const margin = (spacing + 0.5) * pitch;
    const position = trainService(margin, stop, length - margin, speed, dwell, phase);
    const coaches = Array.from({ length: cars }, (_, j) => ({
      shift: (j - spacing) * pitch,
      offset: index.routes[3 * i + (j === 0 ? 0 : j === cars - 1 ? 2 : 1)].offset,
      draw: streetSprite(book, formation, "train-car", id, {
        density: index.density,
        positionScale: 4,
        viewPadding: index.cell / (2 * index.density),
      }),
    }));
    return { position, coaches };
  });
  let elapsed = 0;
  return (dt, view) => {
    elapsed += dt;
    for (const { position, coaches } of services) {
      const { center, opacity } = position(elapsed);
      for (const { shift, offset, draw } of coaches) {
        const pose = (center + shift) / index.step;
        const whole = Math.floor(pose);
        draw(offset + whole, opacity, view, offset + whole + 1, pose - whole);
      }
    }
  };
}
