import { spawn } from "node:child_process";
import { once } from "node:events";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { basename, dirname, resolve } from "node:path";
import { createInterface } from "node:readline";
import { setTimeout as delay } from "node:timers/promises";
import { chromium, devices, webkit } from "@playwright/test";

// Run from the checkout. The named directory must contain a production export called "out".
const [exportDir, label, scenario = "district", engine = "chromium"] = process.argv.slice(2);
if (!exportDir || basename(exportDir) !== "out" || !/^[\w-]+$/.test(label ?? "")) {
  throw Error(
    "Usage: node scripts/benchmark/neighbourhood.mjs path/to/out label [district|party|follow|stress|opening|revisit|town|village] [chromium|webkit]",
  );
}
const scenarios = {
  opening: "/",
  district: "/?view=970,895,3.5",
  town: "/?view=1190,354,4",
  village: "/?view=7693,3134,4",
  party: "/?view=717,981,5",
  follow: "/#grosse-landpartie",
  revisit: "/#gartenfest",
  stress: "/?view=717,981,5",
};
if (!Object.hasOwn(scenarios, scenario) || !["chromium", "webkit"].includes(engine))
  throw Error("Unknown profile");
const repeat = Number(process.env.BENCH_REPEAT ?? 3);
const sampleMs = Number(process.env.BENCH_SAMPLE_MS ?? 6000);
const constrained = process.env.BENCH_LOW_END === "1";
const touchScenario = ["district", "town", "village"].includes(scenario);
if (constrained && engine !== "chromium") throw Error("The constrained profile requires Chromium");
const extra = Number(process.env.BENCH_EXTRA ?? 10);
const residentSelector = "canvas.neighbourhood-resident";
const carSelector = "canvas.resident-drive[role=button]";
const resultDir = resolve(process.env.ATLAS_REVIEW_DIR ?? ".cache/neighbourhood-mobile");
await mkdir(resultDir, { recursive: true });
const exportPath = resolve(exportDir);
const release = JSON.parse(
  await readFile(resolve(exportPath, "atlas-release.json"), "utf8"),
).release;
const preview = spawn(process.execPath, [resolve("scripts/preview.mjs")], {
  env: { ...process.env, ATLAS_PREVIEW_PORT: "0" },
  cwd: dirname(exportPath),
  stdio: ["ignore", "pipe", "inherit"],
});
const lines = createInterface({ input: preview.stdout });
const exited = once(preview, "exit").then(([code]) => {
  throw Error(`Preview exited ${code}`);
});
const ready = once(lines, "line").then(([line]) => {
  const match = /Atlas preview at (http:\/\/127\.0\.0\.1:\d+)/.exec(line);
  if (!match) throw Error(line);
  return match[1];
});
const result = {
  label,
  scenario,
  engine,
  release,
  repeat,
  sampleMs,
  extra: scenario === "stress" ? extra : 0,
  constrained,
  trials: [],
};
let browser;
try {
  const origin = await Promise.race([ready, exited]);
  const hasCDP = engine === "chromium";
  browser = hasCDP
    ? await chromium.launch({
        channel: process.env.PLAYWRIGHT_CHROME_CHANNEL ?? "chrome",
        args: constrained ? ["--force-gpu-mem-available-mb=64"] : [],
      })
    : await webkit.launch();
  result.browser = browser.version();
  result.device = hasCDP ? "Pixel 7" : "iPhone 13";
  result.cpuRate = constrained ? 6 : hasCDP ? 4 : 1;
  result.page = scenarios[scenario];
  for (let trial = 0; trial < repeat; trial++) {
    const context = await browser.newContext({
      ...devices[result.device],
      reducedMotion: "no-preference",
    });
    await context.addInitScript(() => performance.setResourceTimingBufferSize(10000));
    const page = await context.newPage();
    if (constrained) {
      page.setDefaultNavigationTimeout(90_000);
      await page.addInitScript(() => {
        let previous;
        window.coldDisplay = [];
        function frame(time) {
          if (!window.coldDisplay) return;
          if (previous !== undefined) window.coldDisplay.push(time - previous);
          previous = time;
          requestAnimationFrame(frame);
        }
        requestAnimationFrame(frame);
      });
    }
    const cdp = hasCDP ? await context.newCDPSession(page) : null;
    if (cdp) {
      await cdp.send("Emulation.setCPUThrottlingRate", { rate: result.cpuRate });
      await cdp.send("Performance.enable");
      if (constrained) {
        await cdp.send("Network.enable");
        await cdp.send("Network.emulateNetworkConditions", {
          offline: false,
          latency: 100,
          downloadThroughput: 375000,
          uploadThroughput: 125000,
        });
      }
    }
    const errors = [];
    page.on("pageerror", (error) => errors.push(error.message));
    page.on("response", (response) => {
      if (response.status() >= 400 && new URL(response.url()).origin === origin)
        errors.push(`${response.status()} ${response.url()}`);
    });
    try {
      const url = new URL(result.page, origin).href;
      await page.goto(url, { waitUntil: "domcontentloaded" });
      if (constrained && touchScenario) {
        await page.locator(".map-canvas.leaflet-container").waitFor();
        await drag(cdp, 1);
        await drag(cdp, -1);
      }
      await waitForMap(page);
      if (scenario === "follow")
        await page.locator(carSelector).first().waitFor({ state: "attached" });
      if (scenario === "stress") await installExtraSprites(page, residentSelector, extra);
      const cold = await sceneState(page);
      if (constrained) {
        const intervals = await page.evaluate(() => {
          const times = window.coldDisplay;
          window.coldDisplay = undefined;
          return times;
        });
        cold.cadence = frameCadence(intervals);
      }
      if (scenario === "follow" && !cold.tracked) throw Error("Follow camera is inactive");
      if (scenario === "stress" && cold.stress !== extra)
        throw Error("Extra scenes are outside the viewport");
      // Long runs also witness the published follow target once per second throughout the trip.
      if (scenario === "follow" && sampleMs >= 60_000) {
        await page.evaluate(() => {
          const id = location.hash.slice(1);
          const map = document.querySelector(".map-canvas");
          window.followWitnesses = [];
          function witness() {
            const car = document.querySelector(`canvas.resident-drive[data-route="${id}"]`);
            const box = car?.getBoundingClientRect();
            const view = map.getBoundingClientRect();
            const offset =
              box &&
              Math.hypot(
                (box.left + box.right - view.left - view.right) / 2,
                (box.top + box.bottom - view.top - view.bottom) / 2,
              );
            window.followWitnesses.push({
              seconds: Math.round(performance.now() / 1000),
              status: document.querySelector(".drive-follow [role=status] span")?.textContent,
              offset: car?.checkVisibility() ? offset : null,
              position: car?.style.transform,
            });
          }
          witness();
          window.followTimer = setInterval(witness, 1000);
        });
      }
      const timing = await sample(page, cdp, touchScenario && hasCDP);
      if (scenario === "follow" && sampleMs >= 60_000) {
        timing.follow = await page.evaluate(() => {
          clearInterval(window.followTimer);
          return window.followWitnesses;
        });
      }
      const returns = [];
      if (scenario === "revisit") {
        for (let visit = 0; visit < 6; visit++) {
          await page.evaluate(() => {
            location.hash = "segelflug";
          });
          await page.locator(".sailplane:visible").first().waitFor();
          await page.waitForLoadState("networkidle");
          await page.evaluate(() => {
            location.hash = "gartenfest";
          });
          await page
            .locator("canvas.neighbourhood-resident[data-route^='gartenfest-']:visible")
            .first()
            .waitFor();
          await page.waitForLoadState("networkidle");
          const state = await sceneState(page);
          returns.push({
            canvases: state.canvases,
            canvasBackingBytes: state.canvasBackingBytes,
            transferred: state.network.transferred,
          });
        }
      }
      const after = await sceneState(page);
      if (trial === 0)
        await page.screenshot({ path: resolve(resultDir, `${label}-${scenario}-${engine}.png`) });
      // A fresh document in the same context uses the production HTTP cache without a forced reload.
      const warmPage = await context.newPage();
      await page.close();
      await warmPage.goto(url, { waitUntil: "domcontentloaded" });
      await waitForMap(warmPage);
      const warm = await sceneState(warmPage);
      if (errors.length) throw Error(errors.join("\n"));
      result.trials.push({ cold, timing, returns, after, warm });
      console.log(
        JSON.stringify({
          label,
          scenario,
          engine,
          trial: trial + 1,
          intervalP95: timing.p95,
          cpuMs: timing.cpuMs,
          coldBytes: cold.network.transferred,
          warmBytes: warm.network.transferred,
          district: cold.residents,
          cars: cold.cars,
        }),
      );
    } finally {
      await context.close();
    }
  }
  await writeFile(
    resolve(resultDir, `${label}-${scenario}-${engine}.json`),
    JSON.stringify(result, null, 2),
  );
} finally {
  await browser?.close();
  lines.close();
  preview.kill();
}

