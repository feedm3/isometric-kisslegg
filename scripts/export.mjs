import { spawnSync } from "node:child_process";
import { createHash, randomUUID } from "node:crypto";
import { mkdirSync, readdirSync, readFileSync, renameSync, statSync, writeFileSync } from "node:fs";
import { basename, dirname, join, relative, sep } from "node:path";
import { checkExport, measureExport, protectDocument } from "./export-checks.mjs";
import { offlineTraffic, unusedGuidePreviews, unusedVenueSheets } from "./legacy-map-assets.mjs";
import { prepareBundles, sharedModels } from "./map-bundles.mjs";
import { headersFile } from "./hosting.mjs";
import { prioritizeOpening } from "./opening.mjs";
import { unusedRailArt } from "./rail-art-delivery.mjs";
import { unusedRailMasks } from "./rail-mask-delivery.mjs";
import { prepareRoadPacks } from "./road-packs.mjs";
import { homeView, minimumZoom } from "../src/lib/home-view.ts";
import { sceneFolders } from "../src/lib/map-bundle.ts";
import { terrainCoverage } from "../src/lib/map-footprint.ts";
import { maximumTileZoom, tileSource } from "../src/lib/map-tile-source.ts";
import catalog from "../data/places.json" with { type: "json" };
import atlas from "../src/data/atlas.json" with { type: "json" };
import footprint from "../src/data/footprint.json" with { type: "json" };
import geometry from "../src/data/geometry.json" with { type: "json" };
import tracks from "../src/data/network-tracks.json" with { type: "json" };

// Fingerprint filenames and contents together so an old manifest can never address
// new pixels or poses under its immutable URL. Keep the lookup proportional to
// the number of asset groups, independent of the number of tiles and route packs.
function digest(path, exclude, replacements) {
  const hash = createHash("sha256");
  const replacement = replacements?.get(path);
  if (replacement) {
    hash.update(replacement);
  } else if (statSync(path).isDirectory()) {
    const children = new Set(readdirSync(path));
    // The exported timetable can have more files than the offline source.
    for (const extra of replacements?.keys() ?? []) {
      if (dirname(extra) === path) children.add(basename(extra));
    }
    for (const name of [...children].sort()) {
      const child = join(path, name);
      if (exclude?.has(relative("public/map", child).split(sep).join("/"))) continue;
      hash.update(name).update("\0").update(digest(child, exclude, replacements));
    }
  } else {
    hash.update(readFileSync(path));
  }
  return hash.digest("hex");
}
const groups = readdirSync("public/map").sort().flatMap((name) =>
  sceneFolders.includes(name)
    ? readdirSync(join("public/map", name)).sort().map((id) => `${name}/${id}`)
    : [name],
);
const versions = Object.fromEntries(
  groups.map((name) => [name, digest(join("public/map", name)).slice(0, 20)]),
);
// Use the browser's tile selector, including the raster fallback for a failed
// geometry load. Above maximumTileZoom Leaflet magnifies this same grid.
function reachableTiles() {
  const paths = new Set(["regional-geometry/trees.pack"]);
  const [west, north, east, south] = footprint.bounds;
  for (let z = minimumZoom; z <= maximumTileZoom; z++) {
    const span = 256 * 2 ** (atlas.nativeZoom - z);
    for (let x = Math.floor(west / span); x < Math.ceil(east / span); x++) {
      for (let y = Math.floor(north / span); y < Math.ceil(south / span); y++) {
        const left = x * span;
        const top = y * span;
        if (terrainCoverage(left, top, left + span, top + span) === "outside") continue;
        const tile = tileSource({ x, y, z });
        paths.add(tile.path);
        if (tile.geometry) {
          const col = Math.floor(left / geometry.span);
          const row = Math.floor(top / geometry.span);
          paths.add(`regional-geometry/${col}/${row}.pack`);
        }
      }
    }
  }
  for (const [level, cells] of Object.entries(tracks)) {
    for (const cell of cells) paths.add(`network-tracks/${level}/${cell}.webp`);
  }
  return paths;
}

function setAside(key, folder) {
  const target = join(".next", folder, key);
  mkdirSync(dirname(target), { recursive: true });
  renameSync(join("out/map", key), target);
}

// Keep the full survey in public/ for offline bakers. The opening HTML paints
// its own patch before Leaflet starts, so preserve that entire town level.
function omitUnusedTiles(needed) {
  const opening = String(Math.round(homeView.zoom));
  let skipped = 0;
  let bytes = 0;
  const tileGroups = ["region", "inspection", "inspection-region", "regional-geometry", "network-tracks"];
  for (const group of groups) {
    if (!/^\d+$/.test(group) && !tileGroups.includes(group)) continue;
    const directory = join("out/map", group);
    for (const file of readdirSync(directory, { recursive: true, withFileTypes: true })) {
      if (!file.isFile()) continue;
      const path = join(file.parentPath, file.name);
      const key = relative("out/map", path).split(sep).join("/");
      if (needed.delete(key) || group === opening) continue;
      skipped++;
      bytes += statSync(path).size;
      setAside(key, "unused-tiles");
    }
  }
  if (needed.size) throw Error(`Missing atlas tiles: ${[...needed].slice(0, 5).join(", ")}`);
  console.log(`Unused tiles: ${skipped} files, ${bytes} bytes omitted from deployment`);
}

