import { devices, expect, type Locator, test } from "@playwright/test";

const { viewport, deviceScaleFactor, isMobile, hasTouch } = devices["Pixel 7"];
test.use({ viewport, deviceScaleFactor, isMobile, hasTouch });

const overviewSelector = '.leaflet-overview-pane img[src$="/map/region-overview.webp"]';

async function pinch(overview: Locator, radii: number[]) {
  return overview.evaluate(async (image: HTMLImageElement, [initial, ...radii]) => {
    const map = image.closest(".map-canvas");
    if (!map) throw Error("Missing viewport");
    const box = map.getBoundingClientRect();
    const cx = box.x + box.width / 2;
    const cy = box.y + box.height / 2;
    const frame = () => new Promise(requestAnimationFrame);
    function touch(type: string, radius: number) {
      const touches = radius
        ? [-1, 1].map((side, identifier) => ({
            target: map,
            identifier,
            clientX: cx + side * radius,
            clientY: cy,
          }))
        : [];
      map?.dispatchEvent(
        Object.assign(new Event(type, { bubbles: true, cancelable: true }), { touches }),
      );
    }
    const original = image.getBoundingClientRect().width;
    const widths = new Set([image.offsetWidth]);
    touch("touchstart", initial);
    for (const radius of radii) {
      touch("touchmove", radius);
      await frame();
      widths.add(image.offsetWidth);
    }
    const magnification = image.getBoundingClientRect().width / original;
    touch("touchend", 0);
    return { layouts: widths.size, magnification };
  }, radii);
}

