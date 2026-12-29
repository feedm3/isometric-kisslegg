import { expect, type Response, test } from "@playwright/test";
import loops from "../../src/data/encounter-loops.json";
import encounters from "../../src/data/encounters.json";
import dressing from "../../src/data/scene-dressing.json";
import type { LoopManifest } from "../../src/lib/looping-scene";
import { painted } from "./neighbourhood-helpers";

const cells: Record<string, Record<string, LoopManifest>> = dressing;
const stories: Record<string, LoopManifest> = loops;
const folder = "/map/scene-dressing/";

test("an unrelated area requests no scene dressing", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  const responses: Response[] = [];
  page.on("response", (response) => {
    if (response.url().includes(folder)) responses.push(response);
  });
  await page.goto("/#segelflug");
  await expect(page.locator(".sailplane").first()).toBeAttached();
  await page.waitForLoadState("networkidle");
  expect(responses.map((response) => response.url())).toEqual([]);
  // The opening view shows the Rathausplatz from afar. It may fetch the base
  // tier of the market, ice-cream terrace and the flea market at the pond.
  const stories = new Set<string>();
  page.on("response", (response) => {
    if (response.url().includes("/map/encounters/")) {
      stories.add(response.url().split("/map/encounters/")[0]);
    }
  });
  await page.goto("/");
  await page.waitForLoadState("networkidle");
  const bytes = { "apfel-im-hut": 0, eisnase: 0, baerenexpress: 0 };
  // A new release of one market must leave the other two cacheable.
  const versions = new Map<string, string>();
  // One ground image and one pack each, however many cells stand around the story.
  expect(responses.map((r) => r.url().split(folder)[1]).sort()).toEqual(
    Object.keys(bytes)
      .flatMap((key) => [`${key}/actors.pack`, `${key}/ground.webp`])
      .sort(),
  );
  for (const response of responses) {
    const path = response.url().split(folder)[1];
    const [scene] = path.split("/");
    const version = response.url().split(folder)[0];
    if (versions.has(scene)) expect(version).toBe(versions.get(scene));
    versions.set(scene, version);
    bytes[scene as keyof typeof bytes] += (await response.body()).length;
  }
  expect(new Set(versions.values()).size).toBe(3);
  expect(stories.size).toBeGreaterThan(1);
  for (const version of versions.values()) expect(stories.has(version)).toBe(false);
  expect(bytes["apfel-im-hut"]).toBeLessThan(20_000);
  expect(bytes.eisnase).toBeLessThan(7_000);
  expect(bytes.baerenexpress).toBeLessThan(22_000);
});

