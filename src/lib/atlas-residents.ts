import { cellSize, occupancy } from "../data/atlas-residents.json";
import {
  baseFrames,
  crops,
  detailFrames,
  periods,
  reactionFrames,
  reactions,
} from "../data/resident-art.json";
import witnesses from "../data/resident-discoveries.json";
import { bindActor } from "./map-actor";
import { fetchMapAsset } from "./map-asset";
import { fitWorldPeriod, WORLD_LOOP_SECONDS } from "./map-clock";
import { loadMapTexture, type MapTexture } from "./map-texture";
import { type CueWindows, cueAt, parseCues } from "./resident-cues";
import { residentDiscovery, residentMinZoom, residentTitles } from "./resident-discoveries";
import { minimumRepeatDistance } from "./resident-spacing";
import { groundOrder, type StreetScene, type View } from "./street-sprites";

// Every figure fits the 12 × 12 native pixels checked against the town survey.
const size = 12;
// A reaction sheet has one row per window code that its style can meet.
type ReactionSheet = { codes: number[]; 6: number[]; 12: number[] };
const reactionSheets: Partial<Record<string, ReactionSheet>> = reactions;
const cueKinds = ["wave", "lookup", "startle"];
const prefetchSeconds = 4;
const discoveries = new Map(
  witnesses.map((witness) => [witness.point.join(","), residentDiscovery(witness)]),
);
type Row = [number, number, number, number, number?];
type Cell = { key: string; col: number; row: number; rows: Row[] };
const folder = "atlas-residents";
const maxCells = 96;
const maxActors = 160;

// Only run this conservative test until we have the exact household rows.
// The same eight-pixel bleed as the actor selection protects figures at the edge.
function inhabited(left: number, top: number, right: number, bottom: number) {
  const { span } = occupancy;
  const rows: Record<number, number[]> = occupancy.rows;
  const west = Math.floor(left / span);
  const east = Math.floor(right / span);
  const south = Math.floor(bottom / span);
  for (let y = Math.floor(top / span); y <= south; y++)
    if (rows[y]?.some((x) => west <= x && x <= east)) return true;
  return false;
}

// Who notices which train, aircraft, runner or walker, and when on the loop.
async function residentCues(_name: string, signal: AbortSignal) {
  const response = await fetchMapAsset(`${folder}/cues.json`, { signal });
  if (!response.ok) throw Error("Missing resident cues");
  return parseCues(await response.json(), cueKinds.length);
}

// Every resident of the atlas arrives in one file, grouped by the cell of the
// map it stands in. The cells still decide what a camera attaches.
async function residentCells(_name: string, signal: AbortSignal): Promise<Cell[]> {
  const response = await fetchMapAsset(`${folder}/cells.json`, { signal });
  if (!response.ok) throw Error("Missing resident cells");
  const cells: Record<string, Row[]> = await response.json();
  if (!cells || typeof cells !== "object" || Array.isArray(cells))
    throw Error("Invalid resident cells");
  return Object.entries(cells).map(([key, rows]) => {
    const [col, row] = key.split("_").map(Number);
    if (
      !Number.isInteger(col) ||
      !Number.isInteger(row) ||
      !Array.isArray(rows) ||
      rows.some(
        (entry) =>
          !Array.isArray(entry) ||
          (entry.length !== 4 && entry.length !== 5) ||
          (entry.length === 5 && (!Number.isInteger(entry[4]) || (entry[4] ?? -1) < 0)) ||
          !entry.every(Number.isFinite) ||
          !Number.isInteger(entry[2]) ||
          entry[2] < 0 ||
          entry[2] >= periods.length ||
          !Number.isInteger(entry[3]) ||
          entry[3] < 0 ||
          entry[3] > 255,
      )
    )
      throw Error(`Invalid resident cell ${key}`);
    return { key, col, row, rows };
  });
}