test("a fast regional pinch reuses the painted map and loads the destination detail", async ({
  page,
}) => {
  await page.goto("/?view=3500,3500,-1");
  const overview = page.locator(overviewSelector);
  await overview.evaluate((image: HTMLImageElement) => image.decode());
  await page.waitForLoadState("networkidle");
  const start = await page.evaluate(() => performance.now());
  const samples = await pinch(overview, [16, 22, 32, 45, 64, 90, 128]);
  await expect(page).toHaveURL((url) => url.searchParams.get("view")?.endsWith(",2") === true);
  await expect(
    page
      .locator(
        '.leaflet-tile-loaded img[src*="/map/2/"], .leaflet-tile-loaded img[src*="/map/region/2/"]',
      )
      .first(),
  ).toBeVisible();
  await page.waitForLoadState("networkidle");
  const tiles = await page.evaluate(
    (since) =>
      performance
        .getEntriesByType("resource")
        .filter(
          (r): r is PerformanceResourceTiming =>
            r instanceof PerformanceResourceTiming &&
            r.startTime >= since &&
            /\/map\/(?:region\/)?-?\d+\//.test(r.name),
        )
        .map((r) => ({
          level: Number(r.name.match(/\/map\/(?:region\/)?(-?\d+)\//)?.[1]),
          bytes: r.encodedBodySize,
        })),
    start,
  );
  console.log(
    "regional pinch",
    samples,
    "tiles",
    tiles.length,
    "bytes",
    tiles.reduce((sum, t) => sum + t.bytes, 0),
    "levels",
    [...new Set(tiles.map((t) => t.level))],
  );
  expect(samples.magnification).toBeCloseTo(8, 1);
  expect(samples.layouts).toBe(1);
  expect(tiles.some((tile) => tile.level === 0)).toBe(false);
});

test("zooming out keeps the painted fields until their regional tile arrives", async ({ page }) => {
  await page.goto("/?view=3200,2500,2");
  const field = page.locator('.leaflet-tile-loaded:has(img[src$="/map/2/6/4.webp"])');
  await expect(field).toBeInViewport();
  await page.waitForLoadState("networkidle");
  const waiting = Promise.withResolvers<void>();
  await page.route("**/map/region/-1/0/0.webp", async (route) => {
    await waiting.promise;
    await route.continue();
  });
  const region = page.locator('.leaflet-tile-loaded:has(img[src$="/map/region/-1/0/0.webp"])');
  try {
    await pinch(page.locator(overviewSelector), [128, 90, 64, 45, 32, 22, 16]);
    await expect(page).toHaveURL((url) => url.searchParams.get("view")?.endsWith(",-1") === true);
    await expect(
      page.locator('.leaflet-tile-loaded img[src*="/map/region/-1/"]').first(),
    ).toBeVisible();
    await expect(region).toHaveCount(0);
    await expect(field).toBeInViewport();
    await page.screenshot({ path: test.info().outputPath("regional-pending.png"), scale: "css" });
  } finally {
    waiting.resolve();
    await page.unrouteAll({ behavior: "wait" });
  }
  await expect(region).toBeInViewport();
  await expect(field).toHaveCount(0);
});

test("visible regional tiles finish before the mobile drag margin loads", async ({ page }) => {
  const waiting = Promise.withResolvers<void>();
  await page.route("**/map/region/-1/0/0.webp", async (route) => {
    await waiting.promise;
    await route.continue();
  });
  const tiles = page.locator('.leaflet-tile-pane .leaflet-tile:has(img[src*="/map/region/-1/"])');
  const outsideCount = () =>
    tiles.evaluateAll((nodes) => {
      const view = document.querySelector(".map-canvas")?.getBoundingClientRect();
      if (!view) throw Error("Missing viewport");
      return nodes.filter((node) => {
        const r = node.getBoundingClientRect();
        return (
          r.left >= view.right ||
          r.right <= view.left ||
          r.top >= view.bottom ||
          r.bottom <= view.top
        );
      }).length;
    });
  try {
    await page.goto("/?view=3500,3500,-1", { waitUntil: "domcontentloaded" });
    await expect(tiles.filter({ has: page.locator('img[src$="/0/0.webp"]') })).toBeInViewport();
    await expect
      .poll(() =>
        tiles.evaluateAll(
          (nodes) => nodes.filter((n) => n.classList.contains("leaflet-tile-loaded")).length,
        ),
      )
      .toBeGreaterThan(1);
    expect(await outsideCount()).toBe(0);
  } finally {
    waiting.resolve();
    await page.unrouteAll({ behavior: "wait" });
  }
  await expect.poll(outsideCount).toBeGreaterThan(0);
});

test("open grass prepares the GPU before the first pan to a tree", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 785 });
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.addInitScript(() => {
    const drawn = new WeakSet();
    for (const gl of [WebGLRenderingContext.prototype, WebGL2RenderingContext.prototype]) {
      gl.drawArrays = new Proxy(gl.drawArrays, {
        apply(target, context, args) {
          drawn.add(context.canvas);
          return Reflect.apply(target, context, args);
        },
      });
      gl.copyTexSubImage2D = new Proxy(gl.copyTexSubImage2D, {
        apply(target, context, args) {
          const result = Reflect.apply(target, context, args);
          if (drawn.has(context.canvas)) {
            performance.mark("prepared", { detail: [args[6], args[7], context.getError()] });
          }
          return result;
        },
      });
    }
    const ctx = CanvasRenderingContext2D.prototype;
    ctx.drawImage = new Proxy(ctx.drawImage, {
      apply(target, context, args) {
        if (drawn.has(args[0])) performance.mark("survey-copy");
        return Reflect.apply(target, context, args);
      },
    });
  });
  // The nearest trees are out of frame. In Langenacker they share a pack
  // with the meadow. The second starting pack contains no 3D geometry.
  for (const [view, direction] of [
    ["-3072,7680,5.6", "Left"],
    ["995,9469,6", "Right"],
  ]) {
    await page.goto(`/?view=${view}`);
    await expect(page.locator("canvas.regional-detail").first()).toBeVisible();
    await page.waitForLoadState("networkidle");
    const copies = () => page.evaluate(() => performance.getEntriesByName("survey-copy").length);
    expect(await copies()).toBe(0);
    expect(
      await page.evaluate(() =>
        performance.getEntriesByName("prepared").map((entry) => (entry as PerformanceMark).detail),
      ),
    ).toEqual([[1, 1, 0]]);
    await page.keyboard.press(`Shift+Arrow${direction}`);
    await expect.poll(copies).toBeGreaterThan(0);
  }
});