for (const [id, around] of Object.entries(cells)) {
  test(`${id} is dressed about its anchor within the byte budgets`, async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.clock.setFixedTime(new Date(0));
    const responses: Response[] = [];
    page.on("response", (response) => {
      if (response.url().includes(`${folder}${id}/`)) responses.push(response);
    });
    const site = encounters.find((entry) => entry.id === id);
    if (!site) throw Error(`Missing encounter ${id}`);
    await page.goto(`/?view=${site.point.join(",")},6`);
    const story = page.locator(`canvas[data-map-activity="${id}"]`);
    await expect(story).toHaveCount(1);
    await expect.poll(() => painted(story)).toBe(true);
    const scale = 8; // CSS pixels per native pixel at zoom 6
    const manifest = stories[id];
    const close = manifest.details?.at(-1);
    if (!close) throw Error("Missing close-up tier");
    await expect
      .poll(() => story.evaluate((canvas: HTMLCanvasElement) => canvas.width))
      .toBe(close.groups[0].frame.width);
    const anchor = await story.evaluate(
      (canvas, [x, y]) => {
        const box = canvas.getBoundingClientRect();
        return [box.x + x, box.y + y];
      },
      [
        ((manifest.anchorX * close.scale - close.groups[0].frame.left) * scale) /
          (manifest.density * close.scale),
        ((manifest.anchorY * close.scale - close.groups[0].frame.top) * scale) /
          (manifest.density * close.scale),
      ],
    );
    if (manifest.decor) {
      // Both tiers of the ground layer sit where the generator painted them.
      const tile = page.locator(`img.scene-decor-tile[src*="${folder}${id}/ground-close"]`);
      await expect(tile).toBeVisible();
      await expect(page.locator(`img.scene-base-decor[src*="${folder}${id}/ground"]`)).toBeHidden();
      const box = await tile.boundingBox();
      if (!box) throw Error("Missing ground layer");
      expect((box.x - anchor[0]) / scale).toBeCloseTo(manifest.decor.left - site.point[0], 1);
      expect((box.y - anchor[1]) / scale).toBeCloseTo(manifest.decor.top - site.point[1], 1);
      expect(box.width / scale).toBeCloseTo(manifest.decor.width, 1);
    }
    for (const [name, cell] of Object.entries(around)) {
      const canvas = page.locator(`canvas[data-actor^="scene-dressing/${id}/${name}/"]`);
      await expect(canvas, name).toHaveCount(1);
      await expect.poll(() => painted(canvas), name).toBe(true);
      // A cell belongs to the story. It is no map target of its own.
      await expect(canvas).not.toHaveAttribute("data-map-activity");
      const detail = cell.details?.at(-1)?.groups[0];
      if (!detail) throw Error("Missing cell close-up");
      await expect
        .poll(() => canvas.evaluate((node: HTMLCanvasElement) => node.width), name)
        .toBe(detail.frame.width);
      const [x, y] = cell.routes[0].point ?? [];
      const box = await canvas.boundingBox();
      if (!box) throw Error(`Missing cell ${name}`);
      const density = cell.density * (cell.details?.at(-1)?.scale ?? 1);
      const left = x - (cell.anchorX * (density / cell.density) - detail.frame.left) / density;
      const top = y - (cell.anchorY * (density / cell.density) - detail.frame.top) / density;
      expect((box.x - anchor[0]) / scale, name).toBeCloseTo(left - site.point[0], 1);
      expect((box.y - anchor[1]) / scale, name).toBeCloseTo(top - site.point[1], 1);
    }
    await page.waitForLoadState("networkidle");
    const sizes = new Map<string, number>();
    for (const response of responses) {
      const path = response.url().split(`${folder}${id}/`)[1];
      expect(sizes.has(path), `${path} is requested once`).toBe(false);
      sizes.set(path, (await response.body()).length);
    }
    expect([...sizes.keys()].sort()).toEqual(
      [
        "actors.pack",
        "close.pack",
        ...(manifest.decor ? ["ground-close.webp", "ground.webp"] : []),
      ].sort(),
    );
    for (const [path, bytes] of sizes)
      if (path.endsWith(".webp")) expect(bytes, path).toBeLessThan(15_000);
    // An ordinary encounter budget per cell over its three tiers.
    for (const [name, cell] of Object.entries(around)) {
      const parts = [cell.sheetPath, ...(cell.details ?? []).map(({ groups }) => groups[0].art)];
      expect(parts).toHaveLength(3);
      const bytes = parts.reduce((sum, part) => sum + Number(part?.match(/#\d+,(\d+)/)?.[1]), 0);
      expect(bytes, name).toBeLessThan(60_000);
    }
  });
}

test("the ice-cream terrace shares one close pack while either cell stays in view", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.setViewportSize({ width: 900, height: 512 });
  let requests = 0;
  await page.route(`**${folder}eisnase/close.pack`, (route) => {
    requests++;
    return route.continue();
  });
  const cell = (name: string) =>
    page.locator(`canvas[data-actor^="scene-dressing/eisnase/${name}/"]`);
  const pigeons = cell("tauben");
  const table = cell("tisch");
  const closeWidth = (name: "tauben" | "tisch") =>
    dressing.eisnase[name].details.at(-1)?.groups[0].frame.width;
  const pan = async (direction: "ArrowUp" | "ArrowDown", steps: number) => {
    for (let i = 0; i < steps; i++) await page.keyboard.press(direction);
  };

  // The pigeons finish decoding before the table enters the viewport.
  await page.goto("/?view=1862,1166,7");
  await expect(pigeons).toHaveJSProperty("width", closeWidth("tauben"));
  await expect(table).toHaveJSProperty("width", dressing.eisnase.tisch.frame.width);
  await pan("ArrowDown", 2);
  await expect(table).toHaveJSProperty("width", closeWidth("tisch"));
  expect(requests).toBe(1);

  // Leave the first cell, keep the second visible, then revisit the first.
  await pan("ArrowDown", 2);
  await expect(pigeons).toHaveJSProperty("width", dressing.eisnase.tauben.frame.width);
  await pan("ArrowUp", 2);
  await expect(pigeons).toHaveJSProperty("width", closeWidth("tauben"));
  expect(requests).toBe(1);

  // After the last cell leaves, a new visit goes back to the HTTP cache.
  await pan("ArrowUp", 7);
  await expect(pigeons).toHaveJSProperty("width", dressing.eisnase.tauben.frame.width);
  await expect(table).toHaveJSProperty("width", dressing.eisnase.tisch.frame.width);
  await pan("ArrowDown", 5);
  await expect(pigeons).toHaveJSProperty("width", closeWidth("tauben"));
  expect(requests).toBe(2);
});

test("the hikers never appear at the map origin while the station story loads", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date(0));
  const held = Promise.withResolvers<void>();
  const story = "**/map/encounters/endlich-da/actors.rgba.webp";
  await page.route(story, async (route) => {
    await held.promise;
    await route.continue();
  });
  const hikers = page.locator('canvas[data-actor^="scene-dressing/endlich-da/wanderer/"]');
  const requested = page.waitForRequest(story);
  try {
    // Both the unpositioned origin and the actual hikers fit in this view.
    await page.goto("/?view=600,0,2.5", { waitUntil: "domcontentloaded" });
    await requested;
    await expect(hikers).toHaveCount(1);
    expect(await painted(hikers)).toBe(false);
    await expect(hikers).toBeHidden();
  } finally {
    held.resolve();
  }
  await expect.poll(() => painted(hikers)).toBe(true);
  const box = await hikers.boundingBox();
  const map = await page.locator(".map-canvas").boundingBox();
  if (!box || !map) throw Error("Missing hikers or map");
  expect(box.x).toBeGreaterThan(map.x + map.width / 2 + 350);
});

