import { createHash } from "node:crypto";
import { mkdirSync, readdirSync, readFileSync, renameSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { bundleMember, bundlePart, deliveryGroup } from "../src/lib/map-bundle.ts";

export function packMembers(parts) {
  const header = Buffer.alloc(16);
  let end = header.length;
  for (let i = 0; i < 4; i++) {
    end += parts[i]?.length ?? 0;
    header.writeUInt32LE(end, i * 4);
  }
  return Buffer.concat([header, ...parts.filter(Boolean)]);
}

export function prepareBundles(tiles, opening) {
  const members = new Set();
  const bundles = new Map();
  function add(path) {
    const member = bundleMember(path);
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
  // A rural viewport often needs only one cell. Give those files smaller
  // cache groups without making visitors download neighbouring cells.
  const geometry = [...tiles].filter((path) => path.startsWith("regional-geometry/")).sort();
  for (const path of geometry) {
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
    versions,
    publish() {
      for (const path of geometry) {
        renameSync(join("out/map", path), destination(path));
      }
      for (const [path, bytes] of files) {
        writeFileSync(destination(path), bytes);
      }
      console.log(`Bundled ${members.size} map files into ${files.size} files`);
    },
  };
}
