import { expect, type Locator, type Page, test } from "@playwright/test";
import cues from "../../public/map/atlas-residents/cues.json";
import residentArt from "../../src/data/resident-art.json";
import { painted, toggleMotion } from "./neighbourhood-helpers";

// The fox in the meadow beside the Reute branch and the bodo shuttle that
// passes it eight times per world loop.
const fox = [-596.75, 301.625];
const [start, duration, code] = cues.actors["-596.75,301.625"];
const epoch = Date.parse("2026-01-01T10:00:00Z");
const at = (seconds: number) => new Date(epoch + seconds * 1000);
const actor = (page: Page) =>
  page.locator(`canvas.atlas-resident[data-x="${fox[0]}"][data-y="${fox[1]}"]`);

const sheetUrls = new WeakMap<Page, string>();

// Mean difference per channel between the fox's canvas and one pose of its
// published reaction sheet, drawn the way the renderer places it.
async function differenceFromStrip(canvas: Locator, progress: number) {
  const sheet = residentArt.reactions[15];
  const url = sheetUrls.get(canvas.page());
  if (!url) throw Error("The reaction sheet was never requested");
  return canvas.evaluate(
    async (node: HTMLCanvasElement, { url, crop, row, frame }) => {
      const image = new Image();
      image.src = `${url}?probe`;
      await image.decode();
      const [x, y, w, h] = crop;
      const expected = document.createElement("canvas");
      expected.width = expected.height = node.width;
      const scale = node.width / (12 * 12);
      const ctx = expected.getContext("2d");
      const actual = node.getContext("2d");
      if (!ctx || !actual) throw Error("Canvas unavailable");
      ctx.drawImage(image, frame * w, row * h, w, h, x * scale, y * scale, w * scale, h * scale);
      const a = actual.getImageData(0, 0, node.width, node.height).data;
      const b = ctx.getImageData(0, 0, node.width, node.height).data;
      // Only pixels that either picture paints count, so the empty margin
      // around the fox does not dilute the comparison.
      let sum = 0;
      let count = 0;
      for (let i = 0; i < a.length; i += 4) {
        if (!a[i + 3] && !b[i + 3]) continue;
        for (let c = 0; c < 4; c++) sum += Math.abs(a[i + c] - b[i + c]);
        count += 4;
      }
      return sum / count;
    },
    {
      url,
      crop: sheet[12],
      row: sheet.codes.indexOf(code),
      frame: Math.floor(progress * residentArt.reactionFrames),
    },
  );
}

function assetRequests(page: Page) {
  const paths: string[] = [];
  page.on("request", (request) => {
    const { pathname: path, search } = new URL(request.url());
    // The comparison below loads the sheet a second time; that is not the map's request.
    if (search === "?probe") return;
    if (!/atlas-residents\/(cues\.json|art\/\d+r-)/.test(path)) return;
    paths.push(path.split("/map/")[1]);
    // Remember where the fingerprinted sheet lives, for `differenceFromStrip`.
    if (path.endsWith("15r-12.rgba.webp")) sheetUrls.set(page, path);
  });
  return paths;
}