for (const mode of [
  "WebGL 1 only",
  "a failed WebGL 2 shader",
  "a stalled WebGL 2 fence",
  "a recovered WebGL 2 context",
]) {
  test(`the first village still paints its buildings with ${mode}`, async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    const failed = mode === "a failed WebGL 2 shader";
    const legacy = failed || mode === "WebGL 1 only";
    const recover = mode === "a recovered WebGL 2 context";
    if (recover) {
      // Exercise two successful fence polls without racing the driver's
      // fallback timer on a busy runner. The stalled case uses real time.
      await page.clock.install({ time: new Date(-1000) });
      await page.clock.pauseAt(new Date(0));
    }
    await page.addInitScript(
      ({ legacy, failed, recover }) => {
        const canvases = new WeakSet();
        const released = new WeakSet();
        const gpuEvents: string[] = [];
        Object.assign(window, { gpuEvents });
        let lost = false;
        if (failed) {
          const gl = WebGL2RenderingContext.prototype;
          gl.getProgramParameter = new Proxy(gl.getProgramParameter, {
            apply(target, context, args) {
              if (args[1] !== context.LINK_STATUS) return Reflect.apply(target, context, args);
              gpuEvents.push("failed");
              return false;
            },
          });
        } else if (legacy) {
          const canvas = HTMLCanvasElement.prototype;
          canvas.getContext = new Proxy(canvas.getContext, {
            apply(target, context, args) {
              if (args[0] === "webgl2") return null;
              return Reflect.apply(target, context, args);
            },
          });
        } else {
          const gl = WebGL2RenderingContext.prototype;
          const polls = new WeakSet();
          gl.clientWaitSync = function (_sync, _flags, timeout) {
            gpuEvents.push(timeout === 0 ? "poll" : "blocked");
            if (recover && polls.has(this)) {
              gpuEvents.push("ready");
              return this.CONDITION_SATISFIED;
            }
            polls.add(this);
            return this.TIMEOUT_EXPIRED;
          };
          gl.deleteSync = new Proxy(gl.deleteSync, {
            apply(target, context, args) {
              gpuEvents.push("released");
              released.add(context);
              return Reflect.apply(target, context, args);
            },
          });
        }
        const gl = legacy ? WebGLRenderingContext.prototype : WebGL2RenderingContext.prototype;
        gl.drawArrays = new Proxy(gl.drawArrays, {
          apply(target, context, args) {
            if (context.drawingBufferWidth > 1) {
              if (!legacy && !released.has(context)) gpuEvents.push("premature");
              if (recover && !lost) {
                lost = true;
                context.getExtension("WEBGL_lose_context").loseContext();
                gpuEvents.push("lost");
                return;
              }
            }
            const result = Reflect.apply(target, context, args);
            if (context.drawingBufferWidth > 1 && args[2] > 0 && !context.getError())
              canvases.add(context.canvas);
            return result;
          },
        });
        const ctx = CanvasRenderingContext2D.prototype;
        ctx.drawImage = new Proxy(ctx.drawImage, {
          apply(target, context, args) {
            const result = Reflect.apply(target, context, args);
            if (canvases.has(args[0])) context.canvas.dataset.mesh = "true";
            return result;
          },
        });
      },
      { legacy, failed, recover },
    );
    // Both empty and occupied tiles are visible. A painted road alone
    // would mask a permanently pending draw of the houses next to it.
    await page.goto("/?view=6995,2954,6");
    const tiles = page.locator(".leaflet-tile-loaded canvas.regional-detail");
    if (recover) {
      await expect(tiles.first()).toBeVisible();
      await page.clock.runFor(180);
    }
    await expect(tiles.and(page.locator("[data-mesh]")).first()).toBeVisible();
    const marks = await page.evaluate(
      () => (window as unknown as { gpuEvents: string[] }).gpuEvents,
    );
    if (failed) expect(marks).toContain("failed");
    if (!legacy) {
      expect(marks).toContain("poll");
      expect(marks).not.toContain("blocked");
      expect(marks).not.toContain("premature");
      expect(marks.filter((m) => m === "released")).toHaveLength(recover ? 2 : 1);
      if (recover) {
        expect(marks).toContain("lost");
        expect(marks.filter((m) => m === "ready")).toHaveLength(2);
      }
    }
  });
}

