import { type CastShadow, coachShadow, shadowBounds } from "./cast-shadow";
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
  platformGround?: Record<string, string>;
  frame: { left: number; top: number; width: number; height: number };
  routes: { offset: number; length: number }[];
  decor: {
    density: number;
    file: string;
    middle?: string;
    left: number;
    top: number;
    width: number;
    height: number;
  }[];
};

// Keep previews throughout the scene buffer. Full resolution only needs
// the 32 CSS pixels of lead-in beyond the viewport, even at maximum zoom.
function nearScreen(view: View, left: number, top: number, right: number, bottom: number) {
  const inset = Math.min(16, view.padding ?? 0);
  return (
    left <= view.right - inset &&
    right >= view.left + inset &&
    top <= view.bottom - inset &&
    bottom >= view.top + inset
  );
}

async function asset(name: string, signal: AbortSignal) {
  const response = await fetchMapAsset(`station/${name}`, { signal });
  if (!response.ok) throw new Error(`Missing station asset: ${name}`);
  return response;
}

export type StationHandoff = {
  preview?: (ctx: CanvasRenderingContext2D, route: number, distance: number) => void;
  refreshRailway?: () => void;
};

// A heading stores its number of cuts and the heading that owns the matrix.
// Only the owner writes the bytes, one row across all cuts at a time.
export function stationVariants(bytes: Uint8Array, sizes: number[]) {
  const header = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const matrices: Uint8Array[] = [];
  const variants: { base: number; mask?: Uint8Array; column: number; stride: number }[] = [];
  let cursor = 0;
  for (const [base, size] of sizes.entries()) {
    if (cursor + 4 > bytes.length) throw new Error("Missing train mask header");
    const count = header.getUint16(cursor, true);
    const owner = header.getUint16(cursor + 2, true);
    cursor += 4;
    if (!Number.isSafeInteger(size) || size <= 0 || variants.length + count > 65535)
      throw new Error("Invalid train mask dimensions");
    const length = count * size;
    if (owner === base) {
      if (cursor + length > bytes.length) throw new Error("Incomplete train masks");
      matrices[base] = bytes.subarray(cursor, cursor + length);
      cursor += length;
    }
    const mask = matrices[owner];
    if (!mask || sizes[owner] !== size || mask.length !== length)
      throw new Error("Invalid train mask reference");
    // Sharing cuts never changes which carriage or shadow is painted.
    variants.push({ base, column: 0, stride: 1 });
    for (let column = 0; column < count; column++)
      variants.push({ base, mask, column, stride: count });
  }
  if (cursor !== bytes.length) throw new Error("Unexpected train mask data");
  return variants;
}