test("the paused ice cream scene paints before its stalled companions join", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date(719_990));
  const held = Promise.withResolvers<void>();
  const requested = Promise.withResolvers<void>();
  await page.route(`**${folder}eisnase/actors.pack`, async (route) => {
    requested.resolve();
    await held.promise;
    await route.continue();
  });
  const story = page.locator('canvas[data-map-activity="eisnase"]');
  const companions = page.locator('canvas[data-actor^="scene-dressing/eisnase/"]');
  try {
    await page.goto("/#eisnase", { waitUntil: "domcontentloaded" });
    await requested.promise;
    await expect.poll(() => painted(story)).toBe(true);
    await expect(
      page.locator(`img.scene-decor-tile[src*="${folder}eisnase/ground-close"]`),
    ).toBeVisible();
    await expect(companions).toHaveCount(0);
  } finally {
    held.resolve();
  }
  // No camera move or animation tick should be needed to paint the delayed pack.
  await expect(companions).toHaveCount(2);
  for (const name of ["tisch", "tauben"]) {
    const canvas = page.locator(`canvas[data-actor^="scene-dressing/eisnase/${name}/"]`);
    await expect.poll(() => painted(canvas)).toBe(true);
  }
  await expect(story).toHaveCount(1);
});

test("a story that fails while its companions load is rebuilt once", async ({ page }) => {
  const site = encounters.find((entry) => entry.id === "ufo-landung");
  if (!site) throw Error("Missing saucer");
  await page.clock.install();
  const held = Promise.withResolvers<void>();
  let failures = 0;
  await page.route("**/map/encounters/ufo-landung/actors.rgba.webp", async (route) => {
    if (failures++) await route.continue();
    else await route.abort();
  });
  await page.route(`**${folder}ufo-landung/actors.pack`, async (route) => {
    await held.promise;
    await route.continue();
  });
  await page.goto(`/?view=${site.point.join(",")},6`);
  await expect.poll(() => failures).toBe(1);
  const companions = page.locator('canvas[data-actor^="scene-dressing/ufo-landung/"]');
  const late = page.waitForResponse(`**${folder}ufo-landung/actors.pack`);
  held.resolve();
  await (await late).finished();
  await page.clock.runFor(1000);
  await expect(companions).toHaveCount(0);
  // The scene retries half a minute after the failure.
  await page.clock.runFor(30_000);
  await expect(page.locator('canvas[data-map-activity="ufo-landung"]')).toHaveCount(1);
  await expect(companions).toHaveCount(Object.keys(cells["ufo-landung"]).length);
});

