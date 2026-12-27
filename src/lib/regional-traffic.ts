import atlas from "../data/atlas.json";
import { clippedShadow, solids, vehicleShadow } from "./cast-shadow";
import { bindActor } from "./map-actor";
import { fetchMapAsset, mapAsset, mapImage } from "./map-asset";
import { WORLD_LOOP_SECONDS } from "./map-clock";
import { containsPoint, tileCoverage } from "./map-footprint";
import { maskedSprites } from "./masked-sprites";
import { modelPainter } from "./model-art";
import { decodeRoadSchedules, type RoadSchedules } from "./road-schedules";
import { shadowedSprites } from "./shadowed-sprites";
import { restoreRoadPoses } from "./sprite-poses";
import { groundOrder, type StreetScene, type View } from "./street-sprites";
import { streetView } from "./street-view";
import { type RoadLookup, roadCamera, roadPatchPosition, roadPosition } from "./traffic";

type Patch = [string, number, number, number, number];
type RoadIndex = {
  poseColumns?: boolean;
  period: number;
  schedule: string;
  cell: number;
  headings: number;
  kinds: string[];
  maskBytes: number[];
  positionScale: number;
  patches: Patch[];
  coursePatches: Record<string, [first: number, end: number, patch: number][]>;
  wideViewPatches: string[];
};
type Lane = {
  offset: number;
  length: number;
  first: number;
  course: string;
  kind: "car" | "wagon" | "truck";
  ref: string | null;
  name: string;
  town: boolean;
};
type Header = { origin: [number, number]; poses: number; routes: Lane[] };

const directory = "road-life";
const regionalTrafficZoom = 1.5;
const regionalTrafficScale = 2 ** (regionalTrafficZoom - atlas.nativeZoom);
const vehicleTitles = { car: "Kleinwagen", wagon: "Kombi", truck: "Betonmischer" };

async function file(name: string, signal: AbortSignal) {
  const response = await fetchMapAsset(`${directory}/${name}`, { signal });
  if (!response.ok) throw new Error(`Missing regional traffic asset: ${name}`);
  return response;
}

async function unpack(name: string, signal: AbortSignal) {
  const stream = (await file(name, signal)).body;
  if (!stream) throw new Error(`Missing compressed road data: ${name}`);
  const buffer = await new Response(
    stream.pipeThrough(new DecompressionStream("gzip")),
  ).arrayBuffer();
  signal.throwIfAborted();
  return buffer;
}

function decodePatch(buffer: ArrayBuffer, index: RoadIndex) {
  const data = new DataView(buffer);
  const bytes = new Uint8Array(buffer);
  const headerSize = data.getUint32(0, true);
  const header: Header = JSON.parse(new TextDecoder().decode(bytes.subarray(4, 4 + headerSize)));
  const start = 4 + headerSize;
  if (index.poseColumns) restoreRoadPoses(bytes, start, header.poses);
  const byCourse = new Map<string, Lane[]>();
  for (const lane of header.routes) {
    const group = byCourse.get(lane.course);
    if (group) group.push(lane);
    else byCourse.set(lane.course, [lane]);
  }
  function sample(sections: Lane[], pose: number) {
    const lane = sections.find(({ first, length }) => first <= pose && pose < first + length - 1);
    if (!lane) return;
    const local = pose - lane.first;
    const whole = Math.floor(local);
    const offset = start + 6 * (lane.offset + whole);
    const next = offset + 6;
    const frac = local - whole;
    const x0 = data.getInt16(offset, true),
      y0 = data.getInt16(offset + 2, true);
    const x =
      header.origin[0] + (x0 + frac * (data.getInt16(next, true) - x0)) / index.positionScale;
    const y =
      header.origin[1] + (y0 + frac * (data.getInt16(next + 2, true) - y0)) / index.positionScale;
    const frame = data.getUint16(frac < 0.5 ? offset + 4 : next + 4, true);
    return { lane, frame, x, y };
  }
  return {
    header,
    bytes,
    start,
    byCourse,
    sample,
    pointAt(course: string, pose: number) {
      const sections = byCourse.get(course);
      const point = sections && sample(sections, pose);
      if (point) return [point.x, point.y];
    },
  };
}