test("a cold meadow leaves time for input before its last tile arrives", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 785 });
  await page.addInitScript(() => {
    let first = true;
    new MutationObserver((batch) => {
      let tiles = 0;
      for (const record of batch) {
        for (const child of record.addedNodes) {
          if (!(child instanceof HTMLCanvasElement && child.matches(".regional-detail"))) continue;
          tiles++;
        }
      }
      if (!tiles) return;
      performance.mark("meadow-batch", { detail: tiles });
      if (first) setTimeout(() => performance.mark("input-turn"), 0);
      first = false;
    }).observe(document, { childList: true, subtree: true });
  });
  // Every visible tile belongs to the same pack and has no mesh. Neither
  // a second response nor GPU preparation can supply the missing yield.
  await page.goto("/?view=995,9469,6");
  const tiles = page.locator("canvas.regional-detail");
  await expect.poll(() => tiles.count()).toBeGreaterThanOrEqual(6);
  await expect(page.locator(".leaflet-tile:not(.leaflet-tile-loaded)")).toHaveCount(0);
  const result = await page.evaluate(() => {
    const [turn] = performance.getEntriesByName("input-turn");
    const batches = performance.getEntriesByName("meadow-batch");
    return {
      largest: Math.max(...batches.map((batch) => (batch as PerformanceMark).detail)),
      afterYield: batches.some((batch) => batch.startTime > turn?.startTime),
    };
  });
  expect(result.largest).toBe(1);
  expect(result.afterYield).toBe(true);
});

for (const gesture of ["touch", "wheel"]) {
  test(`a rural ${gesture} leaves time for input between new tiles`, async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    // The target and its entire margin share a single warm geometry pack.
    // A second network response would also yield, masking a paint burst.
    const wheel = gesture === "wheel";
    await page.goto(`/?view=6996,2954,${wheel ? 5 : 6}`);
    const map = page.locator(".map-canvas");
    const tiles = map.locator(".leaflet-tile-loaded canvas.regional-detail");
    await expect(tiles.first()).toBeVisible();
    await page.waitForLoadState("networkidle");
    await expect(map.locator(".leaflet-tile:not(.leaflet-tile-loaded)")).toHaveCount(0);
    const arrivals = await map.evaluateHandle((pane) => {
      const result = { count: 0, afterYield: 0, largestBatch: 0 };
      let yielded = false;
      new MutationObserver((batch) => {
        let added = 0;
        for (const record of batch) {
          for (const child of record.addedNodes) {
            if (child instanceof HTMLCanvasElement && child.matches(".regional-detail")) added++;
          }
        }
        if (!added) return;
        if (!result.count)
          setTimeout(() => {
            yielded = true;
          }, 0);
        result.count += added;
        result.largestBatch = Math.max(added, result.largestBatch);
        if (yielded) result.afterYield += added;
      }).observe(pane, { childList: true, subtree: true });
      return result;
    });
    if (wheel) {
      const rect = await map.boundingBox();
      if (!rect) throw Error("Missing viewport");
      await map.dispatchEvent("wheel", {
        clientX: rect.x + rect.width / 2,
        clientY: rect.y + rect.height / 2,
        deltaY: -88,
      });
    } else await map.tap({ position: { x: 95, y: 125 } });
    await expect
      .poll(() => arrivals.evaluate((r) => r.count))
      .toBeGreaterThanOrEqual(wheel ? 12 : 3);
    const result = await arrivals.jsonValue();
    expect(result.largestBatch).toBe(1);
    expect(result.afterYield).toBeGreaterThan(0);
  });
}
