import { readFileSync } from "node:fs";
import { gunzipSync } from "node:zlib";
import { expect, test } from "vitest";
import index from "../public/map/road-life/index.json";
import { packRoadPatch, packRoadSchedules } from "../scripts/road-packs.mjs";
import { decodeRoadSchedules } from "../src/lib/road-schedules";
import { restoreRoadPoses } from "../src/lib/sprite-poses";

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
  expect(bytes.subarray(maskStart).equals(original.subarray(maskStart))).toBe(true);
  restoreRoadPoses(bytes, start, header.poses);
  expect(bytes.equals(original)).toBe(true);
});

test("road columns cross signed position and unsigned sprite boundaries independently", () => {
  // (-1, 255, 65535) followed by (1, 256, 0), between header and mask bytes.
  const bytes = new Uint8Array([75, 255, 2, 255, 1, 255, 1, 0, 1, 255, 1, 255, 1, 94]);
  restoreRoadPoses(bytes, 1, 2);
  expect([...bytes]).toEqual([75, 255, 255, 255, 0, 255, 255, 1, 0, 0, 1, 0, 0, 94]);
  expect(() => restoreRoadPoses(bytes, 1, 3)).toThrow();
});
