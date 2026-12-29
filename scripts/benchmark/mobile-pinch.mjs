import { spawn } from "node:child_process";
import { once } from "node:events";
import { stat, writeFile } from "node:fs/promises";
import { join } from "node:path";
import { createInterface } from "node:readline";
import { chromium, devices, webkit } from "@playwright/test";

// Run with pnpm review:run node scripts/benchmark/mobile-pinch.mjs [webkit|chromium] [scene].
const engine = process.argv[2] ?? "webkit";
const selectedScene = process.argv[3];
const repeats = Number(process.env.BENCH_REPEAT ?? 3);
const tracing = process.env.BENCH_TRACE === "1";
if (tracing && (engine !== "chromium" || !process.env.ATLAS_REVIEW_DIR))
  throw Error("BENCH_TRACE=1 requires Chromium and pnpm review:run");
if (!["webkit", "chromium"].includes(engine) || !Number.isInteger(repeats) || repeats < 1)
  throw Error("Choose webkit or chromium and a positive integer BENCH_REPEAT");
const scenarios = [
  ["glasfaser", "3519,1423,6", "canvas.fibre-works", 37.5],
  ["achweg", "2210,1562,4", "canvas.achweg-party", 150, 37.5],
  ["park", "1941,1051,5.5", ".party-guest", 30],
  ["station", "1046,-89,6", ".train-car", 17],
  ["school", "3147,879,6", ".schoolyard-person", 17],
  ["road", "8190,5290,6", ".road-vehicle", 17],
  ["dinosaurs", "-5015,-957,6", 'canvas[data-route="t-rex"]', 37.5],
];
if (selectedScene && !scenarios.some(([name]) => name === selectedScene)) {
  throw Error(`Unknown scene: ${selectedScene}`);
}
const device = engine === "webkit" ? "iPhone 13" : "Pixel 7";
const preview = spawn(process.execPath, ["scripts/preview.mjs"], {
  env: { ...process.env, ATLAS_PREVIEW_PORT: "0" },
  stdio: ["ignore", "pipe", "inherit"],
});
const lines = createInterface({ input: preview.stdout });
let browser;
try {
  const [line] = await Promise.race([
    once(lines, "line"),
    once(preview, "exit").then(() => {
      throw Error("Preview failed");
    }),
  ]);
  const origin = line.match(/http:\/\/127\.0\.0\.1:\d+/)?.[0];
  if (!origin) throw Error(line);
  browser = await (engine === "webkit" ? webkit : chromium).launch();
  console.log(engine, browser.version(), device, "trials", repeats);
  for (const [name, view, selector, radius, startRadius = 150] of scenarios) {
    if (selectedScene && selectedScene !== name) continue;
    const trials = [];
    for (let i = 0; i < repeats; i++) {
      const page = await browser.newPage({ ...devices[device], reducedMotion: "no-preference" });
      try {
        const cdp = engine === "chromium" ? await page.context().newCDPSession(page) : null;
        if (cdp) {
          await cdp.send("Emulation.setCPUThrottlingRate", { rate: 4 });
        }
        // Start each trial on the same poses. Let the atlas clock advance normally during the gesture.
        await page.addInitScript(() => {
          performance.setResourceTimingBufferSize(5000);
          Date.now = () =>
            Date.UTC(2026, 0, 1, 10) +
            (window.pinchStart ? Math.floor(performance.now() - window.pinchStart) : 0);
        });
        const errors = [];
        page.on("pageerror", (e) => errors.push(e.message));
        page.on("response", (response) => {
          if (response.status() >= 400 && response.url().startsWith(origin))
            errors.push(response.url());
        });
        await page.goto(`${origin}/?view=${view}`);
        await page.locator(`${selector}:visible`).first().waitFor();
        await page.waitForLoadState("networkidle");
        if (!i) console.log(name, await page.locator(".atlas-version").textContent());
        const events = [];
        if (tracing) {
          cdp.on("Tracing.dataCollected", ({ value }) => events.push(...value));
          await cdp.send("Tracing.start", {
            categories:
              "toplevel,devtools.timeline,blink.user_timing,disabled-by-default-v8.cpu_profiler,disabled-by-default-devtools.timeline",
          });
        }
        const metrics = await page.locator(".map-canvas").evaluate(pinch, [startRadius, radius]);
        if (tracing) {
          const done = once(cdp, "Tracing.tracingComplete");
          await cdp.send("Tracing.end");
          await done;
          await writeFile(
            join(process.env.ATLAS_REVIEW_DIR, `${name}-${i}.json`),
            JSON.stringify({ traceEvents: events, metrics }),
          );
        }
        await page.waitForLoadState("networkidle");
        const zoom = Number(new URL(page.url()).searchParams.get("view")?.split(",")[2]);
        const target = Math.round((Number(view.split(",")[2]) + Math.log2(radius / startRadius)) * 4) / 4;
        if (zoom !== target) throw Error(`Expected zoom ${target}, got ${zoom}`);
        if (errors.length) throw Error(errors.join("\n"));
        const resources = await page.evaluate(() =>
          performance
            .getEntriesByType("resource")
            .map(({ name, transferSize }) => ({ path: new URL(name).pathname, transferSize }))
            .filter(({ path }) => path.includes("/map/")),
        );
        const paths = resources.map(({ path }) => path);
        const transfers = resources.filter(({ transferSize }) => transferSize > 0);
        const files = await Promise.all(paths.map((path) => stat(`out${path}`)));
        const actorDetail = /\/map\/(party-detail|schoolyard-close|vehicle-art|encounters\/wald-dinos)\//;
        const kib = (keep) =>
          Math.round(
            files.reduce((sum, file, index) => sum + (keep(paths[index]) ? file.size : 0), 0) /
              1024,
          );
        trials.push({
          ...metrics,
          mapRequests: paths.length,
          mapKiB: kib(() => true),
          networkRequests: transfers.length,
          transferKiB: Math.round(
            transfers.reduce((sum, item) => sum + item.transferSize, 0) / 1024,
          ),
          detailRequests: paths.filter((path) => actorDetail.test(path)).length,
          detailKiB: kib((path) => actorDetail.test(path)),
        });
      } finally {
        await page.close();
      }
    }
    const median = Object.fromEntries(
      Object.keys(trials[0])
        .filter((key) => typeof trials[0][key] === "number")
        .map((key) => [
          key,
          trials.map((trial) => trial[key]).sort((a, b) => a - b)[Math.floor(repeats / 2)],
        ]),
    );
    console.log(JSON.stringify({ name, traced: tracing, trials, median }));
  }
} finally {
  await browser?.close();
  preview.kill();
}