export async function stationTrains(
  pane: HTMLElement,
  signal: AbortSignal,
  handoff: StationHandoff,
): Promise<StreetScene> {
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
  const variants = stationVariants(bytes.subarray(4 + poses), index.maskBytes);
  // Model names read "ice-1-126": formation, cab car or coach, heading.
  const shadows = index.models.map((name): [CastShadow, CastShadow] | undefined => {
    const [kind, cab, heading] = name.split("-");
    const coaches = trains.find((train) => train.id === kind)?.coaches;
    if (!coaches) return undefined;
    const { length } = coaches[cab === "1" ? 0 : 1];
    const cast = coachShadow(length, Number(heading), true, cab !== "1");
    return [cast, { ...cast, clipped: true }];
  });
  const platformShadows = new Map<number, CastShadow>();
  // The cast includes the footprint of this heading. Allow for the nose,
  // antialiasing and the full height of the roof above the ground anchor.
  const bounds = shadows.map((pair) => pair && shadowBounds(pair[0]));
  const roof = (index.cell / 2 - frame.top) / index.density;
  const book = {
    ...index,
    data,
    sheet,
    needsDetail(i: number, x: number, y: number, view: View) {
      const box = bounds[variants[i].base];
      return (
        !box || nearScreen(view, x + box.left - 2, y - roof, x + box.right + 2, y + box.bottom + 2)
      );
    },
    shadow(i: number, pose: number) {
      const { base, mask } = variants[i];
      const cast = shadows[base]?.[mask ? 1 : 0];
      // Dwell models already have the fine roof cut in their artwork.
      // Clip only their shadow, leaving the shared moving heading intact.
      const ground = index.platformGround?.[pose];
      if (!cast || ground === undefined) return cast;
      let stopped = platformShadows.get(pose);
      if (!stopped) {
        stopped = { ...cast, groundClip: new Path2D(ground) };
        platformShadows.set(pose, stopped);
      }
      return stopped;
    },
    cleanFrame(ctx: CanvasRenderingContext2D, i: number) {
      templates.draw(ctx, variants[i].base, frame.left, frame.top);
    },
    model(i: number, pose: number) {
      const stopped = index.platformModels?.[pose];
      if (stopped) return { path: `station/${stopped}`, trimBelowShadow: true };
      const { base, mask, column, stride } = variants[i];
      return {
        path: `vehicle-art/${index.models[base]}.webp`,
        clipped: mask && { bytes: mask, column, stride },
        trimBelowShadow: true,
      };
    },
    paintFrame(ctx: CanvasRenderingContext2D, i: number) {
      const { base, mask, column, stride } = variants[i];
      templates.draw(ctx, base, frame.left, frame.top, mask, column, stride);
    },
  };
  const tracks = new Map<string, HTMLImageElement>();
  const decoded = new WeakSet<HTMLImageElement>();
  const failed = new Set<string>();
  let previous: View | undefined;
  let visibleTier: number | undefined;
  let targetTier = 2;
  // The wide base strips have different crops and masks. Swap the whole
  // visible set after decoding so translucent edges never disappear or double up.
  function revealTracks() {
    if (visibleTier === targetTier) return;
    for (const tile of index.decor) {
      const image = tracks.get(tile.file);
      if (tile.density === targetTier && image && !decoded.has(image)) return;
    }
    visibleTier = targetTier;
    for (const tile of index.decor) {
      const image = tracks.get(tile.file);
      if (!image) continue;
      if (tile.density === visibleTier) image.hidden = false;
      else {
        image.remove();
        tracks.delete(tile.file);
      }
    }
  }
  function showTracks(view: View) {
    if (previous === view) return;
    previous = view;
    const density = view.density ?? 2;
    const inView = ({ left, top, width, height }: Index["decor"][number]) =>
      left <= view.right &&
      left + width >= view.left &&
      top <= view.bottom &&
      top + height >= view.top;
    // Fingers can hover on either side of 2× for successive frames.
    const baseLimit = visibleTier === undefined ? 2 : targetTier === 2 ? 2.125 : 1.875;
    targetTier = density > baseLimit ? 16 : 2;
    // If neither the preferred strip nor its sibling loads, use the other
    // set of crops until the camera moves beyond the missing artwork.
    const unavailable = ({ file, middle }: Index["decor"][number]) =>
      failed.has(file) && (!middle || failed.has(middle));
    if (
      failed.size &&
      index.decor.some((tile) => tile.density === targetTier && unavailable(tile) && inView(tile))
    ) {
      targetTier = targetTier === 2 ? 16 : 2;
    }
    visibleTier ??= targetTier;
    for (const tile of index.decor) {
      const { file, middle, density: tier, left, top, width, height } = tile;
      let img = tracks.get(file);
      if (!inView(tile) || (tier !== targetTier && tier !== visibleTier) || unavailable(tile)) {
        img?.remove();
        tracks.delete(file);
        continue;
      }
      if (tier !== targetTier) continue;
      // The middle and close images have identical map bounds. A little
      // hysteresis prevents repeated 16× decodes as fingers hover around 4×.
      const lastSource = img?.dataset.source;
      const middleLimit = lastSource ? (lastSource === file ? 3.75 : 4.25) : 4;
      const useMiddle =
        density <= middleLimit ||
        (view.deferDetail
          ? lastSource !== file
          : !nearScreen(view, left, top, left + width, top + height));
      const source =
        middle && !failed.has(middle) && (useMiddle || failed.has(file)) ? middle : file;
      if (lastSource === source) continue;
      if (!img) {
        img = mapImage();
        img.alt = "";
        img.className = "station-track";
        img.decoding = "async";
        img.style.cssText = `left:${left}px;top:${top}px;width:${width}px;height:${height}px`;
        tracks.set(file, img);
        pane.prepend(img);
      }
      img.hidden = tier !== visibleTier;
      img.dataset.source = source;
      decoded.delete(img);
      const current = img;
      const stillCurrent = () => tracks.get(file) === current && current.onerror === onFailure;
      const onFailure = () => {
        if (!stillCurrent() || failed.has(source) || !previous) return;
        failed.add(source);
        const view = previous;
        previous = undefined;
        showTracks(view);
      };
      img.onerror = onFailure;
      img.src = mapAsset(`station/${source}`);
      if (img.hidden) {
        void img.decode().then(() => {
          if (!stillCurrent()) return;
          decoded.add(current);
          revealTracks();
        }, onFailure);
      }
    }
    revealTracks();
  }
  const services = trains.map(
    ({ id, actor, coaches: vehicles, platformY, position, stationRoute, length }) => {
      // These disjoint tracks never cross. Order the formations at the common
      // platform cross section, then sort cars within their own train by depth.
      const formation = document.createElement("div");
      formation.style.position = "absolute";
      formation.style.zIndex = groundOrder(platformY);
      pane.append(formation);
      const coaches = vehicles.map(({ shift }, j) => {
        const draw = streetSprite(book, formation, "train-car", id, {
          density: index.density,
          positionScale: 4,
          viewPadding: index.cell / (2 * index.density),
        });
        bindActor(draw.canvas, actor);
        return {
          shift,
          offset: index.routes[stationRoute(j)].offset,
          draw,
        };
      });
      return { position, coaches, length };
    },
  );
  // Wide views can reuse the loaded coach sheet until their smaller heading
  // arrives. Use the clean frame, since the base map has no platform cutouts.
  function preview(ctx: CanvasRenderingContext2D, route: number, distance: number) {
    const canvas = ctx.canvas;
    if (canvas.width !== index.cell || canvas.height !== index.cell) {
      canvas.width = canvas.height = index.cell;
      canvas.style.width = canvas.style.height = `${index.cell / index.density}px`;
    }
    const pose = index.routes[route].offset + Math.round(distance / index.step);
    book.cleanFrame(ctx, data.getUint16(pose * 6 + 4, true));
  }
  let lastTime = -1;
  let coachDensity = 0;
  const paint: StreetScene = (elapsed, view) => {
    showTracks(view);
    // Keep track selection independent. Paused trains can keep sharper
    // cached frames while moving trains use a smaller backing store.
    const target = view.density ?? 1;
    const previewDensity = Math.min(8, target);
    if (!view.zooming) coachDensity = target;
    else if (elapsed !== lastTime || coachDensity < previewDensity) coachDensity = previewDensity;
    lastTime = elapsed;
    const coachView = coachDensity === target ? view : { ...view, density: coachDensity };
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
          coachView,
          offset + Math.min(whole + 1, length / index.step),
          pose - whole,
        );
      }
    }
    if (handoff.preview !== preview) {
      handoff.preview = preview;
      // Retire the regional preview in the same frame, even when paused.
      handoff.refreshRailway?.();
    }
  };
  paint.hide = () => {
    lastTime = -1;
    previous = undefined;
    visibleTier = undefined;
    for (const track of tracks.values()) track.remove();
    tracks.clear();
    failed.clear();
    for (const { coaches } of services) for (const coach of coaches) coach.draw.hide();
  };
  return paint;
}
