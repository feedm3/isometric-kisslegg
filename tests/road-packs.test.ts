import { readFileSync } from "node:fs";
import { gunzipSync } from "node:zlib";
import { expect, test } from "vitest";
import index from "../public/map/road-life/index.json";
import { packRoadPatch, packRoadSchedules, splitRoadSchedules } from "../scripts/road-packs.mjs";
import { restoreRoadPatch } from "../src/lib/road-patch";
import { decodeRoadSchedules } from "../src/lib/road-schedules";

test("the smaller timetable keeps every clock sample and each vehicle's phase", () => {
  const source = readFileSync(`public/map/road-life/${index.schedule}`);
  const packed = packRoadSchedules(source);
  expect(packed.byteLength).toBeLessThan(source.byteLength * 0.75);
  const decoded = gunzipSync(packed);
  expect(decoded.length).toBeLessThan(gunzipSync(source).length * 0.4);
  const schedules = decodeRoadSchedules(decoded);
  expect(schedules).toEqual(decodeRoadSchedules(gunzipSync(source)));
  // The estate and the compact car follow the same curve with independent departures.
  const car = schedules["240c5fbdb1a"];
  const other = schedules["240c5fbdb1w"];
  expect(other.pace).toBe(car.pace);
  expect(other.phases).not.toEqual(car.phases);
  // A parked interval pushes this time just beyond ten decimal places.
  expect(schedules["25102cf80eh"].pace[597][0]).toBe(515.4198643586001);
  expect(() => decodeRoadSchedules(decoded.subarray(0, -1))).toThrow(/pace length/);
});

test("the exported timetables cover every lane in each patch, including return journeys", () => {
  const source = readFileSync(`public/map/road-life/${index.schedule}`);
  const schedules = decodeRoadSchedules(gunzipSync(source));
  const { packs, patches } = splitRoadSchedules(index, source);
  const groups = [...packs.values()].map((pack) => decodeRoadSchedules(gunzipSync(pack)));
  expect(groups.flatMap((group) => Object.keys(group)).sort()).toEqual(
    Object.keys(schedules).sort(),
  );
  expect(Object.assign({}, ...groups)).toEqual(schedules);
  // Use the physical lane headers as an independent inventory. A camera may
  // enter a route from either direction or start inside any of the patches.
  const opening = new Set<number>();
  for (const [name, l, t, r, b, ids] of patches) {
    const raw = gunzipSync(readFileSync(`public/map/road-life/${name}.pack`));
    const { routes } = JSON.parse(raw.toString("utf8", 4, 4 + raw.readUInt32LE()));
    const needed = new Set<number>();
    for (const { course } of routes) {
      needed.add(groups.findIndex((group) => Object.hasOwn(group, course)));
    }
    expect(new Set(ids), name).toEqual(needed);
    if (l <= 1872 && 1872 <= r && t <= 1100 && 1100 <= b) {
      for (const id of ids) opening.add(id);
    }
  }
  expect(opening.size).toBe(1);
  const sizes = [...packs.values()].map((p) => p.byteLength);
  expect(sizes[[...opening][0]]).toBeLessThan(70000);
  expect(sizes.reduce((a, b) => a + b)).toBeLessThan(packRoadSchedules(source).byteLength * 1.05);
});

test("the exported town patch shrinks without moving a car or changing any clipping mask", () => {
  const town = index.patches.find(
    ([, l, t, r, b]) => +l <= 1941 && +r >= 1941 && +t <= 1051 && +b >= 1051,
  );
  if (!town) throw Error("No road patch at the palace");
  const source = readFileSync(`public/map/road-life/${town[0]}.pack`);
  const packed = packRoadPatch(source);
  expect(packed.length).toBeLessThan(source.length * 0.8);
  const bytes = gunzipSync(packed);
  const start = 4 + bytes.readUInt32LE();
  const header = JSON.parse(bytes.toString("utf8", 4, start));
  const maskStart = start + header.poses * 6;
  expect(maskStart).toBeLessThan(bytes.length);
  const original = gunzipSync(source);
  expect(bytes.length - maskStart).toBeLessThan((original.length - maskStart) / 2);
  const restored = restoreRoadPatch(bytes, start, header.poses);
  expect(original.equals(restored)).toBe(true);
  expect(() => restoreRoadPatch(bytes.subarray(0, -2), start, header.poses)).toThrow(/mask/i);
});

test("road columns cross signed position and unsigned sprite boundaries independently", () => {
  // (-1, 255, 65535) followed by (1, 256, 0), between header and mask bytes.
  const bytes = new Uint8Array([
    75, 255, 2, 255, 1, 255, 1, 0, 1, 255, 1, 255, 1, 14, 0, 0, 0, 1, 4, 1, 1, 1,
  ]);
  expect([...restoreRoadPatch(bytes, 1, 2)]).toEqual([
    75, 255, 255, 255, 0, 255, 255, 1, 0, 0, 1, 0, 0, 94,
  ]);
  expect(() => restoreRoadPatch(bytes, 1, 3)).toThrow();
});

test("visibility runs span whole bytes, empty runs and the continuation boundary", () => {
  // 255 set, 256 clear, then a final set bit. A count of 255 alone doesn't toggle.
  const bytes = new Uint8Array([64, 0, 0, 0, 0, 255, 0, 255, 1, 1]);
  const expected = [...Array(31).fill(255), 127, ...Array(31).fill(0), 128];
  expect([...restoreRoadPatch(bytes, 0, 0)]).toEqual(expected);
  expect(() => restoreRoadPatch(Uint8Array.of(255, 255, 255, 255, 1), 0, 0)).toThrow(/size/);
  expect(restoreRoadPatch(Uint8Array.of(0, 0, 0, 0, 0), 0, 0)).toHaveLength(0);
});