async function waitForMap(page) {
  await page.locator(".map-canvas.leaflet-container").waitFor();
  await page.waitForLoadState("networkidle");
}

async function sceneState(page) {
  return page.evaluate(
    ({ residentSelector, carSelector }) => {
      const map = document.querySelector(".map-canvas").getBoundingClientRect();
      const intersects = (node) => {
        if (!node.checkVisibility()) return false;
        const r = node.getBoundingClientRect();
        return (
          r.width > 0 &&
          r.height > 0 &&
          r.left < map.right &&
          r.right > map.left &&
          r.top < map.bottom &&
          r.bottom > map.top
        );
      };
      const canvases = [...document.querySelectorAll("canvas")];
      const visual = (selector) =>
        [...document.querySelectorAll(selector)].filter(intersects).length;
      const entries = [
        ...performance.getEntriesByType("navigation"),
        ...performance.getEntriesByType("resource"),
      ].filter((entry) => entry.name.startsWith(location.origin));
      const groups = {};
      for (const entry of entries) {
        const path = new URL(entry.name).pathname;
        const group =
          /\/_atlas\/[^/]+\/map\/([^/]+)/.exec(path)?.[1] ??
          (path.startsWith("/_next/static") ? "app" : "document");
        const counts = (groups[group] ??= { requests: 0, transferred: 0, body: 0 });
        counts.requests++;
        counts.transferred += entry.transferSize;
        counts.body += entry.encodedBodySize;
      }
      return {
        version: document.querySelector(".atlas-version")?.textContent,
        network: {
          requests: entries.length,
          transferred: entries.reduce((sum, entry) => sum + entry.transferSize, 0),
          body: entries.reduce((sum, entry) => sum + entry.encodedBodySize, 0),
          lastEnd: Math.round(Math.max(...entries.map((entry) => entry.responseEnd))),
          groups,
        },
        canvases: canvases.length,
        visibleCanvases: canvases.filter(intersects).length,
        canvasBackingBytes: canvases.reduce(
          (sum, canvas) => sum + canvas.width * canvas.height * 4,
          0,
        ),
        residents: visual(residentSelector),
        atlasResidents: visual("canvas.atlas-resident"),
        cars: visual(carSelector),
        stress: visual("canvas[data-extra]"),
        tracked: !!document.querySelector(".drive-follow"),
        view: location.search + location.hash,
      };
    },
    { residentSelector, carSelector },
  );
}