// Data and artwork both follow the current camera. Discarding an entry aborts
// its transfer, clears its delayed retry and drops the decoded reference.
function visibleFiles<T>(
  load: (name: string, signal: AbortSignal) => Promise<T>,
  concurrency: number,
  changed: () => void,
  dispose?: (value: T) => void,
) {
  type File = {
    value?: T;
    loading?: AbortController;
    retry?: ReturnType<typeof setTimeout>;
    failed?: boolean;
  };
  const entries = new Map<string, File>();
  function pump() {
    let busy = 0;
    for (const entry of entries.values()) if (entry.loading) busy++;
    for (const [name, entry] of entries) {
      if (busy === concurrency) break;
      if (entry.value || entry.loading || entry.retry) continue;
      const controller = new AbortController();
      entry.loading = controller;
      busy++;
      void load(name, controller.signal).then(
        (value) => {
          if (controller.signal.aborted) {
            dispose?.(value);
            return;
          }
          entry.loading = undefined;
          entry.failed = false;
          entry.value = value;
          changed();
          pump();
        },
        () => {
          if (controller.signal.aborted) return;
          entry.loading = undefined;
          entry.failed = true;
          entry.retry = setTimeout(() => {
            entry.retry = undefined;
            pump();
          }, 30000);
          changed();
          pump();
        },
      );
    }
  }
  function select(names: Set<string>) {
    for (const [name, entry] of entries) {
      if (names.has(name)) continue;
      entry.loading?.abort();
      clearTimeout(entry.retry);
      if (entry.value) dispose?.(entry.value);
      entries.delete(name);
    }
    for (const name of names) if (!entries.has(name)) entries.set(name, {});
    pump();
  }
  return { entries, select };
}

function residentActor(pane: HTMLElement, cell: string, row: Row) {
  const [x, y, style, phase, repeatDistance] = row;
  const canvas = document.createElement("canvas");
  // Use the ordinary map sprite positioning and ground ordering, including
  // where a resident stands behind a moving car in the same Leaflet pane.
  canvas.className = "atlas-resident";
  canvas.style.width = canvas.style.height = `${size}px`;
  canvas.style.transform = `translate(${x - 5}px,${y - 8}px)`;
  canvas.style.zIndex = groundOrder(y);
  Object.assign(canvas.dataset, { cell, style, phase, x, y, actor: `resident:${x}:${y}` });
  if (repeatDistance !== undefined) canvas.dataset.repeatDistance = String(repeatDistance);
  const discovery = discoveries.get(`${x},${y}`);
  if (discovery) {
    canvas.dataset.mapActivity = discovery.id;
    canvas.setAttribute("role", "button");
    canvas.setAttribute("aria-label", discovery.title);
    canvas.tabIndex = 0;
  } else {
    bindActor(canvas, {
      title: residentTitles[style],
      point: [x, y],
      zoom: 5.5,
      minZoom: residentMinZoom,
    });
  }
  const ctx = canvas.getContext("2d");
  if (!ctx) throw Error("Canvas unavailable");
  pane.append(canvas);
  let previousFrame = -1;
  let previousImage: MapTexture | undefined;
  let previousCue = -1;
  let previousDensity = 0;
  const period = fitWorldPeriod(periods[style] * (1 + phase / 2048));
  const sheet = reactionSheets[style];
  return {
    remove() {
      canvas.remove();
      canvas.width = canvas.height = 0;
    },
    // `reaction` is this style's sheet at the density of `image`. Inside one
    // of the resident's windows it replaces the gesture. Both strips share the
    // pose on which a window opens and closes, so the change is seamless.
    draw(
      time: number,
      image: MapTexture,
      sourceDensity: number,
      targetDensity: number,
      windows?: CueWindows,
      reaction?: MapTexture,
    ) {
      const frames = sourceDensity === 2 ? baseFrames : detailFrames;
      let frame = Math.floor((time / period + phase / 256) * frames) % frames;
      let row = -1;
      if (reaction && windows && sheet) {
        const cue = cueAt(windows, time);
        const code = Math.floor(cue);
        row = sheet.codes.indexOf(code);
        if (row >= 0) {
          image = reaction;
          frame = Math.floor((cue - code) * reactionFrames);
        }
      }
      const pose = (row + 1) * 64 + frame;
      const backing = Math.min(sourceDensity, targetDensity) * size;
      if (canvas.width === backing && previousFrame === pose && previousImage === image) return;
      previousFrame = pose;
      previousImage = image;
      if (canvas.width !== backing || canvas.height !== backing) {
        canvas.width = canvas.height = backing;
      } else ctx.clearRect(0, 0, backing, backing);
      if (previousDensity !== sourceDensity) {
        previousDensity = sourceDensity;
        canvas.dataset.density = String(sourceDensity);
      }
      if (row !== previousCue) {
        previousCue = row;
        if (row < 0) delete canvas.dataset.cue;
        else canvas.dataset.cue = cueKinds[(sheet?.codes[row] ?? 0) >> 1];
      }
      if (sourceDensity === 2) {
        const n = size * sourceDensity;
        ctx.drawImage(image, frame * n, style * n, n, n, 0, 0, backing, backing);
        return;
      }
      const tier = sourceDensity === 6 ? 6 : 12;
      const [x, y, w, h] = row < 0 || !sheet ? crops[tier][style] : sheet[tier];
      const scale = backing / (size * sourceDensity);
      ctx.drawImage(
        image,
        frame * w,
        Math.max(0, row) * h,
        w,
        h,
        x * scale,
        y * scale,
        w * scale,
        h * scale,
      );
    },
  };
}

