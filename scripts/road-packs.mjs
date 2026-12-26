import { readFileSync } from "node:fs";
import { join } from "node:path";
import { gunzipSync, gzipSync } from "node:zlib";
import { restoreRoadPoses } from "../src/lib/sprite-poses.ts";

// Nearby poses have similar positions and headings. Let gzip see those
// runs together, without changing the source format used by the road baker.
export function packRoadPatch(source) {
  const original = gunzipSync(source);
  const start = 4 + original.readUInt32LE(0);
  const { poses } = JSON.parse(original.toString("utf8", 4, start));
  if (!Number.isSafeInteger(poses) || poses < 0 || start + poses * 6 > original.length)
    throw Error("Invalid road pose count");
  const packed = Buffer.from(original);
  for (let column = 0; column < 6; column++) {
    let previous = 0;
    for (let row = 0; row < poses; row++) {
      const current = original[start + row * 6 + column];
      packed[start + column * poses + row] = current - previous;
      previous = current;
    }
  }
  const result = gzipSync(packed, { level: 9 });
  const check = gunzipSync(result);
  restoreRoadPoses(check, start, poses);
  if (!original.equals(check)) throw Error("Road patch did not round-trip");
  return result;
}

export function prepareRoadPacks() {
  const folder = "public/map/road-life";
  const index = JSON.parse(readFileSync(join(folder, "index.json"), "utf8"));
  const files = new Map();
  let saved = 0;
  for (const [id] of index.patches) {
    const name = `${id}.pack`;
    const source = readFileSync(join(folder, name));
    const packed = packRoadPatch(source);
    files.set(join(folder, name), packed);
    saved += source.length - packed.length;
  }
  files.set(join(folder, "index.json"), Buffer.from(JSON.stringify({ ...index, poseColumns: true })));
  console.log(`Road patches: ${index.patches.length} verified, ${saved} bytes saved`);
  return files;
}