test("the cows around the saucer move with it and open its story", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  const site = encounters.find((entry) => entry.id === "ufo-landung");
  if (!site) throw Error("Missing saucer");
  await page.clock.setFixedTime(new Date(0));
  await page.goto(`/?view=${site.point.join(",")},6`);
  const cow = page.locator('canvas[data-actor^="scene-dressing/ufo-landung/kuh-links/"]');
  await expect.poll(() => painted(cow)).toBe(true);
  await page.waitForLoadState("networkidle");
  const frame = () => cow.evaluate((canvas: HTMLCanvasElement) => canvas.toDataURL());
  const still = await frame();
  await page.clock.setFixedTime(new Date(1500));
  await expect.poll(frame).toBe(still);
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await expect.poll(frame).not.toBe(still);
  // Chestnut flank: sunlit tone of the pasture scene's #ab5130.
  const flank = await cow.evaluate((canvas: HTMLCanvasElement) => {
    const box = canvas.getBoundingClientRect();
    const pixels = canvas.getContext("2d")?.getImageData(0, 0, canvas.width, canvas.height).data;
    if (!pixels) throw Error("No canvas");
    for (let i = 0; i < pixels.length; i += 4) {
      if (pixels[i + 3] !== 255 || pixels[i] < 150 || pixels[i + 1] > 110 || pixels[i + 2] > 80)
        continue;
      const pixel = i / 4;
      return {
        x: box.x + (((pixel % canvas.width) + 2.5) * box.width) / canvas.width,
        y: box.y + ((Math.floor(pixel / canvas.width) + 2.5) * box.height) / canvas.height,
      };
    }
    throw Error("Cow missing");
  });
  await page.mouse.click(flank.x, flank.y);
  await expect(page.locator(".discovery-caption")).toContainText("Einmal Allgäuer, bitte!");
});

