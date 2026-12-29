import { devices, expect, type Page, test } from "@playwright/test";
import atlasResidents from "../../src/data/atlas-residents.json";
import discoveries from "../../src/data/resident-discoveries.json";
import { painted, stopTime, toggleMotion } from "./neighbourhood-helpers";

test.use({ ...devices["Pixel 7"], reducedMotion: "reduce" });

const actors = "canvas.atlas-resident";
const { witnesses, cellSize } = atlasResidents;
const towns = ["Kißlegg", "Zaisenhofen", "Schönenberg", "Rempertshofen", "Schattenhof"];
// Every resident of the atlas arrives in this one fingerprinted file.
const bundle = /\/_atlas\/[a-f0-9]+\/map\/atlas-residents\/cells\.json$/;

function witness(name: string) {
  const town = witnesses.find(({ location }) => location === name);
  if (!town) throw Error(`Missing occupied settlement witness: ${name}`);
  return town;
}

function view(point: number[], zoom = 5) {
  return `/?view=${point.join(",")},${zoom}`;
}

function cell(point: number[]) {
  return point.map((n) => Math.floor(n / cellSize)).join("_");
}

function attachedCells(page: Page) {
  return page
    .locator(actors)
    .evaluateAll((nodes) => [...new Set(nodes.map((node) => node.getAttribute("data-cell")))]);
}

async function visibleArt(page: Page, point: number[]) {
  const actor = page.locator(`${actors}[data-x="${point[0]}"][data-y="${point[1]}"]`);
  await expect.poll(() => painted(actor), { message: `Drawn residents near ${point}` }).toBe(true);
}

test("actual household artwork loads locally across the town, outer village and hamlet", async ({
  page,
}, testInfo) => {
  const resources: string[] = [];
  page.on("request", (req) => resources.push(new URL(req.url()).pathname));
  for (const town of towns) {
    resources.length = 0;
    const { point } = witness(town);
    await page.goto(view(point));
    await visibleArt(page, point);
    await page.waitForLoadState("networkidle");
    // One request brings the rows of the whole atlas, wherever the camera opens.
    expect(resources.filter((url) => url.includes("/atlas-residents/cells"))).toEqual([
      expect.stringMatching(bundle),
    ]);
    // Only the cells under the camera attach their residents. At zoom 5 the
    // phone covers less than one cell along each axis.
    const cells = await attachedCells(page);
    expect(cells).toContain(cell(point));
    for (const key of cells) {
      const [col, row] = String(key).split("_").map(Number);
      expect(Math.abs(col - Math.floor(point[0] / cellSize))).toBeLessThanOrEqual(1);
      expect(Math.abs(row - Math.floor(point[1] / cellSize))).toBeLessThanOrEqual(1);
    }
    const canvases = await page.locator(actors).count();
    expect(canvases).toBeGreaterThan(0);
    expect(canvases).toBeLessThan(80);
    const screenshot = testInfo.outputPath(`${town}.png`);
    await page.screenshot({ path: screenshot });
    await testInfo.attach(town, { path: screenshot, contentType: "image/png" });
  }
  resources.length = 0;
  await page.goto("/#region");
  await expect(page.locator(".leaflet-tile-loaded").first()).toBeVisible();
  await page.waitForLoadState("networkidle");
  await expect(page.locator(actors)).toHaveCount(0);
  expect(resources.filter((url) => url.includes("/map/atlas-residents/"))).toEqual([]);
});

test("the phone's opening view leaves offscreen households unloaded", async ({ page }) => {
  const rows: string[] = [];
  page.on("request", (req) => {
    if (bundle.test(req.url())) rows.push(req.url());
  });
  await page.goto("/", { waitUntil: "networkidle" });
  await expect(page.locator(".leaflet-tile-loaded").first()).toBeVisible();
  await expect(page.locator(actors)).toHaveCount(0);
  expect(rows).toEqual([]);
});

