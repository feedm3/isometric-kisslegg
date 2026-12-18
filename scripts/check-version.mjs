import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";

// The atlas ships stable versions. A task advances exactly one component.
export function checkVersion(base, version) {
  if (!/^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$/.test(base)) {
    throw Error(`Expected a stable base version, got ${base}`);
  }
  const [major, minor, patch] = base.split(".").map(Number);
  const next = [`${major}.${minor}.${patch + 1}`, `${major}.${minor + 1}.0`, `${major + 1}.0.0`];
  if (!next.includes(version)) {
    throw Error(`Found ${version} against ${base}. Expected one bump to ${next.join(" or ")}.`);
  }
}

function main() {
  const ref = process.argv[2];
  if (!ref || process.argv.length !== 3) throw Error("Usage: pnpm check:version <base-ref>");
  const git = (...args) => execFileSync("git", args, { encoding: "utf8" }).trim();
  const commit = git("rev-parse", "--verify", "--end-of-options", `${ref}^{commit}`);
  const base = JSON.parse(git("show", `${commit}:package.json`));
  const current = JSON.parse(readFileSync("package.json", "utf8"));
  checkVersion(base.version, current.version);
  console.log(`${ref} (${commit.slice(0, 8)}): ${base.version} → ${current.version}`);
}

if (import.meta.main) {
  try {
    main();
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
