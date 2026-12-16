import { expect, type Locator, type Page, test } from "@playwright/test";
import works from "../../src/data/concrete-works.json";
import drive from "../../src/data/resident-drives/grosse-landpartie.json";
import errand from "../../src/data/venues/besorgung-aldi.json";
import pizza from "../../src/data/venues/pizza-express.json";
import parking from "../../src/data/venues/venue-parking.json";
import { type SheetCasts, sheetCasts } from "../../src/lib/cast-shadow";
import { trains } from "../../src/lib/train-routes";
import { frameCodes, loopRoute } from "../loop-poses";
import { readRoadAssets, witness } from "../road-assets";

const roads = readRoadAssets();

// Body and shade of one vehicle canvas, in native map pixels.
function measure(vehicle: Locator) {
  return vehicle.evaluate((canvas: HTMLCanvasElement) => {
    const { width, height } = canvas;
    const pixels = canvas.getContext("2d")?.getImageData(0, 0, width, height).data;
    if (!pixels) throw Error("Canvas unavailable");
    const box = () => ({ left: width, right: -1, top: height, bottom: -1 });
    const body = { ...box(), count: 0, columns: 0, grounded: 0 };
    const shade = { ...box(), count: 0 };
    const kind = (column: number, row: number) => {
      const i = (row * width + column) * 4;
      if (pixels[i + 3] > 200) return "body";
      return pixels[i + 3] > 3 && pixels[i] + pixels[i + 1] + pixels[i + 2] < 24
        ? "shade"
        : "clear";
    };
    for (let column = 0; column < width; column++) {
      let lowest = -1;
      for (let row = 0; row < height; row++) {
        const found = kind(column, row);
        if (found === "clear") continue;
        const part = found === "body" ? body : shade;
        if (found === "body") lowest = row;
        part.count++;
        part.left = Math.min(part.left, column);
        part.right = Math.max(part.right, column);
        part.top = Math.min(part.top, row);
        part.bottom = Math.max(part.bottom, row);
      }
      if (lowest < 0) continue;
      body.columns++;
      // The shadow continues beneath the lowest painted part of the body.
      for (let row = lowest + 1; row < Math.min(height, lowest + 4); row++)
        if (kind(column, row) === "shade") {
          body.grounded++;
          break;
        }
    }
    // Canvas samples per CSS pixel of the unscaled map.
    const style = getComputedStyle(canvas);
    const density =
      width / (canvas.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight));
    return {
      density,
      body: body.count,
      shade: shade.count,
      grounded: body.grounded / body.columns,
      // How far the shade reaches past the body on each side.
      lit: (body.left - shade.left) / density,
      far: (shade.right - body.right) / density,
      above: (body.top - shade.top) / density,
      below: (shade.bottom - body.bottom) / density,
      transform: canvas.style.transform,
    };
  });
}

// Two clear straights with different headings, in close and in town views.
for (const [street, x, y, select, zoom] of [
  ["town L 265", 3292, 1104, "L 265", 6],
  ["Wangener Straße", 8228, 5323, "Wangener Straße", 6],
  ["town L 265", 3292, 1104, "L 265", 4],
] as const) {
  test(`a car on ${street} stands on a shadow cast up and to the right at zoom ${zoom}`, async ({
    page,
  }) => {
    const actor = witness(
      roads,
      (section) => section.ref === select || section.name === select,
      x,
      y,
    );
    await page.emulateMedia({ reducedMotion: "no-preference" });
    const instant = Date.UTC(2026, 0, 1) + actor.phase * 1000;
    await page.clock.install({ time: new Date(instant - 1000) });
    await page.clock.pauseAt(new Date(instant));
    await page.goto(`/?view=${actor.x},${actor.y},${zoom}`);
    const car = page.locator(`[data-vehicle="${actor.id}"]:visible`);
    await expect(car).toBeInViewport();
    // The detailed model replaces the base sprite a moment after a close view opens.
    if (zoom > 5)
      await expect
        .poll(() => car.evaluate((canvas: HTMLCanvasElement) => canvas.style.padding))
        .not.toBe("");
    const shadow = await measure(car);
    expect(shadow.shade).toBeGreaterThan(40);
    // A footprint turned to the wrong heading leaves the ends of the body without ground.
    expect(shadow.grounded).toBeGreaterThan(0.9);
    // The lit side keeps only the soft rim, on a grid of half pixels in town
    // views. The far side adds the cast shadow.
    expect(shadow.lit).toBeGreaterThan(0.2);
    expect(shadow.lit).toBeLessThan(1.8);
    expect(shadow.far).toBeGreaterThan(shadow.lit + 0.3);
  });
}

