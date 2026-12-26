import { devices, expect, test } from "@playwright/test";
import roads from "../../public/map/road-life/index.json";
import station from "../../public/map/station/index.json";
import party from "../../src/data/party.json";
import schoolyard from "../../src/data/schoolyard.json";
import { painted } from "./neighbourhood-helpers";
import { touch } from "./pinch";

const { viewport, deviceScaleFactor, isMobile, hasTouch, userAgent } = devices["iPhone 13"];
test.use({
  browserName: "webkit",
  channel: "",
  viewport,
  deviceScaleFactor,
  isMobile,
  hasTouch,
  userAgent,
});

test("the moving T. rex keeps a small canvas through a reversing pinch and regains Retina detail", async ({
  page,
}) => {
  await page.clock.setFixedTime(new Date(1500));
  await page.goto("/?view=-5015,-957,6");
  const rex = page.locator('canvas[data-route="t-rex"]');
  const density = () => rex.evaluate((c: HTMLCanvasElement) => c.width / parseFloat(c.style.width));
  await expect.poll(density).toBe(12);
  const start = await rex.evaluate((c) => c.style.transform);
  await touch(page, "touchstart", 120);
  await touch(page, "touchmove", 30);
  await expect.poll(() => rex.evaluate((c) => c.getBoundingClientRect().width)).toBeLessThan(150);
  // Give the 24 Hz scene tick time to consume the camera move.
  await page.waitForTimeout(100);
  expect(await density()).toBe(12);
  await expect.poll(() => painted(rex)).toBe(true);
  await page.clock.setFixedTime(new Date(2500));
  await expect.poll(() => rex.evaluate((c) => c.style.transform)).not.toBe(start);
  expect(await density()).toBe(6);
  await touch(page, "touchmove", 119);
  await expect
    .poll(() => rex.evaluate((c) => c.getBoundingClientRect().width))
    .toBeGreaterThan(500);
  expect(await density()).toBe(6);
  await touch(page, "touchend", 0);
  await expect.poll(density).toBe(12);
  await expect.poll(() => painted(rex)).toBe(true);
});

test("the herd restores sharp artwork over two frames without flashing or changing pose", async ({
  page,
}) => {
  await page.clock.install({ time: new Date(0) });
  await page.clock.pauseAt(new Date(1500));
  await page.goto("/?view=-5015,-957,4");
  await page.waitForLoadState("networkidle");
  const herd = page.locator('canvas[data-map-activity="wald-dinos"]:visible');
  const snapshot = () =>
    herd.evaluateAll((nodes) =>
      nodes.flatMap((node) => {
        if (!(node instanceof HTMLCanvasElement)) return [];
        const pixels = node.getContext("2d")?.getImageData(0, 0, node.width, node.height).data;
        return [
          {
            id: node.dataset.route,
            density: node.width / parseFloat(node.style.width),
            painted: pixels?.some((v, i) => i % 4 === 3 && v > 200),
            position: node.style.transform,
          },
        ];
      }),
    );
  await page.clock.runFor(64);
  await touch(page, "touchstart", 36);
  await touch(page, "touchmove", 144);
  await page.clock.runFor(100);
  const moving = await snapshot();
  const releasedAt = await page.evaluate(() => Date.now());
  await touch(page, "touchend", 0);
  const first = await snapshot();
  const waiting = first.filter((a) => a.density === 6 && a.painted);
  expect(waiting.length).toBeGreaterThan(0);
  expect(first.some((a) => a.density === 12 && a.painted)).toBe(true);
  for (const actor of waiting) expect(moving).toContainEqual(actor);
  await page.clock.runFor(32);
  const settled = await snapshot();
  for (const actor of waiting) {
    expect(settled).toContainEqual(
      expect.objectContaining({ id: actor.id, density: 12, painted: true }),
    );
  }
  for (const actor of first.filter((a) => a.density === 12)) expect(settled).toContainEqual(actor);
  // Compare both batches with a regular tick at the instant of release.
  await page.evaluate((time) => {
    Date.now = () => time;
  }, releasedAt);
  await page.clock.runFor(64);
  expect(await snapshot()).toEqual(settled);
});