test("the market rows stand behind the apple stall and open its story", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  const site = encounters.find((entry) => entry.id === "apfel-im-hut");
  if (!site) throw Error("Missing market");
  await page.clock.setFixedTime(new Date(0));
  await page.goto(`/?view=${site.point.join(",")},6`);
  const story = page.locator('canvas[data-map-activity="apfel-im-hut"]');
  const cell = (name: string) =>
    page.locator(`canvas[data-actor^="scene-dressing/apfel-im-hut/${name}/"]`);
  const order = (canvas: typeof story) =>
    canvas.evaluate((node) => Number(getComputedStyle(node).zIndex));
  await expect.poll(() => painted(cell("baecker"))).toBe(true);
  await page.waitForLoadState("networkidle");
  // Every row lies north of the story, so the apple stall is drawn over them.
  const front = await order(story);
  for (const name of Object.keys(cells["apfel-im-hut"]))
    expect(await order(cell(name)), name).toBeLessThan(front);
  // The musicians play behind the butcher's row.
  expect(await order(cell("musik"))).toBeLessThan(await order(cell("wurst")));
  // Ochre awning stripe of the bread stall: sunlit tone of #d99a3a.
  const stripe = await cell("baecker").evaluate((canvas: HTMLCanvasElement) => {
    const box = canvas.getBoundingClientRect();
    const pixels = canvas.getContext("2d")?.getImageData(0, 0, canvas.width, canvas.height).data;
    if (!pixels) throw Error("No canvas");
    for (let i = 0; i < pixels.length; i += 4) {
      const [r, g, b, a] = pixels.subarray(i, i + 4);
      if (a !== 255 || r < 200 || g < 130 || g > 175 || b > 90) continue;
      const pixel = i / 4;
      return {
        x: box.x + (((pixel % canvas.width) + 2.5) * box.width) / canvas.width,
        y: box.y + ((Math.floor(pixel / canvas.width) + 2.5) * box.height) / canvas.height,
      };
    }
    throw Error("Awning missing");
  });
  await page.mouse.click(stripe.x, stripe.y);
  await expect(page.locator(".discovery-caption")).toContainText("Ein Apfel im Hut");
});

test("the paddock fence passes behind and in front of the hat thief", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  const site = encounters.find((entry) => entry.id === "strohhutdieb");
  if (!site) throw Error("Missing paddock");
  await page.clock.setFixedTime(new Date(0));
  await page.goto(`/?view=${site.point.join(",")},6`);
  const story = page.locator('canvas[data-map-activity="strohhutdieb"]');
  const cell = (name: string) =>
    page.locator(`canvas[data-actor^="scene-dressing/strohhutdieb/${name}/"]`);
  const order = (canvas: typeof story) =>
    canvas.evaluate((node) => Number(getComputedStyle(node).zIndex));
  for (const name of Object.keys(cells.strohhutdieb))
    await expect.poll(() => painted(cell(name)), name).toBe(true);
  await page.waitForLoadState("networkidle");
  const horse = await order(story);
  // North and east runs and the pony stand behind the horse, the south and
  // west runs in front of it. The guests lean on the south run from outside.
  for (const name of ["zaun-nord", "zaun-ost", "pony"])
    expect(await order(cell(name)), name).toBeLessThan(horse);
  for (const name of ["zaun-sued", "zaun-west", "zaungaeste"])
    expect(await order(cell(name)), name).toBeGreaterThan(horse);
  expect(await order(cell("zaun-nord"))).toBeLessThan(await order(cell("pony")));
  expect(await order(cell("zaungaeste"))).toBeGreaterThan(await order(cell("zaun-sued")));
  // Dun flank of the Haflinger: sunlit tone of #cf9455.
  const flank = await cell("pony").evaluate((canvas: HTMLCanvasElement) => {
    const box = canvas.getBoundingClientRect();
    const pixels = canvas.getContext("2d")?.getImageData(0, 0, canvas.width, canvas.height).data;
    if (!pixels) throw Error("No canvas");
    for (let i = 0; i < pixels.length; i += 4) {
      const [r, g, b, a] = pixels.subarray(i, i + 4);
      if (a !== 255 || r < 185 || g < 125 || g > 170 || b < 60 || b > 120) continue;
      const pixel = i / 4;
      return {
        x: box.x + (((pixel % canvas.width) + 2.5) * box.width) / canvas.width,
        y: box.y + ((Math.floor(pixel / canvas.width) + 2.5) * box.height) / canvas.height,
      };
    }
    throw Error("Pony missing");
  });
  await page.mouse.click(flank.x, flank.y);
  await expect(page.locator(".discovery-caption")).toContainText("Wer hat meinen Strohhut?");
});