async function sample(page, cdp, touch) {
  const metric = async () => {
    if (!cdp) return;
    const { metrics } = await cdp.send("Performance.getMetrics");
    return Object.fromEntries(metrics.map(({ name, value }) => [name, value]));
  };
  const initial = await metric();
  const frames = page.evaluate(
    (duration) =>
      new Promise((resolve) => {
        let first, previous;
        const intervals = [];
        function record(now) {
          first ??= now;
          if (previous !== undefined) intervals.push(now - previous);
          previous = now;
          if (now - first < duration) requestAnimationFrame(record);
          else resolve(intervals);
        }
        requestAnimationFrame(record);
      }),
    sampleMs,
  );
  if (touch) {
    const before = page.url();
    // Four native touch drags cross streets in opposite directions and return towards the party.
    for (let i = 0; i < 4; i++) {
      await delay(sampleMs / 8);
      await drag(cdp, i % 2 === 0 ? 1 : -1);
      if (i === 0) await page.waitForURL((url) => url.href !== before, { timeout: 5000 });
    }
  }
  const intervals = await frames;
  const final = await metric();
  return {
    ...frameCadence(intervals),
    cpuMs: initial && Math.round((final.TaskDuration - initial.TaskDuration) * 1000),
    heap: final?.JSHeapUsedSize,
  };
}