test("re-grabbing a pinch and slow wheel steps avoid intermediate full-size dinosaur paints", async ({
  page,
}) => {
  await page.clock.install({ time: new Date(0) });
  await page.clock.pauseAt(new Date(1500));
  await page.goto("/?view=-5015,-957,6");
  const rex = page.locator('canvas[data-route="t-rex"]');
  await rex.waitFor();
  await page.waitForLoadState("networkidle");
  const density = () => rex.evaluate((c: HTMLCanvasElement) => c.width / parseFloat(c.style.width));
  await expect
    .poll(async () => {
      await page.clock.runFor(32);
      return density();
    })
    .toBe(12);
  await touch(page, "touchstart", 80);
  await touch(page, "touchmove", 86);
  await page.clock.runFor(100);
  expect(await density()).toBe(6);
  await touch(page, "touchend", 0);
  await page.clock.runFor(32);
  await touch(page, "touchstart", 80);
  expect(await density()).toBe(6);
  await touch(page, "touchmove", 76);
  await page.clock.runFor(64);
  await touch(page, "touchend", 0);
  await page.clock.runFor(300);
  expect(await density()).toBe(12);
  for (let step = 0; step < 3; step++) {
    await page
      .locator(".map-canvas")
      .dispatchEvent("wheel", { clientX: 195, clientY: 330, deltaY: -22 });
    await page.clock.runFor(155);
    expect(await density()).toBe(6);
  }
  // Six tiny deltas make one step. The intermediate ones keep the gesture alive.
  for (let i = 0; i < 6; i++) {
    await page
      .locator(".map-canvas")
      .dispatchEvent("wheel", { clientX: 195, clientY: 330, deltaY: -4 });
    await page.clock.runFor(50);
    expect(await density()).toBe(6);
  }
  await page.clock.runFor(240);
  expect(await density()).toBe(12);
  // Trackpad momentum past the zoom limit must not delay the final paint.
  const map = page.locator(".map-canvas");
  await map.dispatchEvent("wheel", { clientX: 195, clientY: 330, deltaY: -176 });
  for (let i = 0; i < 6; i++) {
    await page.clock.runFor(50);
    await map.dispatchEvent("wheel", { clientX: 195, clientY: 330, deltaY: -4 });
  }
  await expect(page).toHaveURL((url) => url.searchParams.get("view")?.endsWith(",8") === true);
  expect(await density()).toBe(12);
});

test("the trail keeps its decoded detail and the bike ramps reuse their canvases", async ({
  page,
}) => {
  for (const [view, selector] of [
    ["-3450,2830,4", 'img.scene-decor-tile[src*="/trail/56699497-0."]'],
    ["3721,3318,4", ".bike-ramp"],
  ]) {
    await page.goto(`/?view=${view}`);
    const piece = page.locator(selector).first();
    await expect(piece).toBeVisible();
    const original = await piece.elementHandle();
    const samePiece = () => piece.evaluate((node, start) => node === start, original);
    await touch(page, "touchstart", 36);
    await touch(page, "touchmove", 144);
    await expect
      .poll(() =>
        page
          .locator(".leaflet-traffic-pane")
          .evaluate((n) => new DOMMatrix(getComputedStyle(n).transform).a),
      )
      .toBeCloseTo(4);
    expect(await samePiece()).toBe(true);
    await touch(page, "touchend", 0);
    await expect(page).toHaveURL((url) => url.searchParams.get("view")?.endsWith(",6") === true);
    expect(await samePiece()).toBe(true);
    if (selector === ".bike-ramp") await expect(piece).toHaveAttribute("width", "480");
  }
});

test("station coaches keep a paused image and limit moving detail until zoom settles", async ({
  page,
}) => {
  await page.clock.setFixedTime(new Date(0));
  await page.goto("/?view=1046,-89,6");
  const coaches = page.locator('.train-car[data-route="ice"]:visible');
  const largest = () =>
    coaches.evaluateAll((nodes) => Math.max(...nodes.map((n) => (n as HTMLCanvasElement).width)));
  await expect.poll(largest).toBeGreaterThan(600);
  await page.waitForLoadState("networkidle");
  const full = await largest();
  const width = () => coaches.first().evaluate((node) => node.getBoundingClientRect().width);
  const start = await width();
  await touch(page, "touchstart", 80);
  await touch(page, "touchmove", 76);
  await expect.poll(width).toBeLessThan(start);
  await page.waitForTimeout(100);
  expect(await largest()).toBe(full);
  await page.clock.setFixedTime(new Date(50));
  await expect.poll(largest).toBeLessThan(full);
  await expect.poll(() => painted(coaches)).toBe(true);
  await touch(page, "touchend", 0);
  await expect.poll(largest).toBe(full);
});

