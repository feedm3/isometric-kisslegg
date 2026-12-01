import { spawnSync } from "node:child_process";
import { createHash, randomUUID } from "node:crypto";
import { mkdirSync, readdirSync, readFileSync, renameSync, statSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";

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
const release = randomUUID();
const next = spawnSync(process.execPath, ["node_modules/next/dist/bin/next", "build"], {
  stdio: "inherit",
  env: { ...process.env, ATLAS_RELEASE: release, NEXT_PUBLIC_MAP_VERSIONS: JSON.stringify(versions) },
});
if (next.error) throw next.error;
if (next.status !== 0) process.exit(next.status ?? 1);
for (const name of groups) {
  if (!digest(join("out/map", name)).startsWith(versions[name]))
    throw Error(`Map asset changed during build: ${name}`);
}
for (const name of groups) {
  const source = join("out/map", name);
  const target = join("out/_atlas", versions[name], "map", name);
  mkdirSync(dirname(target), { recursive: true });
  renameSync(source, target);
}
writeFileSync("out/atlas-release.json", JSON.stringify({ release }) + "\n");