test("the flea market stands around the toy train", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  const site = encounters.find((entry) => entry.id === "baerenexpress");
  if (!site) throw Error("Missing flea market");
  await page.clock.setFixedTime(new Date(0));
  await page.goto(`/?view=${site.point.join(",")},6`);
  const order = (canvas: ReturnType<typeof page.locator>) =>
    canvas.evaluate((node) => Number(getComputedStyle(node).zIndex));
  const cell = (name: string) =>
    page.locator(`canvas[data-actor^="scene-dressing/baerenexpress/${name}/"]`);
  for (const name of Object.keys(cells.baerenexpress))
    await expect.poll(() => painted(cell(name)), name).toBe(true);
  const train = await order(page.locator('canvas[data-map-activity="baerenexpress"]'));
  for (const name of ["kuscheltiere", "kuchen"])
    expect(await order(cell(name)), name).toBeLessThan(train);
  for (const name of ["buecher", "spielzeug", "kinderwagen"])
    expect(await order(cell(name)), name).toBeGreaterThan(train);
  // The family looks on from the front, the stalls open the story as well.
  const family = await cell("kinderwagen").boundingBox();
  if (!family) throw Error("Missing family");
  // The pram's hood, 1.9 px left of the cell's anchor and 2.2 px above it.
  const [x, y] = cells.baerenexpress.kinderwagen.routes[0].point ?? [];
  const map = await page.locator(".map-canvas").boundingBox();
  if (!map) throw Error("Missing map");
  await page.mouse.click(
    map.x + map.width / 2 + 8 * (x - 1.9 - site.point[0]),
    map.y + map.height / 2 + 8 * (y - 0.4 - site.point[1]),
  );
  await expect(page.locator(".discovery-caption")).toContainText("Einmal um den Bären, bitte!");
});

test("the herd and the farm dog react on the beat of their stories", async ({ page }) => {
  // First opaque row of a cell's canvas, in native pixels from its top.
  const top = (id: string, name: string) =>
    page
      .locator(`canvas[data-actor^="scene-dressing/${id}/${name}/"]`)
      .evaluate((canvas: HTMLCanvasElement) => {
        const pixels = canvas
          .getContext("2d")
          ?.getImageData(0, 0, canvas.width, canvas.height).data;
        if (!pixels) throw Error("No canvas");
        const first = pixels.findIndex((value, index) => index % 4 === 3 && value === 255);
        return first < 0
          ? -1
          : Math.floor(first / 4 / canvas.width) /
              (canvas.width / canvas.getBoundingClientRect().width) /
              8;
      });
  // Loop seconds of the calm pose and of the reaction: the calf sneezes
  // 3.4 s into its 6 s, the cat leaps 2.5 s into its 5 s. At the flea market
  // the younger brother hops when the robot arrives, 3 s into the 6 s. The
  // travellers wave while the child is up, from 1.8 s.
  for (const [id, name, calm, beat, rise] of [
    ["hatschi", "kuh-schreck", 500, 4000, 1.2],
    ["heuballett", "hund", 500, 2500, 0.4],
    ["baerenexpress", "spielzeug", 500, 3250, 0.3],
    ["endlich-da", "empfang", 0, 2500, 0.5],
  ] as const) {
    const site = encounters.find((entry) => entry.id === id);
    if (!site) throw Error(`Missing ${id}`);
    await page.clock.setFixedTime(new Date(calm));
    await page.goto(`/?view=${site.point.join(",")},6`);
    const canvas = page.locator(`canvas[data-actor^="scene-dressing/${id}/${name}/"]`);
    await expect.poll(() => painted(canvas)).toBe(true);
    await page.waitForLoadState("networkidle");
    await expect.poll(() => top(id, name)).toBeGreaterThan(0);
    const before = await top(id, name);
    await page.clock.setFixedTime(new Date(beat));
    // The head comes up by at least `rise` native pixels.
    await expect.poll(() => top(id, name), `${id}/${name}`).toBeLessThan(before - rise);
  }
});