test("the paused schoolyard keeps painted previews until the next detail frame", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.install({ time: new Date(-1000) });
  await page.clock.pauseAt(new Date(0));
  // Observe completed sheets even while their new sprites are still detached.
  await page.addInitScript(() => {
    const append = Element.prototype.append;
    const groups = new Set<Element>();
    Element.prototype.append = function (...nodes) {
      append.apply(this, nodes);
      const sprite = nodes[0];
      if (
        sprite instanceof HTMLCanvasElement &&
        sprite.matches(".schoolyard-person") &&
        sprite.width / Number.parseFloat(sprite.style.width) > 6
      ) {
        groups.add(this);
        document.documentElement.dataset.readyGroups = String(groups.size);
      }
    };
  });
  await page.goto("/?view=3147,879,6");
  const preview = page.locator(`.schoolyard-person[width="${schoolyard.frame.width}"]`);
  const detail = page.locator(`.schoolyard-person:not([width="${schoolyard.frame.width}"])`);
  await expect
    .poll(() => page.locator("html").evaluate((n) => Number(n.dataset.readyGroups)))
    .toBeGreaterThan(1);
  await expect.poll(() => painted(preview)).toBe(true);
  await expect(detail).toHaveCount(0);
  await page.clock.runFor(16);
  expect(await detail.count()).toBeGreaterThan(1);
  expect(await painted(detail)).toBe(true);
});