export async function atlasResidents(
  pane: HTMLElement,
  signal: AbortSignal,
  refresh: () => void,
  reportFailure: (failed: boolean) => void,
): Promise<StreetScene> {
  let dirty = true;
  let previous: View | undefined;
  let grid = "";
  let reported = false;
  let moving = false;
  let density = 2;
  let tier = 2;
  const actors = new Map<Row, ReturnType<typeof residentActor>>();
  const cast: {
    actor: ReturnType<typeof residentActor>;
    image: MapTexture;
    sourceDensity: number;
    windows?: CueWindows;
    reaction?: MapTexture;
  }[] = [];
  const atlas = visibleFiles(residentCells, 1, changed);
  let occupied: Cell[] | undefined;
  let cells: Cell[] = [];
  // Residents appear without waiting for the cues and simply carry on with
  // their gesture if the cues or a reaction sheet cannot be loaded.
  const cueFile = visibleFiles(residentCues, 1, changed);
  const books = visibleFiles(
    (name, signal) => loadMapTexture(`${folder}/art/${name}.rgba.webp`, signal),
    4,
    changed,
    (texture) => {
      if (texture instanceof HTMLCanvasElement) texture.width = texture.height = 0;
      else texture.removeAttribute("src"); // The decoded image is private to this book.
    },
  );
  let spareDetails: string[] = [];
  let selectedAt = 0;
  let reselectAt = Infinity;

  // Extend each window by four seconds on the left for the download.
  // One deadline for the whole viewport keeps the clock in charge even
  // when a paused tab wakes up partway through a different reaction.
  function needsReaction(windows: CueWindows) {
    for (let i = 0; i < windows.length; i += 3) {
      const age =
        (selectedAt - windows[i] + prefetchSeconds + WORLD_LOOP_SECONDS) % WORLD_LOOP_SECONDS;
      const duration = prefetchSeconds + windows[i + 1];
      if (age < duration) {
        reselectAt = Math.min(reselectAt, selectedAt + (duration - age));
        return true;
      }
      reselectAt = Math.min(reselectAt, selectedAt + (WORLD_LOOP_SECONDS - age));
    }
    return false;
  }

  function selectBooks(needed: Set<string>) {
    // Keep an already decoded base across an empty garden cell. Keep the two
    // most recently departed strips for a short reversal (at most 1.4 MiB).
    // A pending transfer still cancels when its last visible figure leaves.
    spareDetails = spareDetails.filter((name) => !needed.has(name));
    for (const [name, entry] of books.entries) {
      if (!entry.value || needed.has(name)) continue;
      if (name === "base") needed.add(name);
      else if (!spareDetails.includes(name)) spareDetails.push(name);
    }
    spareDetails = spareDetails.slice(-2);
    for (const name of spareDetails) needed.add(name);
    books.select(needed);
  }

  function changed() {
    dirty = true;
    if (!signal.aborted) refresh();
  }
  function updateReport(failed: boolean) {
    if (failed !== reported) reportFailure(failed);
    reported = failed;
  }
  function select(view: View) {
    const inset = Math.max(0, (view.padding ?? 0) - 8);
    const left = view.left + inset,
      right = view.right - inset;
    const top = view.top + inset,
      bottom = view.bottom - inset;
    if (!atlas.entries.get("cells")?.value && !inhabited(left, top, right, bottom)) {
      if (atlas.entries.size) atlas.select(new Set());
      updateReport(false);
      return;
    }
    const cx = (left + right) / 2,
      cy = (top + bottom) / 2;
    const west = Math.floor(left / cellSize),
      east = Math.floor(right / cellSize);
    const north = Math.floor(top / cellSize),
      south = Math.floor(bottom / cellSize);
    const bounds = `${west} ${north} ${east} ${south}`;
    atlas.select(new Set(["cells"]));
    const file = atlas.entries.get("cells");
    if (grid !== bounds || occupied !== file?.value) {
      grid = bounds;
      occupied = file?.value;
      // Big zoom transitions can span far outside the map. Only occupied
      // atlas cells participate, even when both ends of a zoom are visible.
      const visible = (occupied ?? [])
        .filter(({ col, row }) => west <= col && col <= east && north <= row && row <= south)
        .map((cell) => ({
          cell,
          distance:
            (cx - (cell.col + 0.5) * cellSize) ** 2 + (cy - (cell.row + 0.5) * cellSize) ** 2,
        }));
      visible.sort((a, b) => a.distance - b.distance);
      // A very wide desktop view can encompass an entire settlement. Give
      // the closest cells a budget; zooming in resolves every mapped garden.
      cells = visible.slice(0, maxCells).map(({ cell }) => cell);
    }
    const people: { row: Row; cell: string; priority: number }[] = [];
    const failed = !!file?.failed;
    const spacing = minimumRepeatDistance(view);
    for (const { key: cell, rows } of cells) {
      for (const row of rows) {
        if (
          (row[4] ?? Infinity) >= spacing &&
          row[0] >= left &&
          row[0] <= right &&
          row[1] >= top &&
          row[1] <= bottom
        )
          people.push({ row, cell, priority: 0 });
      }
    }
    if (people.length > maxActors) {
      for (const person of people) {
        const [x, y] = person.row;
        person.priority = discoveries.has(`${x},${y}`) ? -1 : (cx - x) ** 2 + (cy - y) ** 2;
      }
      people.sort((a, b) => a.priority - b.priority);
      people.length = maxActors;
    }
    moving = (view.scale ?? 1) >= 1;
    density = Math.max(2, Math.ceil(view.density ?? 2));
    tier = !moving || density <= 2 ? 2 : density <= 6 ? 6 : 12;
    const needed = new Set<string>();
    const kept = new Set<Row>();
    // Reactions need the detail strips. Fetch the cues with the first of them
    // and keep them for as long as this layer is shown.
    if (tier > 2 && people.length) cueFile.select(new Set(["cues"]));
    const cues = tier > 2 ? cueFile.entries.get("cues")?.value : undefined;
    const noticing = new Map<Row, CueWindows>();
    // A zoom out still reports its starting density. Keep existing strips,
    // but show newly exposed residents from the base until the view settles.
    // If that sheet failed, detail is the only way to show them.
    const preview = view.deferDetail && !books.entries.get("base")?.failed;
    for (const { row } of people) {
      kept.add(row);
      needed.add("base");
      if (tier === 2) continue;
      const strip = `${row[2]}-${tier}`;
      if (preview && !books.entries.has(strip)) continue;
      needed.add(strip);
      const windows = reactionSheets[row[2]] && cues?.get(`${row[0]},${row[1]}`);
      if (!windows || !needsReaction(windows)) continue;
      // Neighbours can share a gesture without having shared a reaction yet.
      const reaction = `${row[2]}r-${tier}`;
      if (preview && !books.entries.has(reaction)) continue;
      noticing.set(row, windows);
      needed.add(reaction);
    }
    selectBooks(needed);
    updateReport(failed || !!books.entries.get("base")?.failed);
    for (const [row, actor] of actors) {
      if (kept.has(row)) continue;
      actor.remove();
      actors.delete(row);
    }
    cast.length = 0;
    const base = books.entries.get("base")?.value;
    for (const { row, cell } of people) {
      const detail = tier > 2 && books.entries.get(`${row[2]}-${tier}`)?.value;
      const image = detail || base;
      if (!image) continue;
      let actor = actors.get(row);
      if (!actor) {
        actor = residentActor(pane, cell, row);
        actors.set(row, actor);
      }
      const windows = detail ? noticing.get(row) : undefined;
      cast.push({
        actor,
        image,
        sourceDensity: detail ? tier : 2,
        windows,
        reaction: (windows && books.entries.get(`${row[2]}r-${tier}`)?.value) || undefined,
      });
    }
  }
  function paint(time: number, view: View) {
    if (view !== previous || dirty || time < selectedAt || time >= reselectAt) {
      previous = view;
      dirty = false;
      selectedAt = time;
      reselectAt = Infinity;
      select(view);
    }
    for (const { actor, image, sourceDensity, windows, reaction } of cast)
      actor.draw(moving ? time : 0, image, sourceDensity, density, windows, reaction);
  }
  function hide() {
    grid = "";
    previous = undefined;
    cells = [];
    // Leaving cancels a transfer or a pending retry. A file that has arrived
    // stays (39 kB of rows) so that the way back needs no second request.
    if (!atlas.entries.get("cells")?.value) atlas.select(new Set());
    cueFile.select(new Set());
    books.select(new Set());
    spareDetails = [];
    for (const actor of actors.values()) actor.remove();
    actors.clear();
    cast.length = 0;
    updateReport(false);
  }
  signal.addEventListener("abort", hide, { once: true });
  return Object.assign(paint, { hide, active: () => moving && cast.length > 0 });
}