// The story vehicles of the looping scenes: an errand, the pizza delivery, a
// resident drive and the concrete mixer.
const journeys = [
  ["shopping trip", errand, "besorgung-aldi", "besorgung-aldi-car"],
  ["pizza delivery", pizza, "pizza-express", "punto"],
  ["resident drive", drive, "resident-drive-grosse-landpartie", "grosse-landpartie"],
  ["concrete mixer", works, "concrete-works", "fahrmischer"],
] as const;

// The middle of the fastest second without scenery in front.
function clearPose([, manifest, folder, id]: (typeof journeys)[number]) {
  const route = loopRoute(manifest, `${folder}/actors`, id);
  const codes = frameCodes(`${folder}/models`);
  let best = -1;
  let reach = 0;
  for (let i = 0; i + 8 < route.length; i++) {
    let run = 0;
    while (run < 9 && codes[route.pose(i + run).frame] > 0) run++;
    const from = route.pose(i);
    const to = route.pose(i + 8);
    const distance = Math.hypot(to.x - from.x, to.y - from.y);
    if (run < 9 || distance <= reach) continue;
    reach = distance;
    best = i + 4;
  }
  if (best < 0) throw new Error(`No clear pose for ${id}`);
  return { ...route.pose(best), elapsed: route.elapsed(best) };
}

// A pose where scenery hides about half of the vehicle, with the number of
// body samples that its base frame keeps. The page counts them in the sheet.
async function halfHiddenPose(
  page: Page,
  [, manifest, folder, id]: (typeof journeys)[number],
  source: string,
) {
  const route = loopRoute(manifest, `${folder}/actors`, id);
  const { whole } = sheetCasts(manifest.casts as SheetCasts);
  const poses = new Map<number, number>();
  for (let i = 0; i < route.length; i++) {
    const { frame } = route.pose(i);
    const first = whole(frame);
    if (first !== undefined && first !== frame && !poses.has(frame)) poses.set(frame, i);
  }
  const crop =
    "frame" in manifest ? manifest.frame : { width: manifest.cell, height: manifest.cell };
  const counts = await page.evaluate(
    async ({ source, columns, width, height, frames }) => {
      const image = new Image();
      image.src = source;
      await image.decode();
      const canvas = document.createElement("canvas");
      canvas.width = image.naturalWidth;
      canvas.height = image.naturalHeight;
      const ctx = canvas.getContext("2d");
      if (!ctx) throw new Error("Canvas unavailable");
      ctx.drawImage(image, 0, 0);
      const body = (frame: number) => {
        const { data } = ctx.getImageData(
          (frame % columns) * width,
          Math.floor(frame / columns) * height,
          width,
          height,
        );
        let count = 0;
        for (let i = 3; i < data.length; i += 4) if (data[i]) count++;
        return count;
      };
      return frames.map(([frame, first]) => [frame, body(frame), body(first)]);
    },
    {
      source,
      columns: manifest.columns,
      ...crop,
      frames: [...poses.keys()].map((frame) => [frame, whole(frame) as number]),
    },
  );
  const [frame, kept] = counts.reduce((best, next) =>
    Math.abs(next[1] / next[2] - 0.5) < Math.abs(best[1] / best[2] - 0.5) ? next : best,
  );
  const pose = poses.get(frame) as number;
  return { ...route.pose(pose), elapsed: route.elapsed(pose), kept };
}