test("the open meadow skips household data until the first visit to a garden", async ({ page }) => {
  const garden = witness("Kißlegg").point;
  const meadow = view([995, 9469], 6);
  const requests: string[] = [];
  page.on("request", (req) => {
    if (req.url().includes("/map/atlas-residents/")) requests.push(req.url());
  });
  await page.goto(meadow, { waitUntil: "networkidle" });
  await expect(page.locator("canvas.regional-detail").first()).toBeVisible();
  expect(requests).toEqual([]);
  await page.evaluate(
    ([near, far]) => {
      history.pushState(history.state, "", near);
      history.pushState(history.state, "", far);
    },
    [view(garden), meadow],
  );
  await page.goBack();
  await visibleArt(page, garden);
  expect(requests.filter((url) => bundle.test(url))).toHaveLength(1);
});

test("returning through browser history unloads distant houses in the same map", async ({
  page,
}) => {
  const town = witness("Kißlegg").point;
  const village = witness("Zaisenhofen").point;
  let transfers = 0;
  page.on("request", (req) => {
    if (bundle.test(new URL(req.url()).pathname)) transfers++;
  });
  await page.goto(view(town));
  await visibleArt(page, town);
  // Seed the two shareable cameras as same-document history entries, then use real Back/Forward.
  await page.evaluate(
    ([villageUrl, townUrl]) => {
      history.pushState(history.state, "", villageUrl);
      history.pushState(history.state, "", townUrl);
    },
    [view(village), view(town)],
  );
  for (let visit = 0; visit < 2; visit++) {
    await page.goBack();
    await visibleArt(page, village);
    await expect(page.locator(`${actors}[data-cell="${cell(town)}"]`)).toHaveCount(0);
    await page.goForward();
    await visibleArt(page, town);
    await expect(page.locator(`${actors}[data-cell="${cell(village)}"]`)).toHaveCount(0);
  }
  // The canvases of the place left behind are released; its rows are not fetched again.
  expect(transfers).toBe(1);
});

test("leaving the residents' zoom cancels the transfer of their file and returning restarts it", async ({
  page,
}) => {
  const { point } = witness("Zaisenhofen");
  const failures: string[] = [];
  page.on("requestfailed", (req) => {
    if (bundle.test(new URL(req.url()).pathname)) failures.push(req.failure()?.errorText ?? "");
  });
  let attempts = 0;
  await page.route("**/map/atlas-residents/cells.json", async (route) => {
    attempts++;
    // The first transfer never completes while the camera is on the village.
    if (attempts > 1) await route.continue();
  });
  await page.goto(view(point));
  await expect.poll(() => attempts).toBe(1);
  await page.evaluate(
    ([far, near]) => {
      history.pushState(history.state, "", far);
      history.pushState(history.state, "", near);
    },
    [view(point, 1), view(point)],
  );
  await page.goBack();
  await expect.poll(() => failures).toEqual(["net::ERR_ABORTED"]);
  await expect(page.locator(actors)).toHaveCount(0);
  await expect(page.locator(".scene-errors")).toBeEmpty();
  await page.goForward();
  await visibleArt(page, point);
  expect(attempts).toBe(2);
});

test("the failed resident file can recover while its shared camera remains paused", async ({
  page,
}) => {
  await stopTime(page);
  const { point } = witness("Zaisenhofen");
  let attempts = 0;
  await page.route("**/map/atlas-residents/cells.json", async (route) => {
    attempts++;
    if (attempts === 1) await route.fulfill({ status: 503, body: "Offline" });
    else await route.continue();
  });
  await page.goto(view(point));
  await expect(page.locator(".scene-errors")).not.toBeEmpty();
  await expect(page.locator(actors)).toHaveCount(0);
  await page.clock.fastForward(31000);
  await expect
    .poll(async () => {
      await page.clock.runFor(64);
      return painted(page.locator(`${actors}[data-cell="${cell(point)}"]`));
    })
    .toBe(true);
  await expect(page.locator(".scene-errors")).toBeEmpty();
  expect(attempts).toBe(2);
});

