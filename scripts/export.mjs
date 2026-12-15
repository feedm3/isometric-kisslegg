import { spawnSync } from "node:child_process";
import { createHash, randomUUID } from "node:crypto";
import { mkdirSync, readdirSync, readFileSync, renameSync, statSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { checkExport, measureExport, protectDocument } from "./export-checks.mjs";
import { headersFile } from "./hosting.mjs";
import { terrainCoverage } from "../src/lib/map-footprint.ts";
import atlas from "../src/data/atlas.json" with { type: "json" };
import footprint from "../src/data/footprint.json" with { type: "json" };

// Fingerprint filenames and contents together so an old manifest can never address
// new pixels or poses under its immutable URL. Keep the lookup proportional to
// the number of asset groups, independent of the number of tiles and route packs.
function digest(path) {
  const hash = createHash("sha256");
  if (statSync(path).isDirectory()) {
    for (const name of readdirSync(path).sort()) {
      hash.update(name).update("\0").update(digest(join(path, name)));
    }
  } else {
    hash.update(readFileSync(path));
  }
  return hash.digest("hex");
}
const groups = readdirSync("public/map").sort();
const versions = Object.fromEntries(
  groups.map((name) => [name, digest(join("public/map", name)).slice(0, 20)]),
);
// The renderer clips signed tiles against the curved outline. All survey
// images remain in public/ for the offline bakers. Keep the unaddressable
// part of Next's rectangular copy in the build directory, outside out/.
function publishRegionalTiles(source, target) {
  let skipped = 0;
  let bytes = 0;
  for (const zoom of readdirSync(source)) {
    const span = 256 * 2 ** (atlas.nativeZoom - Number(zoom));
    for (const column of readdirSync(join(source, zoom))) {
      const left = Number(column) * span;
      for (const filename of readdirSync(join(source, zoom, column))) {
        const top = Number.parseInt(filename, 10) * span;
        const path = join(source, zoom, column, filename);
        if (terrainCoverage(left, top, left + span, top + span) === "outside") {
          skipped++;
          bytes += statSync(path).size;
        } else {
          const directory = join(target, zoom, column);
          mkdirSync(directory, { recursive: true });
          renameSync(path, join(directory, filename));
        }
      }
    }
  }
  renameSync(source, join(".next", "outside-region"));
  console.log(`Outside the atlas: ${skipped} tiles, ${bytes} bytes omitted from deployment`);
}

const regionalHash = createHash("sha256").update(versions.region).update(JSON.stringify(footprint.terrain));
const published = { ...versions, region: regionalHash.digest("hex").slice(0, 20) };
const release = randomUUID();
const next = spawnSync(process.execPath, ["node_modules/next/dist/bin/next", "build"], {
  stdio: "inherit",
  env: { ...process.env, ATLAS_RELEASE: release, NEXT_PUBLIC_MAP_VERSIONS: JSON.stringify(published) },
});
if (next.error) throw next.error;
if (next.status !== 0) process.exit(next.status ?? 1);
for (const name of groups) {
  if (!digest(join("out/map", name)).startsWith(versions[name]))
    throw Error(`Map asset changed during build: ${name}`);
}
for (const name of groups) {
  const source = join("out/map", name);
  const target = join("out/_atlas", published[name], "map", name);
  mkdirSync(dirname(target), { recursive: true });
  if (name === "region") publishRegionalTiles(source, target);
  else renameSync(source, target);
}
writeFileSync("out/atlas-release.json", JSON.stringify({ release }) + "\n");
for (const name of readdirSync("out")) {
  if (!name.endsWith(".html")) continue;
  const path = join("out", name);
  writeFileSync(path, protectDocument(readFileSync(path, "utf8"), process.env.VERCEL_ENV));
}
// Cloudflare and Netlify read their header rules from the published directory.
writeFileSync("out/_headers", headersFile());
const totals = checkExport(measureExport("out"));
console.log(
  `Export: ${totals.files} files, ${totals.bytes} bytes, largest ${totals.largest.path} (${totals.largest.bytes} bytes)`,
);
