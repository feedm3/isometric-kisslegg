import { cells as cellDirectory, cellSize } from "../data/atlas-residents.json";
import { baseFrames, crops, detailFrames } from "../data/resident-art.json";
import witnesses from "../data/resident-discoveries.json";
import { bindActor } from "./map-actor";
import { fetchMapAsset } from "./map-asset";
import { fitWorldPeriod } from "./map-clock";
import { loadMapTexture, type MapTexture } from "./map-texture";
import { residentDiscovery, residentMinZoom, residentTitles } from "./resident-discoveries";
import { minimumRepeatDistance } from "./resident-spacing";
import { groundOrder, type StreetScene, type View } from "./street-sprites";

// Every figure fits the 12 × 12 native pixels checked against the town survey.
const size = 12;
const periods = [
  6.8, 4.7, 3.8, 4.8, 3.3, 5, 4.2, 3.7, 4.2, 2.9, 3.6, 4.6, 3.4, 3, 5, 4.5, 6, 3.6, 7.5, 4.7,
];
const occupied = cellDirectory.map((key) => {
  const [col, row] = key.split("_").map(Number);
  return { key, col, row };
});
const discoveries = new Map(
  witnesses.map((witness) => [witness.point.join(","), residentDiscovery(witness)]),
);
type Row = [number, number, number, number, number?];
const folder = "atlas-residents";
const maxCells = 96;
const maxActors = 160;

async function cellRows(key: string, signal: AbortSignal): Promise<Row[]> {
  const response = await fetchMapAsset(`${folder}/cells/${key}.json`, { signal });
  if (!response.ok) throw Error(`Missing resident cell ${key}`);
  const rows: Row[] = await response.json();
  if (
    !Array.isArray(rows) ||
    rows.some(
      (row) =>
        !Array.isArray(row) ||
        (row.length !== 4 && row.length !== 5) ||
        (row.length === 5 && (!Number.isInteger(row[4]) || (row[4] ?? -1) < 0)) ||
        !row.every(Number.isFinite) ||
        !Number.isInteger(row[2]) ||
        row[2] < 0 ||
        row[2] >= periods.length ||
        !Number.isInteger(row[3]) ||
        row[3] < 0 ||
        row[3] > 255,
    )
  )
    throw Error(`Invalid resident cell ${key}`);
  return rows;
}

// Cells and artwork both follow the current camera. Discarding an entry aborts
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
  const period = fitWorldPeriod(periods[style] * (1 + phase / 2048));
  return {
    remove() {
      canvas.remove();
      canvas.width = canvas.height = 0;
    },
    draw(time: number, image: MapTexture, sourceDensity: number, targetDensity: number) {
      const frames = sourceDensity === 2 ? baseFrames : detailFrames;
      const frame = Math.floor((time / period + phase / 256) * frames) % frames;
      const backing = Math.min(sourceDensity, targetDensity) * size;
      if (canvas.width === backing && previousFrame === frame && previousImage === image) return;
      previousFrame = frame;
      previousImage = image;
      if (canvas.width !== backing || canvas.height !== backing) {
        canvas.width = canvas.height = backing;
      } else ctx.clearRect(0, 0, backing, backing);
      canvas.dataset.density = String(sourceDensity);
      if (sourceDensity === 2) {
        const n = size * sourceDensity;
        ctx.drawImage(image, frame * n, style * n, n, n, 0, 0, backing, backing);
        return;
      }
      const [x, y, w, h] = crops[sourceDensity === 6 ? 6 : 12][style];
      const scale = backing / (size * sourceDensity);
      ctx.drawImage(image, frame * w, 0, w, h, x * scale, y * scale, w * scale, h * scale);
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
  }[] = [];
  const cells = visibleFiles(cellRows, 6, changed);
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
    const cx = (left + right) / 2,
      cy = (top + bottom) / 2;
    const west = Math.floor(left / cellSize),
      east = Math.floor(right / cellSize);
    const north = Math.floor(top / cellSize),
      south = Math.floor(bottom / cellSize);
    const bounds = `${west} ${north} ${east} ${south}`;
    if (grid !== bounds) {
      grid = bounds;
      // Big zoom transitions can span far outside the map. Only occupied
      // atlas cells participate, even when both ends of a zoom are visible.
      const visible = occupied
        .filter(({ col, row }) => west <= col && col <= east && north <= row && row <= south)
        .map(({ key, col, row }) => ({
          key,
          distance: (cx - (col + 0.5) * cellSize) ** 2 + (cy - (row + 0.5) * cellSize) ** 2,
        }));
      visible.sort((a, b) => a.distance - b.distance);
      // A very wide desktop view can encompass an entire settlement. Give
      // the closest cells a budget; zooming in resolves every mapped garden.
      cells.select(new Set(visible.slice(0, maxCells).map(({ key }) => key)));
    }
    const people: { row: Row; cell: string; priority: number }[] = [];
    let failed = false;
    const spacing = minimumRepeatDistance(view);
    for (const [cell, entry] of cells.entries) {
      failed ||= !!entry.failed;
      if (!entry.value) continue;
      for (const row of entry.value) {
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
    for (const { row } of people) {
      kept.add(row);
      needed.add("base");
      if (tier > 2) needed.add(`${row[2]}-${tier}`);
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
      cast.push({ actor, image, sourceDensity: detail ? tier : 2 });
    }
  }
  function paint(time: number, view: View) {
    if (view !== previous || dirty) {
      previous = view;
      dirty = false;
      select(view);
    }
    for (const { actor, image, sourceDensity } of cast)
      actor.draw(moving ? time : 0, image, sourceDensity, density);
  }
  function hide() {
    grid = "";
    previous = undefined;
    cells.select(new Set());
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