async function roadPatch(
  pane: HTMLElement,
  name: string,
  atEdge: boolean,
  index: RoadIndex,
  schedules: RoadSchedules,
  lookup: RoadLookup,
  loadCourse: (course: string, signal: AbortSignal) => Promise<RoadLookup>,
  templates: ReturnType<typeof maskedSprites>,
  shadowed: ReturnType<typeof shadowedSprites>,
  signal: AbortSignal,
  early?: Promise<ArrayBuffer>,
) {
  const buffer = await (early ?? unpack(`${name}.pack`, signal));
  signal.throwIfAborted();
  const { header, bytes, start, byCourse, sample, pointAt } = decodePatch(buffer, index);
  const variants: { base: number; mask: number }[] = [];
  let cursor = start + header.poses * 6;
  while (cursor < bytes.length) {
    const base = bytes[cursor++];
    variants.push({ base, mask: cursor });
    const size = index.maskBytes[base];
    if (size === undefined) throw new Error("Unknown vehicle clipping template");
    cursor += size;
  }
  if (cursor !== bytes.length) throw new Error("Incomplete vehicle clipping mask");

  function makeSprite({ course, kind }: Lane, vehicle: number, phase: number) {
    const canvas = document.createElement("canvas");
    canvas.style.width = canvas.style.height = `${index.cell / 2}px`;
    canvas.dataset.vehicle = `road-${course}-${vehicle}`;
    const schedule = schedules[course];
    bindActor(canvas, {
      title: vehicleTitles[kind],
      minZoom: schedule.wideView ? 0 : regionalTrafficZoom,
      location: schedule.purpose === "home" ? "Anwohnerverkehr" : "Durchgangsverkehr",
      loadRoute: async (signal) => {
        const sample = await loadCourse(course, signal);
        return (time) => sample(course, roadPosition(schedule, time, phase));
      },
      createTrack: () => roadCamera(lookup, course, schedule, phase),
    });
    const glaze = [undefined, "#36566350", "#e8ddbe60", "#283f444a", undefined, "#ce87504a"][
      vehicle % 6
    ];
    const cast = (base: number) => {
      const model = index.kinds[Math.floor(base / index.headings)];
      if (!Object.hasOwn(solids, model)) return;
      return vehicleShadow(model as keyof typeof solids, base % index.headings, index.headings);
    };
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
        const shadow = cast(base);
        if (!shadow) {
          templates.draw(ctx, base, 0, 0, bytes, mask);
          return;
        }
        // The shadow shares the foreground mask of the body above it.
        shadowed.draw(ctx, base, glaze, shadow, bytes, mask);
        return true;
      },
      (frame) => {
        const clipped = frame > templates.count;
        const base = clipped ? variants[frame - 1 - templates.count].base : frame - 1;
        return { path: `vehicle-art/road-${base}.webp`, clipped };
      },
      glaze,
      (ctx, frame) => templates.draw(ctx, variants[frame - 1 - templates.count].base, 0, 0),
      (frame) => {
        const clipped = frame > templates.count;
        const shadow = cast(clipped ? variants[frame - 1 - templates.count].base : frame - 1);
        return shadow && clipped ? clippedShadow(shadow) : shadow;
      },
    );
    let currentLane: Lane | undefined;
    let lastOrder = "";
    let detailActive = false;
    return {
      draw(lane: Lane, frame: number, x: number, y: number, view: View) {
        if (currentLane !== lane) {
          currentLane = lane;
          canvas.className = lane.town ? "road-vehicle vehicle" : "road-vehicle";
          canvas.dataset.kind = lane.kind;
          canvas.dataset.road = lane.name;
          if (lane.ref) canvas.dataset.ref = lane.ref;
          else delete canvas.dataset.ref;
        }
        if (!canvas.isConnected) pane.append(canvas);
        canvas.style.transform = `translate(${x - index.cell / 4}px,${y - index.cell / 4}px)`;
        const order = groundOrder(y);
        if (order !== lastOrder) {
          canvas.style.zIndex = order;
          lastOrder = order;
        }
        if (!view.deferDetail) detailActive = true;
        paint(frame, detailActive ? (view.density ?? 2) : 2);
      },
      hide() {
        paint.release();
        canvas.remove();
        canvas.width = canvas.height = 0;
      },
    };
  }
  const actors = Array.from(byCourse).flatMap(([course, lanes]) => {
    const schedule = schedules[course];
    if (!schedule) throw new Error(`Missing road schedule: ${course}`);
    const sections = lanes.sort((left, right) => left.first - right.first);
    const last = sections[sections.length - 1];
    const position = roadPatchPosition(schedule, sections[0].first, last.first + last.length - 1);
    return schedule.phases.map(([vehicle, phase]) => {
      let sprite: ReturnType<typeof makeSprite> | undefined;
      const hide = () => {
        sprite?.hide();
        sprite = undefined;
      };
      return (time: number, view: View) => {
        if (!schedule.wideView && (view.scale ?? 1) < regionalTrafficScale) {
          hide();
          return;
        }
        const pose = position(time, phase);
        const point = pose === undefined ? undefined : sample(sections, pose);
        if (!point) {
          hide();
          return;
        }
        const { lane, frame, x, y } = point;
        if (
          !frame ||
          x < view.left ||
          x > view.right ||
          y < view.top ||
          y > view.bottom ||
          (atEdge && !containsPoint(x, y))
        ) {
          hide();
          return;
        }
        sprite ??= makeSprite(lane, vehicle, phase);
        sprite.draw(lane, frame, x, y, view);
      };
    });
  });
  return {
    draw(time: number, view: View) {
      for (const draw of actors) draw(time, view);
    },
    pointAt,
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
  const indexRequest = file("index.json", signal).then(
    (response) => response.json() as Promise<RoadIndex>,
  );
  const scheduleRequest = indexRequest.then(async (index) => {
    if (
      index.period !== WORLD_LOOP_SECONDS ||
      !/^schedules-[0-9a-f]{12}\.pack$/.test(index.schedule)
    ) {
      throw new Error("Road schedules use an invalid asset or clock");
    }
    const buffer = await unpack(index.schedule, signal);
    return decodeRoadSchedules(new Uint8Array(buffer));
  });
  // The index names both the timetable and the road patches. Request the
  // patches under the opening camera alongside the timetable instead of after it.
  const early = new Map<string, Promise<ArrayBuffer>>();
  void indexRequest.then(
    (index) => {
      const camera = streetView();
      if (!camera) return;
      const regional = (camera.scale ?? 1) >= regionalTrafficScale;
      for (const [name, l, t, r, b] of index.patches) {
        if (
          l > camera.right ||
          r < camera.left ||
          t > camera.bottom ||
          b < camera.top ||
          !(regional || index.wideViewPatches.includes(name)) ||
          tileCoverage(l, t, r, b) === "outside"
        )
          continue;
        const request = unpack(`${name}.pack`, signal);
        // The patch that adopts this download reports its failure.
        request.catch(() => {});
        early.set(name, request);
      }
    },
    () => {},
  );
  const [index, schedules] = await Promise.all([indexRequest, scheduleRequest, sheet.decode()]);
  signal.throwIfAborted();
  const count = index.headings * index.kinds.length;
  if (
    index.maskBytes?.length !== count ||
    !index.maskBytes.every((size) => Number.isSafeInteger(size) && size > 0)
  )
    throw new Error("Invalid vehicle clipping sizes");
  const templates = maskedSprites(sheet, 16, index.cell, index.cell, count);
  const shadowed = shadowedSprites(index.cell, 2, (ctx, base) => templates.draw(ctx, base, 0, 0));
  const patches = index.patches.flatMap(([name, l, t, r, b]) => {
    const coverage = tileCoverage(l, t, r, b);
    return coverage === "outside" ? [] : [{ name, l, t, r, b, atEdge: coverage === "edge" }];
  });
  const wideViewPatches = new Set(index.wideViewPatches);
  const loaded = new Map<
    string,
    { pointAt?: RoadLookup; node: HTMLDivElement; abort: AbortController; draw?: StreetScene }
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
  function loadPatch(name: string, atEdge: boolean) {
    if (loaded.has(name) || failed.has(name)) return;
    const patch = {
      node: document.createElement("div"),
      abort: new AbortController(),
      draw: undefined as StreetScene | undefined,
    };
    loaded.set(name, patch);
    pane.append(patch.node);
    roadPatch(
      patch.node,
      name,
      atEdge,
      index,
      schedules,
      lookup,
      loadCourse,
      templates,
      shadowed,
      patch.abort.signal,
      early.get(name),
    )
      .then((renderer) => {
        if (patch.abort.signal.aborted) return;
        Object.assign(patch, renderer);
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
  // Keep the selected course independent of viewport eviction and the live
  // camera's lap guard. Additional patches need no sprites or DOM nodes.
  async function loadCourse(course: string, signal: AbortSignal): Promise<RoadLookup> {
    const spans = index.coursePatches[course];
    const readers = new Map<number, RoadLookup>();
    await Promise.all(
      [...new Set(spans.map((span) => span[2]))].map(async (id) => {
        const name = index.patches[id][0];
        const reader =
          loaded.get(name)?.pointAt ??
          decodePatch(await unpack(`${name}.pack`, signal), index).pointAt;
        readers.set(id, reader);
      }),
    );
    return (key, pose) => {
      const span = spans.find(([first, end]) => first <= pose && pose < end);
      if (span) return readers.get(span[2])?.(key, pose);
    };
  }
  // Following normally uses a visible patch. After a clock jump, load only
  // the patch containing the new pose, even if it is far outside the old view.
  function lookup(course: string, pose: number) {
    const span = index.coursePatches[course].find(([first, end]) => first <= pose && pose < end);
    if (!span) return null;
    const [name, l, t, r, b] = index.patches[span[2]];
    if (failed.has(name) || signal.aborted) return null;
    const patch = loaded.get(name);
    if (!patch) loadPatch(name, tileCoverage(l, t, r, b) !== "inside");
    return patch?.pointAt?.(course, pose);
  }
  function paint(time: number, view: View) {
    if (previous !== view) {
      previous = view;
      const regional = (view.scale ?? 1) >= regionalTrafficScale;
      const wanted = new Map(
        patches
          .filter(
            ({ name, l, t, r, b }) =>
              l <= view.right &&
              r >= view.left &&
              t <= view.bottom &&
              b >= view.top &&
              (regional || wideViewPatches.has(name)),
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
        loadPatch(name, atEdge);
      }
      // A patch that returns later reads the HTTP cache like any other.
      early.clear();
    }
    for (const patch of loaded.values()) patch.draw?.(time, view);
  }
  return Object.assign(paint, {
    hide: clear,
    active: () => Array.from(loaded.values()).some((patch) => patch.draw),
  });
}