test("the solar park waits for pinch release before fetching newly exposed panels", async ({
  page,
}) => {
  const requests: string[] = [];
  page.on("request", (request) => {
    if (request.url().includes("/map/solar-field/")) requests.push(request.url());
  });
  await page.goto("/?view=7728.5,869,5");
  const base = page.locator('img[src$="/solar-field/base.webp"]');
  const detail = page.locator('img.scene-decor-tile[src*="/solar-field/"]');
  await expect(detail.first()).toBeVisible();
  await expect(base).toBeHidden();
  const initial = await detail.count();
  requests.length = 0;
  await touch(page, "touchstart", 150);
  await touch(page, "touchmove", 18.75);
  await expect(base).toBeInViewport();
  await expect(detail.filter({ visible: true })).toHaveCount(initial);
  await expect(base).toHaveCSS("clip-path", /^polygon\(evenodd/);
  // Leaflet ignores a move at exactly the starting distance.
  await touch(page, "touchmove", 151);
  await expect(base).toBeHidden();
  await expect(detail.first()).toBeVisible();
  await touch(page, "touchmove", 75);
  await expect(base).toBeInViewport();
  expect(requests).toEqual([]);
  await touch(page, "touchend", 0);
  await expect(detail.first()).toBeVisible();
  await expect.poll(() => detail.count()).toBeGreaterThan(initial);
  await expect(base).toBeHidden();

  // A gesture ending below the detail threshold needs no new tiles at all.
  requests.length = 0;
  await touch(page, "touchstart", 150);
  await touch(page, "touchmove", 37.5);
  await expect(base).toBeInViewport();
  await touch(page, "touchend", 0);
  await expect(detail).toHaveCount(0);
  expect(requests).toEqual([]);
});

for (const [view, selector, cell, radius] of [
  ["1941,1051,5.5", ".party-guest", party.frame.width, 75],
  ["1046,-89,6", ".train-car", station.cell, 30],
  ["7345,4579,6", ".road-vehicle", roads.cell, 17],
] as const) {
  test(`newly revealed ${selector} sprites paint from the preview until pinch release`, async ({
    page,
  }) => {
    await page.clock.setFixedTime(new Date("2026-01-01T10:00:00Z"));
    await page.goto(`/?view=${view}`);
    const sprites = page.locator(`${selector}:visible`);
    const painted = () =>
      sprites.evaluateAll((nodes, cell) => {
        let preview = 0,
          detailed = 0;
        for (const canvas of nodes) {
          if (!(canvas instanceof HTMLCanvasElement)) continue;
          const pixels = canvas
            .getContext("2d")
            ?.getImageData(0, 0, canvas.width, canvas.height).data;
          if (!pixels?.some((v, i) => i % 4 === 3 && v > 200)) continue;
          if (canvas.width === cell) preview++;
          else detailed++;
        }
        return { preview, detailed };
      }, cell);
    await expect.poll(async () => (await painted()).detailed).toBeGreaterThan(0);
    await page.waitForLoadState("networkidle");
    const initial = await painted();
    const sheets: string[] = [];
    page.on("request", (request) => {
      if (/\/party-detail\/\d+-\d+\.rgba\.webp/.test(request.url())) sheets.push(request.url());
      if (selector === ".road-vehicle" && request.url().includes("/vehicle-art/road-"))
        sheets.push(request.url());
    });
    await touch(page, "touchstart", 150);
    await touch(page, "touchmove", radius);
    await expect.poll(async () => (await painted()).preview).toBeGreaterThan(initial.preview);
    await page.waitForLoadState("networkidle");
    const held = await painted();
    expect(held.detailed).toBe(initial.detailed);
    expect(held.preview).toBeGreaterThan(initial.preview);
    expect(sheets).toEqual([]);
    await touch(page, "touchend", 0);
    await expect.poll(async () => (await painted()).detailed).toBeGreaterThan(initial.detailed);
    if (selector === ".party-guest") {
      expect(sheets.length).toBeGreaterThan(0);
      expect(sheets.some((path) => path.endsWith("-4.rgba.webp"))).toBe(false);
    }
  });
}

test("the station keeps its close tracks during a pinch and settles on smaller strips", async ({
  page,
}) => {
  await page.clock.setFixedTime(new Date(0));
  const requests: string[] = [];
  page.on("request", (request) => {
    const path = new URL(request.url()).pathname;
    if (path.includes("/station/track-detail-")) requests.push(path);
  });
  await page.goto("/?view=1046,-89,6");
  const detailed = page.locator('.station-track[src*="/track-detail-"]');
  const middle = page.locator('.station-track[src*="/track-mid-"]');
  const loaded = (images: typeof detailed) =>
    images.evaluateAll(
      (nodes) =>
        nodes.filter(
          (node) => node instanceof HTMLImageElement && node.complete && node.naturalWidth,
        ).length,
    );
  await expect.poll(() => loaded(detailed)).toBeGreaterThan(0);
  await page.waitForLoadState("networkidle");
  const initial = await loaded(detailed);
  requests.length = 0;
  await touch(page, "touchstart", 150);
  await touch(page, "touchmove", 17);
  await expect.poll(() => loaded(middle)).toBeGreaterThan(0);
  expect(await loaded(detailed)).toBe(initial);
  expect(requests).toEqual([]);
  await touch(page, "touchend", 0);
  await expect(detailed).toHaveCount(0);
  await expect.poll(() => loaded(middle)).toBeGreaterThan(initial);
});

test("an unavailable middle track strip falls back independently of its neighbours", async ({
  page,
}) => {
  const close = "track-detail-1024.webp";
  await page.route("**/station/track-mid-1024.webp", (route) => route.abort());
  await page.goto("/?view=1046,-89,2.75");
  const track = page.locator(`.station-track[src$="/${close}"]`);
  await expect(track).toBeInViewport();
  await expect
    .poll(() => track.evaluate((image: HTMLImageElement) => image.naturalWidth))
    .toBe(1024);
  const middle = page.locator('.station-track[src*="/track-mid-"]');
  await expect
    .poll(() =>
      middle.evaluateAll(
        (images) =>
          images.filter(
            (image) => image instanceof HTMLImageElement && !image.hidden && image.naturalWidth,
          ).length,
      ),
    )
    .toBeGreaterThan(0);
});

test("the station keeps painted rails when reversing a pinch across the base tier", async ({
  page,
}) => {
  await page.addInitScript(() => {
    const released = new Promise<void>((resolve) =>
      addEventListener("release-base-tracks", () => resolve(), { once: true }),
    );
    const decode = HTMLImageElement.prototype.decode;
    HTMLImageElement.prototype.decode = async function () {
      await decode.call(this);
      if (/\/station\/track-\d+\.webp$/.test(this.src)) {
        document.documentElement.dataset.baseTrackDecoded = "waiting";
        await released;
      }
    };
  });
  const base = page.locator('.station-track[src$="/track-1024.webp"]');
  const middle = page.locator('.station-track[src$="/track-mid-1024.webp"]');
  await page.goto("/?view=1046,-89,2.75");
  await expect(middle).toBeInViewport();
  await touch(page, "touchstart", 150);
  await touch(page, "touchmove", 105);
  await touch(page, "touchend", 0);
  await expect(page.locator("html")).toHaveAttribute("data-base-track-decoded", "waiting");
  await expect(base).toBeHidden();
  await expect(middle).toBeInViewport();
  await touch(page, "touchstart", 105);
  await touch(page, "touchmove", 175);
  await touch(page, "touchend", 0);
  await expect(base).toHaveCount(0);
  await expect(page.locator(".leaflet-zoom-anim")).toHaveCount(0);
  await page.evaluate(async () => {
    dispatchEvent(new Event("release-base-tracks"));
    await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
  });
  await expect(middle).toBeInViewport();
  await touch(page, "touchstart", 150);
  await touch(page, "touchmove", 90);
  await touch(page, "touchend", 0);
  await expect(base).toBeInViewport();
  await expect(middle).toHaveCount(0);
});

test("fingers hovering near four samples per pixel keep the existing rail artwork", async ({
  page,
}) => {
  await page.goto("/?view=1046,-89,3");
  const middle = page.locator('.station-track[src$="/track-mid-1024.webp"]');
  const close = page.locator('.station-track[src$="/track-detail-1024.webp"]');
  await expect(middle).toBeInViewport();
  await touch(page, "touchstart", 120);
  for (const radius of [158, 163, 159, 164]) {
    await touch(page, "touchmove", radius);
    await page.evaluate(
      () => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve))),
    );
    await expect(middle).toBeInViewport();
  }
  await touch(page, "touchmove", 180);
  await expect(close).toBeInViewport();
  await touch(page, "touchmove", 157);
  await page.evaluate(
    () => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve))),
  );
  await expect(close).toBeInViewport();
  await touch(page, "touchend", 0);
});

