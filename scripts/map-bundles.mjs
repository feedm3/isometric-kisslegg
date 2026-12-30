import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readdirSync, readFileSync, renameSync, statSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { bundleMember, bundlePart, deliveryGroup, surveyPair } from "../src/lib/map-bundle.ts";

// Each baker keeps self-contained output. Share a whole family of model
// images only if every heading has a byte-identical counterpart. A new
// outfit or a change to just one cab automatically restores separate files.
export function sharedModels() {
  const aliases = [];
  const omitted = new Set();
  for (const [from, to] of [
    ["zellersee-runde/models/", "burgermoos/models/"],
    ["wiesengaenger/models/", "burgermoos/models/"],
    ["vehicle-art/bodo-0-", "vehicle-art/bodo-1-"],
  ]) {
    const folder = from.slice(0, from.lastIndexOf("/") + 1);
    const images = readdirSync(join("public/map", folder))
      .map((file) => folder + file)
      .filter((path) => path.startsWith(from) && path.endsWith(".webp"));
    if (!images.length || !images.every((path) => {
      const target = join("public/map", to + path.slice(from.length));
      return existsSync(target) && readFileSync(target).equals(readFileSync(join("public/map", path)));
    })) continue;
    aliases.push([from, to]);
    for (const path of images) omitted.add(path);
  }
  return { aliases, omitted };
}

export function packMembers(parts) {
  const header = Buffer.alloc(16);
  let end = header.length;
  for (let i = 0; i < 4; i++) {
    end += parts[i]?.length ?? 0;
    header.writeUInt32LE(end, i * 4);
  }
  return Buffer.concat([header, ...parts.filter(Boolean)]);
}

// Cap the cost of the unused neighbour on either edge of a viewport.
// A zoom-six bitmap fills four grid squares and needs the tightest cap.
function neighbourLimit(tile) {
  if (tile.startsWith("5/")) return 14.5 * 1024;
  return /^(region\/3|inspection-region\/5)\//.test(tile) ? 10240 : 6144;
}

export function selectPairs(tiles, size) {
  const masks = {};
  for (const tile of tiles) {
    const pair = surveyPair(tile);
    if (!pair || pair.slot !== 0) continue;
    const next = tile.replace(/-?\d+\.webp$/, (y) => `${Number.parseInt(y, 10) + 1}.webp`);
    const limit = neighbourLimit(tile);
    if (tiles.has(next) && size(tile) <= limit && size(next) <= limit) {
      const columns = (masks[pair.key] ??= {});
      columns[pair.column] = (columns[pair.column] ?? 0) | pair.bit;
    }
  }
  return masks;
}

export function prepareBundles(tiles, opening) {
  const members = new Set();
  const bundles = new Map();
  const pairs = selectPairs(tiles, (path) => statSync(join("public/map", path)).size);
  function add(path) {
    const member = bundleMember(path, pairs);
    if (!member) return;
    if (path.startsWith(`${opening}/`)) throw Error("The opening map needs individual tiles");
    members.add(path);
    if (!bundles.has(member.path)) bundles.set(member.path, []);
    const parts = bundles.get(member.path);
    if (parts[member.slot]) throw Error(`Duplicate bundle slot: ${path}`);
    parts[member.slot] = readFileSync(join("public/map", path));
  }
  for (const tile of tiles) add(tile);
  for (const folder of ["concrete-works/models", "cycling-art"]) {
    for (const name of readdirSync(join("public/map", folder))) add(`${folder}/${name}`);
  }
  const hashes = new Map();
  function fingerprint(path, bytes) {
    const group = deliveryGroup(path);
    if (!group) throw Error(`Missing cache group for ${path}`);
    if (!hashes.has(group)) hashes.set(group, createHash("sha256"));
    hashes.get(group).update(path).update("\0").update(bytes);
  }
  const files = new Map();
  for (const path of [...bundles.keys()].sort()) {
    const parts = bundles.get(path);
    const bytes = packMembers(parts);
    const buffer = bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.length);
    parts.forEach((part, slot) => {
      if (!part.equals(bundlePart(buffer, slot))) throw Error(`Bundle mismatch: ${path}`);
    });
    fingerprint(path, bytes);
    files.set(path, bytes);
  }
  // Fingerprint only the reachable, individually served members of each
  // strip. The raw survey in public/ also contains hidden and off-map tiles.
  const singles = [...tiles].filter((path) => !members.has(path) && deliveryGroup(path)).sort();
  for (const path of singles) {
    fingerprint(path, readFileSync(join("public/map", path)));
  }
  const versions = Object.fromEntries(
    [...hashes].map(([key, hash]) => [key, hash.digest("hex").slice(0, 20)]),
  );
  function destination(path) {
    const target = join("out/_atlas", versions[deliveryGroup(path)], "map", path);
    mkdirSync(dirname(target), { recursive: true });
    return target;
  }
  return {
    members,
    pairs,
    versions,
    publish() {
      for (const path of singles) {
        renameSync(join("out/map", path), destination(path));
      }
      for (const [path, bytes] of files) {
        writeFileSync(destination(path), bytes);
      }
      console.log(`Bundled ${members.size} map files into ${files.size} files`);
    },
  };
}
