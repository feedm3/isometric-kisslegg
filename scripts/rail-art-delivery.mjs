import { readdirSync } from "node:fs";
import stationArt from "../public/map/station/index.json" with { type: "json" };
import railway from "../src/data/railway.json" with { type: "json" };
import timetable from "../src/data/railway-turnbacks.json" with { type: "json" };
import station from "../src/data/station.json" with { type: "json" };
import { sharedModels } from "./map-bundles.mjs";

// Bound both couplers for the full timetable, plus a spare 128 m mask page.
// If the track or its direction is ambiguous, keep every file for this train.
function headings({ id, coaches, stop }) {
  const route = railway[id];
  const service = timetable.services?.[id];
  const { azimuth, foreshortening } = timetable.camera ?? {};
  if (!route?.length || !coaches?.length || !service?.excursions?.length) return;
  if (!route.every(Array.isArray) || ![azimuth, foreshortening, stop].every(Number.isFinite)) return;
  if (Math.abs(azimuth) > Math.PI || foreshortening <= 0) return;
  const stops = [stop];
  let start = 0;
  for (const { terminal, end, ramp } of service.excursions) {
    const duration = (end - start - service.dwell - timetable.turnaroundSeconds) / 2;
    // trainService's acceleration and braking must stay inside the run.
    if (![terminal, duration, ramp].every(Number.isFinite) || ramp < 0 || 2 * ramp > duration) return;
    stops.push(terminal);
    start = end;
  }
  let reach = 0;
  for (const { shift, length } of coaches) {
    if (!Number.isFinite(shift) || !Number.isFinite(length) || length <= 0) return;
    reach = Math.max(reach, Math.abs(shift) + length / 2);
  }
  const from = Math.min(...stops) - reach - 128;
  const to = Math.max(...stops) + reach + 128;
  if (route[0][0] > from || route.at(-1)[0] < to) return;

  // coachPose takes the chord between couplers. It is a positive sum of
  // segment vectors, so a sector narrower than a half-turn contains it too.
  // Unwrap about the first tangent in units of 1/128 turn before rounding.
  let anchor;
  let low = Infinity;
  let high = -Infinity;
  for (let i = 1; i < route.length; i++) {
    const [at, x, y] = route[i - 1];
    const [next, nx, ny] = route[i];
    if (![at, next, x, y, nx, ny].every(Number.isFinite) || next <= at) return;
    if (at > to || next < from) continue;
    if (x === nx && y === ny) return;
    const angle = ((Math.atan2((y - ny) / foreshortening, nx - x) - azimuth) * 64) / Math.PI;
    anchor ??= angle;
    const unwrapped = angle - 128 * Math.round((angle - anchor) / 128);
    low = Math.min(low, unwrapped);
    high = Math.max(high, unwrapped);
  }
  if (low > high || high - low >= 64) return;
  // Protect both sides of rounding ties and both cab directions.
  const keep = new Set();
  for (let k = Math.round(low - 1e-8); k <= Math.round(high + 1e-8); k++) {
    const heading = (((2 * k) % 256) + 256) % 256;
    keep.add(heading);
    keep.add((heading + 128) % 256);
  }
  return keep;
}

/** @returns {Set<string>} Paths relative to public/map, excluding shared model aliases. */
export function unusedRailArt({ aliases, omitted } = sharedModels()) {
  const unused = new Set();
  const protectedPaths = new Set(omitted);
  for (const key of stationArt.models) protectedPaths.add(`vehicle-art/${key}.webp`);
  for (const path of [...protectedPaths]) {
    for (const [from, to] of aliases) {
      if (path.startsWith(from)) protectedPaths.add(to + path.slice(from.length));
    }
  }
  const keep = new Map(station.services.map((train) => [train.id, headings(train)]));
  for (const folder of ["vehicle-art", "railway-art"]) {
    for (const file of readdirSync(`public/map/${folder}`)) {
      const match = /^(ice|arverio|bodo)-[01]-(0|[1-9]\d{0,2})\.webp$/.exec(file);
      if (!match) continue;
      const angles = keep.get(match[1]);
      const heading = Number(match[2]);
      if (!angles || heading >= 256 || heading % 2 || angles.has(heading)) continue;
      const path = `${folder}/${file}`;
      if (!protectedPaths.has(path)) unused.add(path);
    }
  }
  return unused;
}