// `lap` reopens the same page at a later turn of the 12-minute loop.
async function openAt(page: Page, x: number, y: number, zoom: number, elapsed: number, lap = 0) {
  await page.emulateMedia({ reducedMotion: "no-preference" });
  const instant = Date.UTC(2026, 0, 1) + lap * 720_000 + Math.round(elapsed * 1000);
  if (!lap) await page.clock.install({ time: new Date(instant - 1000) });
  await page.clock.pauseAt(new Date(instant));
  await page.goto(`/?view=${x},${y},${zoom}`);
}

// The detailed model replaces the base sprite a moment after a close view opens.
async function settled(vehicle: Locator, zoom: number, parked = false) {
  await expect(vehicle).toBeInViewport();
  if (zoom > 5)
    await expect
      .poll(async () => {
        // A parked car is repainted by the next camera pass, not by the clock.
        if (parked) await vehicle.page().clock.runFor(64);
        return vehicle.evaluate((canvas: HTMLCanvasElement) => canvas.style.padding);
      })
      .not.toBe("");
}

function expectCastShadow(shadow: Awaited<ReturnType<typeof measure>>) {
  expect(shadow.shade).toBeGreaterThan(40);
  expect(shadow.grounded).toBeGreaterThan(0.9);
  // The sun stands to the left: a soft rim there, the cast shadow to the right.
  expect(shadow.lit).toBeGreaterThan(0.2);
  expect(shadow.lit).toBeLessThan(1.8);
  expect(shadow.far).toBeGreaterThan(shadow.lit + 0.3);
}

for (const journey of journeys) {
  const [title, , , id] = journey;
  for (const zoom of [6, 4]) {
    test(`the ${title} drives on a shadow cast up and to the right at zoom ${zoom}`, async ({
      page,
    }) => {
      const pose = clearPose(journey);
      await openAt(page, pose.x, pose.y, zoom, pose.elapsed);
      const vehicle = page.locator(`canvas[data-route="${id}"]:visible`);
      await settled(vehicle, zoom);
      const before = await measure(vehicle);
      expectCastShadow(before);
      // Half a second on, the same canvas has carried body and shadow along the road.
      await page.clock.runFor(500);
      await settled(vehicle, zoom);
      const after = await measure(vehicle);
      expect(after.transform).not.toBe(before.transform);
      expectCastShadow(after);
    });
  }

  test(`a roof or crown hides the shadow of the ${title} with its body`, async ({ page }) => {
    const [, manifest, folder] = journey;
    const sheet = "sheetPath" in manifest ? manifest.sheetPath : `${folder}/actors.rgba.webp`;
    const loaded = page.waitForRequest((request) => request.url().endsWith(`/map/${sheet}`));
    const clear = clearPose(journey);
    await openAt(page, clear.x, clear.y, 4, clear.elapsed);
    const vehicle = page.locator(`canvas[data-route="${id}"]:visible`);
    await settled(vehicle, 4);
    const pose = await halfHiddenPose(page, journey, (await loaded).url());
    for (const [lap, zoom] of [4, 6].entries()) {
      await openAt(page, pose.x, pose.y, zoom, pose.elapsed, lap + 1);
      await settled(vehicle, zoom);
      const shadow = await measure(vehicle);
      // The body is the clipped frame of the sheet: exactly its samples in
      // the overview, the same share of the detailed model up close.
      const kept = shadow.body / (shadow.density / 2) ** 2 / pose.kept;
      if (zoom === 4) expect(kept).toBe(1);
      else expect(Math.abs(kept - 1)).toBeLessThan(0.2);
      // The clear part keeps its shadow.
      expect(shadow.shade / shadow.density ** 2).toBeGreaterThan(3);
      // An uncut shadow would lie on the roof, as far from the visible body
      // as the hidden half is long. A car's own shadow reaches 2.8 native pixels.
      expect(shadow.lit).toBeLessThan(2.5);
      expect(shadow.below).toBeLessThan(2.5);
      expect(shadow.far).toBeLessThan(5);
      expect(shadow.above).toBeLessThan(2.5);
    }
  });
}

