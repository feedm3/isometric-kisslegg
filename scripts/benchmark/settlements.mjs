// Sweep the full illustrated footprint on a static export, one cold context per view.
// pnpm review:run node scripts/benchmark/settlements.mjs [desktop|webkit|chromium]
import { spawn } from "node:child_process";
import { once } from "node:events";
import { writeFile } from "node:fs/promises";
import { join } from "node:path";
import { chromium, devices, webkit } from "@playwright/test";
import { containsPoint } from "../../src/lib/map-footprint.ts";
import settlements from "../../src/data/settlements.json" with { type: "json" };

const profile = process.argv[2] || "desktop";
const dir = process.env.ATLAS_REVIEW_DIR;
// Fix only wall time. Motion, loading timers and performance.now still run.
const phase = process.env.ATLAS_PHASE === undefined ? undefined : Number(process.env.ATLAS_PHASE);
if (phase !== undefined && !(phase >= 0 && phase < 720))
  throw Error("ATLAS_PHASE must be a loop second in [0, 720)");
if (!dir || !["desktop", "webkit", "chromium"].includes(profile))
  throw Error("Run in review:run and choose desktop, webkit or chromium");
const cameras = [
  ["Start", ""],
  ["Gesamtkarte", "#region"],
  ["Lautersee-Ufer", "?view=904,5805,3.15"],
  ["Wiesenrand", "?view=3070,1690,5"],
  ["Wohngebiet", "?view=3600,600,5"],
  ["West", "?view=1200,800,4.75"],
  ["Süden", "?view=3200,2600,4.75"],
  ["Ost", "?view=2600,1200,5"],
  ["Fluss", "?view=662,1035,6"],
  ["Bahnhof", "?view=1046,-89,5"],
  ["Hof", "?view=-4905,4740,6"],
  ["Schlosspark", "?view=1941,1051,5.5"],
  ...settlements
    .filter(({ point }) => containsPoint(...point))
    .sort((a, b) => a.point[1] - b.point[1])
    .map(({ name, point }) => [
      name,
      `?view=${point.join(",")},${profile === "desktop" ? 4 : 4.5}`,
    ]),
];
const preview = spawn(process.execPath, ["scripts/preview.mjs"], {
  env: { ...process.env, ATLAS_PREVIEW_PORT: "0" },
  stdio: ["ignore", "pipe", "inherit"],
});
const results = [];
let browser;
try {
  const [msg] = await once(preview.stdout, "data");
  const url = msg.toString().trim().split(" ").at(-1);
  browser = await (profile === "webkit" ? webkit : chromium).launch();
  const options =
    profile === "desktop"
      ? { viewport: { width: 1400, height: 900 } }
      : devices[profile === "webkit" ? "iPhone 13" : "Pixel 7"];
  for (const [name, path] of cameras.filter(
    ([label]) => !process.env.ATLAS_VIEWS || process.env.ATLAS_VIEWS.split(",").includes(label),
  )) {
    const page = await browser.newPage({ ...options, reducedMotion: "reduce" });
    try {
      if (phase !== undefined) {
        const time = Date.UTC(2026, 0, 1, 10) + Math.round(phase * 1000);
        await page.addInitScript((instant) => {
          Date.now = () => instant;
        }, time);
      }
      const issues = [],
        assets = new Map();
      page.on("pageerror", (error) => issues.push(error.message));
      page.on("response", (response) => {
        const file = new URL(response.url()).pathname;
        if (response.status() >= 400) issues.push(file);
        if (file.includes("/map/"))
          assets.set(file.split("/map/")[1], Number(response.headers()["content-length"]));
      });
      await page.goto(url + "/" + path);
      await page.locator(".leaflet-tile-loaded").first().waitFor({ state: "attached" });
      await page.waitForLoadState("networkidle");
      // A quiet network can still leave regional tiles waiting for the GPU.
      await page.waitForFunction(
        () => !document.querySelector(".leaflet-tile:not(.leaflet-tile-loaded)"),
      );
      const stats = await page.evaluate(() => {
        const entries = performance
          .getEntriesByType("resource")
          .filter((e) => e.name.includes("/map/"));
        return {
          version: document.querySelector(".atlas-version")?.textContent,
          tiles: document.querySelectorAll(".leaflet-tile-loaded").length,
          geometry: document.querySelectorAll(".leaflet-tile-loaded canvas.regional-detail").length,
          lastMapResponse: Math.round(Math.max(...entries.map((e) => e.responseEnd))),
        };
      });
      const bytes = [...assets.values()].reduce((a, b) => a + b, 0);
      if (
        !stats.tiles ||
        !stats.version ||
        !Number.isFinite(stats.lastMapResponse) ||
        !bytes ||
        issues.length
      ) {
        throw Error(JSON.stringify({ name, stats, issues }));
      }
      results.push({
        name,
        path,
        phase,
        ...stats,
        bytes,
        files: assets.size,
        assets: Object.fromEntries(assets),
      });
      console.log(name, bytes, assets.size, stats.geometry);
      if (profile === "desktop")
        await page.screenshot({
          path: join(dir, name + ".jpg"),
          type: "jpeg",
          quality: 91,
          scale: "css",
        });
    } finally {
      await page.close();
    }
  }
  await writeFile(join(dir, profile + ".json"), JSON.stringify(results));
} finally {
  await browser?.close();
  preview.kill();
}
