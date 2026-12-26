import { readFileSync } from "node:fs";
import { gunzipSync } from "node:zlib";
import { expect, test } from "vitest";
import index from "../public/map/road-life/index.json";
import { packRoadPatch } from "../scripts/road-packs.mjs";
import { restoreRoadPoses } from "../src/lib/sprite-poses";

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