test("a village resident moves at inspection zoom and respects the phone motion switch", async ({
  page,
}) => {
  await stopTime(page);
  const { point } = witness("Zaisenhofen");
  await page.goto(view(point, 6));
  const household = page.locator(`${actors}[data-cell="${cell(point)}"][data-density="12"]`);
  await expect
    .poll(async () => {
      await page.clock.runFor(64);
      return painted(household);
    })
    .toBe(true);
  await page.waitForLoadState("networkidle");
  const poses = () =>
    household.evaluateAll((nodes) => nodes.map((node) => (node as HTMLCanvasElement).toDataURL()));
  const initial = await poses();
  await page.clock.runFor(800);
  expect(await poses()).toEqual(initial);
  await toggleMotion(page);
  await expect
    .poll(async () => {
      await page.clock.runFor(350);
      return poses();
    })
    .not.toEqual(initial);
});

test("a village garden and a pair of lake birds can be discovered on the map and shared", async ({
  page,
}, testInfo) => {
  const birds = discoveries.find((site) => site.styleIndex === 14);
  if (!birds) throw Error("Missing lake-bird discovery");
  for (const site of [witness("Schönenberg"), birds]) {
    await page.goto(view(site.point, 6));
    const artwork = page.locator(`${actors}[data-map-activity="${site.id}"]`);
    await expect.poll(() => painted(artwork)).toBe(true);
    const label = await artwork.getAttribute("aria-label");
    if (!label) throw Error("Missing discovery name");
    await artwork.tap();
    const caption = page.locator(".discovery-caption");
    await expect(caption).toContainText(label);
    await expect(page).toHaveURL(new RegExp(`#${site.id}$`));
    await page.reload();
    await expect(caption).toContainText(label);
    await expect.poll(() => painted(artwork)).toBe(true);
    await page.waitForLoadState("networkidle");
    const screenshot = testInfo.outputPath(`${site.id}.png`);
    await page.screenshot({ path: screenshot });
    await testInfo.attach(site.id, { path: screenshot, contentType: "image/png" });
    await caption.getByRole("button", { name: "Szenentitel schließen" }).tap();
    await page.getByRole("button", { name: "Entdecken", exact: true }).tap();
    await expect(page.getByRole("list", { name: "Szenen" })).toBeVisible();
    await expect(
      page.getByRole("list", { name: "Szenen" }).getByText(label, { exact: true }),
    ).toHaveCount(0);
  }
});

test("the base resident remains painted if close-up artwork is unavailable", async ({ page }) => {
  const { point, styleIndex } = witness("Schönenberg");
  let failedDetail = 0;
  await page.route(`**/map/atlas-residents/art/${styleIndex}-12.rgba.webp`, async (route) => {
    failedDetail++;
    await route.abort("connectionreset");
  });
  await page.goto(view(point, 6));
  await visibleArt(page, point);
  await page.waitForLoadState("networkidle");
  expect(failedDetail).toBe(1);
  const subject = page.locator(`${actors}[data-x="${point[0]}"][data-y="${point[1]}"]`);
  expect(Number(await subject.getAttribute("data-density"))).toBeLessThan(12);
  await expect.poll(() => painted(subject)).toBe(true);
});

test("a wide settlement overview bounds the cells and residents it attaches", async ({ page }) => {
  await page.setViewportSize({ width: 1920, height: 1080 });
  const styles = new Set<string>();
  page.on("request", (req) => {
    const path = new URL(req.url()).pathname;
    if (path.includes("/map/atlas-residents/art/")) styles.add(path.split("/").at(-1) ?? "");
  });
  await page.goto(view(witness("Kißlegg").point, 2));
  await expect.poll(() => painted(page.locator(actors))).toBe(true);
  await page.waitForLoadState("networkidle");
  // This camera spans a large part of the central town at the base-art tier.
  const count = await page.locator(actors).count();
  const variety = await page
    .locator(actors)
    .evaluateAll((nodes) => new Set(nodes.map((node) => node.getAttribute("data-style"))).size);
  expect(variety).toBeGreaterThanOrEqual(10);
  expect(count).toBeLessThanOrEqual(160);
  // Residents come from the cells closest to the centre of this camera.
  const cells = await attachedCells(page);
  expect(cells.length).toBeGreaterThan(20);
  expect(cells.length).toBeLessThanOrEqual(96);
  expect([...styles]).toEqual(["base.rgba.webp"]);
});