function frameCadence(intervals) {
  const sorted = intervals.toSorted((a, b) => a - b);
  const percentile = (quantile) =>
    Math.round(sorted[Math.ceil(sorted.length * quantile) - 1] * 100) / 100;
  return {
    frames: intervals.length,
    p50: percentile(0.5),
    p95: percentile(0.95),
    p99: percentile(0.99),
    max: sorted.at(-1),
    above33ms: intervals.filter((ms) => ms > 33.5).length,
    above50ms: intervals.filter((ms) => ms > 50).length,
  };
}

async function drag(cdp, direction) {
  const touchAt = (type, dx) =>
    cdp.send("Input.dispatchTouchEvent", {
      type,
      touchPoints:
        type === "touchEnd" ? [] : [{ x: 190 + dx * direction, y: 295 + (dx / 3) * direction }],
    });
  await touchAt("touchStart", 0);
  for (let offset = 12; offset <= 84; offset += 12) {
    await touchAt("touchMove", offset);
    await delay(22);
  }
  await touchAt("touchEnd", 84);
}

async function installExtraSprites(page, selector, extra) {
  // Synthetic headroom sample: additional animated scene canvases, sharing the visible artwork.
  // This measures drawing and compositing. Network and per-scene simulation need separate budgets.
  await page.waitForFunction(
    (selector) =>
      [...document.querySelectorAll(selector)].some((n) => n.checkVisibility() && n.width > 1),
    selector,
  );
  await page.evaluate(
    ({ selector, extra }) => {
      const originals = [...document.querySelectorAll(selector)].filter(
        (n) => n.checkVisibility() && n.width > 1 && n.height > 1,
      );
      const map = document.querySelector(".map-canvas");
      const layer = document.createElement("div");
      layer.style.cssText =
        "position:absolute;inset:0;pointer-events:none;z-index:430;overflow:hidden";
      map.append(layer);
      const nodes = Array.from({ length: extra }, (_, i) => {
        const source = originals[i % originals.length];
        const canvas = document.createElement("canvas");
        canvas.width = source.width;
        canvas.height = source.height;
        canvas.dataset.extra = String(i);
        const r = source.getBoundingClientRect();
        canvas.style.cssText = `position:absolute;width:${r.width}px;height:${r.height}px;left:${8 + (i % 8) * 10}%;top:${14 + Math.floor(i / 8) * 14}%`;
        layer.append(canvas);
        return { canvas, source, ctx: canvas.getContext("2d") };
      });
      setInterval(() => {
        const time = performance.now() / 750;
        for (const [i, { canvas, source, ctx }] of nodes.entries()) {
          ctx.clearRect(0, 0, canvas.width, canvas.height);
          ctx.drawImage(source, 0, 0, canvas.width, canvas.height);
          canvas.style.transform = `translate(${Math.sin(time + i) * 5}px,${Math.cos(time + i) * 2}px)`;
        }
      }, 1000 / 24);
    },
    { selector, extra },
  );
}