test("a parked car keeps one painted shadow while the map animates", async ({ page }) => {
  await page.addInitScript(() => {
    const paints: Record<string, number> = {};
    Object.assign(window, { paints });
    const context = CanvasRenderingContext2D.prototype;
    for (const method of ["drawImage", "putImageData", "fill", "fillRect", "clearRect"] as const) {
      const original = context[method] as (...values: unknown[]) => unknown;
      Object.assign(context, {
        [method](this: CanvasRenderingContext2D, ...values: unknown[]) {
          const route = this.canvas.dataset?.route;
          if (route) paints[route] = (paints[route] ?? 0) + 1;
          return original.apply(this, values);
        },
      });
    }
  });
  const id = "venue-parking-parked-0";
  const { x, y } = loopRoute(parking, "venue-parking/actors", id).pose(0);
  for (const zoom of [6, 4]) {
    await openAt(page, x, y, zoom, 5);
    const car = page.locator(`canvas[data-route="${id}"]:visible`);
    await settled(car, zoom, true);
    expectCastShadow(await measure(car));
    const painted = () =>
      page.evaluate(
        (route) => (window as unknown as { paints: Record<string, number> }).paints[route],
        id,
      );
    const before = await painted();
    expect(before).toBeGreaterThan(0);
    // Trains and road traffic keep moving around the car park.
    await page.clock.runFor(3000);
    expect(await painted()).toBe(before);
    expectCastShadow(await measure(car));
  }
});

test("a mixer carries its shadow through the end of the world loop", async ({ page }) => {
  const second = loopRoute(works, "concrete-works/actors", "fahrmischer-2");
  // Its pose at 0 s, the instant after 719.99 s.
  let start = 0;
  for (let i = 1; i < second.length; i++) if (second.elapsed(i) < second.elapsed(start)) start = i;
  const { x, y } = second.pose(start);
  await openAt(page, x, y, 6, 719.99);
  const mixer = page.locator('canvas[data-route="fahrmischer-2"]:visible');
  await settled(mixer, 6);
  const before = await measure(mixer);
  await page.clock.runFor(20);
  const after = await measure(mixer);
  const place = ({ transform }: typeof before) =>
    (/translate\((-?[\d.]+)px, ?(-?[\d.]+)px\)/.exec(transform) ?? []).slice(1).map(Number);
  const [x0, y0] = place(before);
  const [x1, y1] = place(after);
  // 20 ms of yard traffic is a fraction of a native pixel, not a jump back to a start.
  expect(Math.hypot(x1 - x0, y1 - y0)).toBeLessThan(1);
  for (const shadow of [before, after]) {
    expect(shadow.shade).toBeGreaterThan(40);
    expect(shadow.far).toBeGreaterThan(shadow.lit + 0.3);
  }
  expect(after.shade).toBe(before.shade);
});

test("a coach behind trees takes its shade off their crowns", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  const train = trains.find(({ id }) => id === "arverio");
  if (!train) throw Error("Missing the regional train");
  // The same heading twice: in the open, then in the copse south of the town.
  async function middle(second: number) {
    const pose = train?.coachPose(train.position(second) + train.coaches[1].shift, 1);
    if (!pose) throw Error("Missing coach");
    await page.clock.setFixedTime(new Date(Date.UTC(2026, 0, 1) + second * 1000));
    await page.goto(`/?view=${pose.x},${pose.y},5&at=${second}`);
    const coach = page.locator('.rural-coach[data-route="arverio"]').nth(1);
    await expect(coach).toBeVisible();
    return { coach, heading: pose.heading };
  }
  const open = await middle(65.3);
  await expect.poll(async () => (await measure(open.coach)).body).toBeGreaterThan(5000);
  const whole = await measure(open.coach);
  const copse = await middle(306);
  expect(copse.heading).toBe(open.heading);
  // The mask arrives after the artwork.
  await expect.poll(async () => (await measure(copse.coach)).body / whole.body).toBeLessThan(0.5);
  const hidden = await measure(copse.coach);
  expect(hidden.body).toBeGreaterThan(0);
  expect(hidden.shade / whole.shade).toBeLessThan(hidden.body / whole.body + 0.1);
});