async function pinch(map, [startRadius, endRadius]) {
  const pane = map.querySelector(".leaflet-traffic-pane");
  const box = map.getBoundingClientRect();
  const touch = (type, radius) => {
    const touches = radius
      ? [-1, 1].map((side, identifier) => ({
          target: map,
          identifier,
          clientX: box.x + box.width / 2 + side * radius,
          clientY: box.y + box.height / 2,
        }))
      : [];
    map.dispatchEvent(
      Object.assign(new Event(type, { bubbles: true, cancelable: true }), {
        touches,
        targetTouches: touches,
        changedTouches: touches,
      }),
    );
  };
  let draws = 0;
  let drawPixels = 0;
  const proto = CanvasRenderingContext2D.prototype;
  for (const op of ["drawImage", "putImageData"]) {
    const original = proto[op];
    proto[op] = function (...args) {
      if (pane.contains(this.canvas)) {
        draws++;
        drawPixels += this.canvas.width * this.canvas.height;
      }
      return original.apply(this, args);
    };
  }
  const backing = () => {
    let bytes = 0;
    for (const canvas of pane.querySelectorAll("canvas")) bytes += canvas.width * canvas.height * 4;
    return Math.round(bytes / 104857.6) / 10;
  };
  const initialMiB = backing();
  let peakMiB = initialMiB;
  const gaps = [];
  const phases = {};
  let phase = "move";
  let worst = { ms: 0 };
  let previous = await new Promise(requestAnimationFrame);
  const frame = async () => {
    const now = await new Promise(requestAnimationFrame);
    const gap = now - previous;
    gaps.push(gap);
    phases[phase] = Math.max(phases[phase] ?? 0, gap);
    if (gap > worst.ms)
      worst = { ms: gap, phase, afterStart: Math.round(previous - window.pinchStart) };
    previous = now;
    peakMiB = Math.max(peakMiB, backing());
  };
  performance.clearResourceTimings();
  window.pinchStart = performance.now();
  performance.mark("pinch-start");
  touch("touchstart", startRadius);
  for (let i = 1; i <= 18; i++) {
    performance.mark(`pinch-move-${i}`);
    touch("touchmove", startRadius * (endRadius / startRadius) ** (i / 18));
    await frame();
  }
  const hold = performance.now();
  phase = "hold";
  performance.mark("pinch-hold");
  while (performance.now() - hold < 300) await frame();
  phase = "release";
  performance.mark("pinch-release");
  touch("touchend", 0);
  const release = performance.now();
  while (performance.now() - release < 600) await frame();
  if (map.querySelector(".leaflet-zoom-anim")) throw Error("Pinch did not settle");
  const ordered = gaps.sort((a, b) => a - b);
  return {
    frames: gaps.length,
    p95: +ordered[Math.ceil(ordered.length * 0.95) - 1].toFixed(1),
    max: +ordered.at(-1).toFixed(1),
    over33: gaps.filter((ms) => ms > 33.4).length,
    initialMiB,
    peakMiB,
    finalMiB: backing(),
    draws,
    drawMP: Math.round(drawPixels / 100000) / 10,
    moveMax: +phases.move.toFixed(1),
    holdMax: +phases.hold.toFixed(1),
    releaseMax: +phases.release.toFixed(1),
    worst,
  };
}