const needed = reachableTiles();
const bundles = prepareBundles(needed, Math.round(homeView.zoom));
for (const key of Object.keys(bundles.versions)) {
  if (key in versions) throw Error(`Overlapping map version group: ${key}`);
}
const published = { ...versions, ...bundles.versions };
// Legacy food hashes still open the map at the venue. The retired restaurant
// directory's standalone map crops can stay with the offline survey.
const retiredCrops = catalog.filter(({ group }) => group === "food").map(({ id }) => `${id}.webp`);
const legacyFiles = new Set([
  ...retiredCrops, ...offlineTraffic(), ...unusedGuidePreviews(), ...unusedVenueSheets(),
]);
// The region replaces the entire town level zero. All reachable files
// in the other directories are fingerprinted and moved by prepareBundles.
// Keep the full source checksums for the copy audit below.
for (const name of ["0", "5", "inspection", "inspection-region", "region", "regional-geometry", "network-tracks"]) {
  delete published[name];
}
const roads = prepareRoadPacks();
published["road-life"] = digest("public/map/road-life", undefined, roads).slice(0, 20);
// Keep the full source checksums above for the copy check. Version the
// remaining base art separately so a new heading doesn't expire every pose.
for (const name of ["cycling-art", "concrete-works"]) {
  published[name] = digest(join("public/map", name), bundles.members).slice(0, 20);
}
const models = sharedModels();
const unusedMasks = unusedRailMasks();
const unusedArt = unusedRailArt(models);
// Some cab headings are shared, others are unreachable. Fingerprint each
// folder once, excluding both sets even when they affect the same train.
const unused = new Set([...unusedMasks, ...unusedArt]);
for (const path of legacyFiles) {
  if (path.includes("/")) unused.add(path);
  else delete published[path];
}
const omitted = new Set([...models.omitted, ...unused]);
for (const name of new Set(Array.from(omitted, (path) => path.split("/")[0]))) {
  published[name] = digest(join("public/map", name), omitted).slice(0, 20);
}
const release = randomUUID();
const next = spawnSync(process.execPath, ["node_modules/next/dist/bin/next", "build"], {
  stdio: "inherit",
  env: {
    ...process.env,
    ATLAS_RELEASE: release,
    NEXT_PUBLIC_MAP_VERSIONS: JSON.stringify(published),
    NEXT_PUBLIC_MAP_CATALOG: JSON.stringify(
      catalog.map((place) => place.group === "food" ? { id: place.id, group: place.group } : place),
    ),
    NEXT_PUBLIC_MAP_TILE_PAIRS: JSON.stringify(bundles.pairs),
    NEXT_PUBLIC_MAP_SHARED_MODELS: JSON.stringify(models.aliases),
  },
});
if (next.error) throw next.error;
if (next.status !== 0) process.exit(next.status ?? 1);
for (const name of groups) {
  if (!digest(join("out/map", name)).startsWith(versions[name]))
    throw Error(`Map asset changed during build: ${name}`);
}
omitUnusedTiles(needed);
for (const path of unused) setAside(path, "unused-tiles");
console.log(`Offline survey and preview assets: ${legacyFiles.size} files omitted`);
console.log(`Unused train assets: ${unusedMasks.size} mask pages and ${unusedArt.size} headings`);
for (const [path, bytes] of roads) writeFileSync(join("out", relative("public", path)), bytes);
for (const path of [...bundles.members, ...models.omitted]) setAside(path, "bundled");
console.log(`Shared ${models.omitted.size} identical model images`);
bundles.publish();
for (const name of groups) {
  const source = join("out/map", name);
  if (legacyFiles.has(name)) {
    setAside(name, "unused-tiles");
    continue;
  }
  if (!(name in published)) {
    const remaining = readdirSync(source, { recursive: true, withFileTypes: true })
      .find((file) => file.isFile());
    if (remaining) throw Error(`Unversioned atlas file: ${join(remaining.parentPath, remaining.name)}`);
    continue;
  }
  const target = join("out/_atlas", published[name], "map", name);
  mkdirSync(dirname(target), { recursive: true });
  renameSync(source, target);
}
writeFileSync("out/atlas-release.json", JSON.stringify({ release }) + "\n");
for (const name of readdirSync("out")) {
  if (!name.endsWith(".html")) continue;
  const path = join("out", name);
  const html = readFileSync(path, "utf8");
  const document = name === "index.html"
    ? protectDocument(prioritizeOpening(html, published), process.env.ATLAS_WEB_ANALYTICS_TOKEN)
    : protectDocument(html);
  writeFileSync(path, document);
}
// Cloudflare Pages reads header rules from the published directory.
writeFileSync("out/_headers", headersFile());
const totals = checkExport(measureExport("out"));
console.log(
  `Export: ${totals.files} files, ${totals.bytes} bytes, largest ${totals.largest.path} (${totals.largest.bytes} bytes)`,
);