test("neighbouring gardens keep repeated gestures apart at street and town zoom", async ({
  page,
}) => {
  for (const [width, height, zoom] of [
    [393, 820, 4],
    [1440, 900, 2.5],
    [1440, 900, 4],
  ]) {
    await page.setViewportSize({ width, height });
    await page.goto(view([1000, 930], zoom));
    await expect.poll(() => painted(page.locator(actors))).toBe(true);
    await page.waitForLoadState("networkidle");
    const result = await page.evaluate(() => {
      const area = document.querySelector(".map-canvas")?.getBoundingClientRect();
      if (!area) throw Error("Missing map canvas");
      const households = [
        ...document.querySelectorAll<HTMLCanvasElement>(
          "canvas.atlas-resident, canvas.neighbourhood-resident",
        ),
      ]
        .filter((el) => el.checkVisibility() && el.width > 0)
        .map((el) => {
          const box = el.getBoundingClientRect();
          const route = el.dataset.route?.split("-")[0] ?? "";
          const styles: Record<string, string> = {
            lesestunde: "0",
            blumenpflege: "1",
            blumendusche: "1",
            hofkehren: "2",
            gartenmusik: "9",
          };
          return {
            style: el.dataset.style ?? styles[route] ?? route,
            x: box.x + box.width / 2,
            y: box.y + box.height / 2,
          };
        })
        .filter(
          (p) => p.x >= area.left && p.x <= area.right && p.y >= area.top && p.y <= area.bottom,
        );
      let nearest = Infinity;
      for (let i = 0; i < households.length; i++) {
        const a = households[i];
        for (const b of households.slice(i + 1)) {
          if (a.style === b.style) nearest = Math.min(nearest, Math.hypot(a.x - b.x, a.y - b.y));
        }
      }
      return { nearest, total: households.length, size: Math.min(area.width, area.height) };
    });
    expect(result.total).toBeGreaterThan(2);
    // Compare painted bounding boxes. Differently cropped artwork shifts its centre slightly away from the foot.
    expect(result.nearest).toBeGreaterThan(Math.min(460, Math.max(240, result.size * 0.85)) - 20);
  }
});

test("the shared Bachmühle garden opens on two neighbours and their planted bed", async ({
  page,
}) => {
  const { point, id } = witness("Bachmühle");
  // Both coats shift toward the centre during the wave. Compare their
  // resting positions at the same instant on every run.
  await page.clock.setFixedTime(new Date(3600));
  await page.goto(view(point, 6));
  const scene = page.locator(`${actors}[data-map-activity="${id}"]`);
  await expect(scene).toHaveAttribute("data-density", "12");
  const parts = await scene.evaluate((canvas: HTMLCanvasElement) => {
    const { width, height } = canvas;
    const pixels = canvas.getContext("2d")?.getImageData(0, 0, width, height).data;
    if (!pixels) throw Error("No garden");
    // Opaque coat colours to opposite sides of a timber planter in front.
    const areas = [
      { rgb: [212, 104, 85], count: 0, x: 0, y: 0 },
      { rgb: [128, 147, 171], count: 0, x: 0, y: 0 },
      { rgb: [187, 126, 82], count: 0, x: 0, y: 0 },
    ];
    for (let i = 0; i < pixels.length; i += 4) {
      if (pixels[i + 3] < 250) continue;
      for (const area of areas) {
        if (area.rgb.some((c, k) => Math.abs(c - pixels[i + k]) > 3)) continue;
        area.count++;
        area.x += (i / 4) % width;
        area.y += Math.floor(i / 4 / width);
      }
    }
    return areas.map(({ count, x, y }) => ({ count, x: x / count / width, y: y / count / height }));
  });
  const [gardener, visitor, planter] = parts;
  for (const part of parts) expect(part.count).toBeGreaterThan(50);
  expect(visitor.x - gardener.x).toBeGreaterThan(0.3);
  expect(planter.x).toBeGreaterThan(gardener.x);
  expect(planter.x).toBeLessThan(visitor.x);
  expect(planter.y).toBeGreaterThan(Math.max(gardener.y, visitor.y));
  await scene.tap();
  await expect(page).toHaveURL(new RegExp(`#${id}$`));
  await expect(page.locator(".discovery-caption")).toContainText("Ein Gruß am Hochbeet");
});
