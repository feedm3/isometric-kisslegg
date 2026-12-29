import { deepStrictEqual } from "node:assert";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { gunzipSync, gzipSync } from "node:zlib";
import { homeView } from "../src/lib/home-view.ts";
import { restoreRoadPatch } from "../src/lib/road-patch.ts";
import { decodeRoadSchedules, paceScale } from "../src/lib/road-schedules.ts";

// Nearby poses have similar positions and headings. Let gzip see those
// runs together, without changing the source format used by the road baker.
export function packRoadPatch(source) {
  const original = gunzipSync(source);
  const start = 4 + original.readUInt32LE(0);
  const { poses } = JSON.parse(original.toString("utf8", 4, start));
  if (!Number.isSafeInteger(poses) || poses < 0 || start + poses * 6 > original.length)
    throw Error("Invalid road pose count");
  const end = start + poses * 6;
  // At worst each bit starts a run, plus a leading zero and final count.
  const packed = Buffer.alloc(end + 4 + (original.length - end) * 8 + 2);
  original.copy(packed, 0, 0, start);
  for (let column = 0; column < 6; column++) {
    let previous = 0;
    for (let row = 0; row < poses; row++) {
      const current = original[start + row * 6 + column];
      packed[start + column * poses + row] = current - previous;
      previous = current;
    }
  }
  // Masks contain long runs of equally visible samples across a roof edge.
  // Include heading bytes and padding bits in the same reversible stream.
  let offset = packed.writeUInt32LE(original.length, end);
  let run = 0;
  let previous = 0;
  for (let i = end; i < original.length; i++) {
    for (let shift = 0; shift < 8; shift++) {
      const bit = (original[i] >>> shift) & 1;
      if (bit !== previous) {
        packed[offset++] = run;
        run = 0;
        previous = bit;
      }
      if (++run === 255) {
        packed[offset++] = 255;
        run = 0;
      }
    }
  }
  packed[offset++] = run;
  const result = gzipSync(packed.subarray(0, offset), { level: 9 });
  const check = restoreRoadPatch(gunzipSync(result), start, poses);
  if (!original.equals(check)) throw Error("Road patch did not round-trip");
  return result;
}

// Keep independent departures for the different vehicle types, but send
// their identical motion curves only once. Time and pose are monotone.
export function packRoadSchedules(source) {
  return encodeSchedules(decodeRoadSchedules(gunzipSync(source)));
}

function encodeSchedules(schedules) {
  const curves = new Map();
  const courses = [];
  const exactTimes = {};
  const stride = 14;
  const capacity = Object.values(schedules).reduce((sum, s) => sum + s.pace.length, 0);
  const rows = Buffer.alloc(capacity * stride);
  let length = 0;
  for (const [course, { pace, ...details }] of Object.entries(schedules)) {
    const key = JSON.stringify(pace);
    const metadata = { ...details, pace: pace.length };
    if (curves.has(key)) {
      courses.push([course, metadata, curves.get(key)]);
      continue;
    }
    curves.set(key, course);
    courses.push([course, metadata]);
    let time = 0;
    let pose = 0;
    for (const [elapsed, position, rate] of pace) {
      const next = Math.round(elapsed * paceScale);
      if (next / paceScale !== elapsed) exactTimes[length / stride] = elapsed;
      rows.writeUIntLE(next - time, length, 6);
      rows.writeUInt16LE(position - pose, length + 6);
      rows.writeUIntLE(Math.round(rate * paceScale), length + 8, 6);
      length += stride;
      time = next;
      pose = position;
    }
  }
  const header = Buffer.from(JSON.stringify({ courses, exactTimes }));
  const packed = Buffer.alloc(4 + header.length + length);
  packed.writeUInt32LE(header.length);
  header.copy(packed, 4);
  let cursor = 4 + header.length;
  for (let column = 0; column < stride; column++)
    for (let i = column; i < length; i += stride) packed[cursor++] = rows[i];
  const result = gzipSync(packed, { level: 9 });
  deepStrictEqual(decodeRoadSchedules(gunzipSync(result)), schedules, "Timetable did not round-trip");
  return result;
}

// Keep every complete curve through the opening patch in one request. A
// follow camera can cross the map with that same curve. Other through routes,
// local errands and long drives mostly occupy separate parts of the survey.
export function splitRoadSchedules(index, source) {
  const schedules = decodeRoadSchedules(gunzipSync(source));
  const opening = new Set(
    index.patches.flatMap(([, l, t, r, b], i) =>
      l <= homeView.x && homeView.x <= r && t <= homeView.y && homeView.y <= b ? [i] : [],
    ),
  );
  const groups = new Map();
  for (const [course, schedule] of Object.entries(schedules)) {
    const patches = index.coursePatches[course];
    if (!patches?.length) throw Error(`Missing road course: ${course}`);
    const key = patches.some(([, , i]) => opening.has(i))
      ? "opening"
      : `${schedule.purpose}/${schedule.wideView}`;
    if (!groups.has(key)) groups.set(key, {});
    groups.get(key)[course] = schedule;
  }
  const packs = new Map();
  const membership = index.patches.map(() => new Set());
  for (const group of groups.values()) {
    const id = packs.size;
    for (const course of Object.keys(group)) {
      for (const [, , i] of index.coursePatches[course]) membership[i].add(id);
    }
    const bytes = encodeSchedules(group);
    // Replace the source pack in the export. New siblings take their name
    // from their encoded content. The directory version covers every byte.
    const name = id === 0 ? index.schedule :
      `schedules-${createHash("sha256").update(bytes).digest("hex").slice(0, 12)}.pack`;
    if (packs.has(name)) throw Error(`Conflicting timetable name: ${name}`);
    packs.set(name, bytes);
  }
  const patches = index.patches.map((patch, i) => {
    if (!membership[i].size) throw Error(`Road patch has no traffic: ${patch[0]}`);
    return [...patch, [...membership[i]]];
  });
  return { packs, patches };
}

export function prepareRoadPacks() {
  const folder = "public/map/road-life";
  const index = JSON.parse(readFileSync(join(folder, "index.json"), "utf8"));
  const files = new Map();
  const schedulePath = join(folder, index.schedule);
  const sourceSchedules = readFileSync(schedulePath);
  const { packs, patches } = splitRoadSchedules(index, sourceSchedules);
  let saved = sourceSchedules.length;
  for (const [name, bytes] of packs) {
    files.set(join(folder, name), bytes);
    saved -= bytes.length;
  }
  for (const [id] of index.patches) {
    const name = `${id}.pack`;
    const source = readFileSync(join(folder, name));
    const packed = packRoadPatch(source);
    files.set(join(folder, name), packed);
    saved += source.length - packed.length;
  }
  const extraSchedules = [...packs.keys()].slice(1);
  const header = { ...index, patches, extraSchedules, packedMasks: true };
  files.set(join(folder, "index.json"), Buffer.from(JSON.stringify(header)));
  console.log(`Road patches: ${index.patches.length} verified, ${saved} bytes saved`);
  return files;
}