test("the fox startles for the passing shuttle, holds its stare and settles again", async ({
  page,
}) => {
  expect(code).toBe(5); // startle, the train arrives from the right
  const requests = assetRequests(page);
  await page.clock.setFixedTime(at(start - 1.5));
  await page.goto(`/?view=${fox.join(",")},6`);
  const canvas = actor(page);
  await expect(canvas).toHaveAttribute("data-density", "12");
  await expect.poll(() => painted(canvas)).toBe(true);
  await page.waitForLoadState("networkidle");
  expect(requests.sort()).toEqual([
    "atlas-residents/art/15r-12.rgba.webp",
    "atlas-residents/cues.json",
  ]);
  await expect(canvas).not.toHaveAttribute("data-cue");
  expect(await differenceFromStrip(canvas, 0.45)).toBeGreaterThan(8);
  // The shuttle's cab is abreast of the fox. Its head is up and its ears
  // pricked: the canvas shows that pose of the startle row.
  await page.clock.setFixedTime(at(start + 0.45 * duration));
  await expect(canvas).toHaveAttribute("data-cue", "startle");
  await expect.poll(() => differenceFromStrip(canvas, 0.45)).toBeLessThan(0.5);
  const stare = await canvas.evaluate((node: HTMLCanvasElement) => node.toDataURL());
  // The strip was already there: nothing is fetched when the window opens.
  expect(requests).toHaveLength(2);

  // A second tab at the same instant shows the same pose.
  const second = await page.context().newPage();
  await second.clock.setFixedTime(at(start + 0.45 * duration));
  await second.goto(`/?view=${fox.join(",")},6`);
  await expect(actor(second)).toHaveAttribute("data-cue", "startle");
  await expect
    .poll(() => actor(second).evaluate((node: HTMLCanvasElement) => node.toDataURL()))
    .toBe(stare);
  await second.close();

  // Pausing the map holds the stare while the world moves on. Resuming
  // rejoins the shared clock after the window: the fox is grazing again.
  await toggleMotion(page);
  await page.clock.setFixedTime(at(start + duration + 1));
  await page.waitForTimeout(400);
  await expect(canvas).toHaveAttribute("data-cue", "startle");
  expect(await canvas.evaluate((node: HTMLCanvasElement) => node.toDataURL())).toBe(stare);
  await toggleMotion(page);
  await expect(canvas).not.toHaveAttribute("data-cue");
  expect(await differenceFromStrip(canvas, 0.45)).toBeGreaterThan(8);
});

test("the reaction ends on the pose that the gesture resumes with", async ({ page }) => {
  const period = duration / Math.round(duration / residentArt.periods[15]);
  assetRequests(page);
  await page.clock.setFixedTime(at(start + duration - 0.02));
  await page.goto(`/?view=${fox.join(",")},6`);
  const canvas = actor(page);
  await expect(canvas).toHaveAttribute("data-cue", "startle");
  // The last pose of the strip has all but returned to the grazing fox that
  // the gesture resumes with.
  expect(await differenceFromStrip(canvas, 31.5 / 32)).toBeLessThan(0.5);
  const last = await canvas.evaluate((node: HTMLCanvasElement) => node.toDataURL());
  await page.clock.setFixedTime(at(start + duration + 0.02));
  await expect(canvas).not.toHaveAttribute("data-cue");
  expect(await differenceFromStrip(canvas, 31.5 / 32)).toBeLessThan(4);
  expect(await canvas.evaluate((node: HTMLCanvasElement) => node.toDataURL())).not.toBe(last);
  // One gesture later the same first pose returns: the window was a whole number of them.
  const first = await canvas.evaluate((node: HTMLCanvasElement) => node.toDataURL());
  await page.clock.setFixedTime(at(start + duration + period + 0.02));
  await page.waitForTimeout(300);
  expect(await canvas.evaluate((node: HTMLCanvasElement) => node.toDataURL())).toBe(first);
});

test("the town view keeps its small figures and fetches no cues", async ({ page }) => {
  const requests = assetRequests(page);
  await page.clock.setFixedTime(at(start + 0.45 * duration));
  await page.goto("/");
  await expect(page.locator(".leaflet-tile-loaded").first()).toBeVisible();
  await page.waitForLoadState("networkidle");
  expect(requests).toEqual([]);
  // Zoom 4 at one device pixel per CSS pixel draws residents from the base sheet.
  await page.goto(`/?view=${fox.join(",")},4`);
  const canvas = actor(page);
  await expect.poll(() => painted(canvas)).toBe(true);
  await page.waitForLoadState("networkidle");
  await expect(canvas).toHaveAttribute("data-density", "2");
  await expect(canvas).not.toHaveAttribute("data-cue");
  expect(requests).toEqual([]);
});

test("a missing reaction strip leaves the fox at its usual gesture", async ({ page }) => {
  await page.route("**/map/atlas-residents/art/15r-12.rgba.webp", (route) =>
    route.abort("connectionreset"),
  );
  await page.clock.setFixedTime(at(start + 0.45 * duration));
  await page.goto(`/?view=${fox.join(",")},6`);
  const canvas = actor(page);
  await expect(canvas).toHaveAttribute("data-density", "12");
  await expect.poll(() => painted(canvas)).toBe(true);
  await page.waitForLoadState("networkidle");
  await expect(canvas).not.toHaveAttribute("data-cue");
  await expect(page.locator(".scene-errors")).toBeEmpty();
});