test("the base tracks cover a strip missing at both higher resolutions", async ({ page }) => {
  await page.route(/\/station\/track-(?:mid|detail)-1024\.webp$/, (route) => route.abort());
  await page.goto("/?view=1046,-89,2.75");
  const base = page.locator('.station-track[src$="/track-1024.webp"]');
  await expect(base).toBeInViewport();
  await expect
    .poll(() => base.evaluate((image: HTMLImageElement) => image.naturalWidth))
    .toBeGreaterThan(0);
  await expect(page.locator('.station-track[src*="/track-mid-"]:visible')).toHaveCount(0);
});

test("fingers hovering near two samples per pixel keep the existing rail layout", async ({
  page,
}) => {
  await page.goto("/?view=1046,-89,2.25");
  const base = page.locator('.station-track[src$="/track-1024.webp"]');
  const middle = page.locator('.station-track[src$="/track-mid-1024.webp"]');
  await expect(base).toBeInViewport();
  await base.evaluate((image: HTMLImageElement) => image.decode());
  await touch(page, "touchstart", 120);
  for (const radius of [133, 137, 131, 138]) {
    await touch(page, "touchmove", radius);
    await page.evaluate(
      () => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve))),
    );
    await expect(middle).toHaveCount(0);
  }
  await touch(page, "touchmove", 150);
  await expect(middle).toBeInViewport();
  await touch(page, "touchmove", 132);
  await page.evaluate(
    () => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve))),
  );
  await expect(middle).toBeInViewport();
  await touch(page, "touchend", 0);
});

test("station margins retain previews and sharpen as they enter the screen", async ({ page }) => {
  await page.clock.setFixedTime(new Date(0));
  await page.goto("/?view=1046,-89,6");
  const middle = page.locator('.station-track[src$="/track-mid-1088.webp"]');
  const close = page.locator('.station-track[src$="/track-detail-1088.webp"]');
  const coaches = page.locator('.train-car[data-route="arverio"]:visible');
  await expect(coaches).toHaveCount(3);
  await page.waitForLoadState("networkidle");
  const west = coaches.first();
  const pixels = () =>
    west.evaluate((node: HTMLCanvasElement) => {
      const data = node.getContext("2d")?.getImageData(0, 0, node.width, node.height).data;
      return data?.some((value, i) => i % 4 === 3 && value > 200) ? node.width : 0;
    });
  await expect.poll(pixels).toBe(station.cell);
  await expect(middle).toBeAttached();
  await expect(close).toHaveCount(0);
  await expect(page.locator('.station-track[src$="/track-detail-1024.webp"]')).toBeInViewport();
  // Pan west with two fingers at constant distance, then east across the platform.
  for (const offset of [160, -170, -170]) {
    await touch(page, "touchstart", 80, -offset / 2);
    await touch(page, "touchmove", 80, offset / 2);
    await touch(page, "touchend", 0);
    if (offset > 0) {
      await expect.poll(pixels).toBeGreaterThan(station.cell);
      await expect(west).toBeInViewport();
    }
  }
  await expect(close).toBeInViewport();
  await expect.poll(() => close.evaluate((img: HTMLImageElement) => img.naturalWidth)).toBe(1024);
});
