import { expect, type Response, test } from "@playwright/test";
import encounters from "../../src/data/encounters.json";
import { painted } from "./neighbourhood-helpers";

const animals = 'canvas[data-map-activity="wald-dinos"]';
const tyrannosaur = 'canvas[data-route="t-rex"]';

test("wheel zoom restores full detail even when the herd is paused", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date(1500));
  await page.goto("/?view=-5015,-957,5");
  const rex = page.locator(tyrannosaur);
  const density = () => rex.evaluate((c: HTMLCanvasElement) => c.width / parseFloat(c.style.width));
  await expect.poll(density).toBe(4);
  const initial = await rex.evaluate((c) => c.style.transform);
  const preview = await rex.evaluate(async (c: HTMLCanvasElement) => {
    const map = document.querySelector(".map-canvas");
    if (!map) throw Error("Missing map");
    const rect = map.getBoundingClientRect();
    map.dispatchEvent(
      new WheelEvent("wheel", {
        bubbles: true,
        cancelable: true,
        clientX: rect.x + rect.width / 2,
        clientY: rect.y + rect.height / 2,
        deltaY: -88,
      }),
    );
    await new Promise(requestAnimationFrame);
    return c.width / parseFloat(c.style.width);
  });
  expect(preview).toBe(6);
  await expect.poll(density).toBe(8);
  expect(await rex.evaluate((c) => c.style.transform)).toBe(initial);
  expect(await painted(rex)).toBe(true);
});

test("the forest frames ten moving animals and opens from the T. rex", async ({ page }) => {
  const site = encounters.find((entry) => entry.id === "wald-dinos");
  if (!site) throw Error("Missing clearing");
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date(1500));
  const responses: Response[] = [];
  page.on("response", (response) => {
    if (response.url().includes("/map/encounters/wald-dinos/")) responses.push(response);
  });
  await page.goto(`/?view=${site.point.join(",")},6`);
  const rex = page.locator(tyrannosaur);
  await expect
    .poll(() => rex.evaluate((c: HTMLCanvasElement) => c.width / c.getBoundingClientRect().width))
    .toBeCloseTo(1, 1);
  // Locate the ivory teeth on the left of the skull at maximum resolution.
  const tooth = await rex.evaluate((c: HTMLCanvasElement) => {
    const data = c.getContext("2d")?.getImageData(0, 0, c.width, c.height).data;
    if (!data) throw Error("Missing canvas");
    const box = c.getBoundingClientRect();
    for (let i = 0; i < data.length; i += 4) {
      const x = ((i / 4) % c.width) / c.width;
      if (
        x > 0.38 ||
        data[i] < 175 ||
        data[i + 1] < 150 ||
        data[i + 2] < 110 ||
        data[i + 3] !== 255
      )
        continue;
      return [
        box.x + x * box.width,
        box.y + ((Math.floor(i / 4 / c.width) + 0.5) * box.height) / c.height,
      ];
    }
    throw Error("Missing teeth");
  });
  await page.mouse.click(tooth[0], tooth[1]);
  await expect(page).toHaveURL(/#wald-dinos$/);
  await expect(page.locator(".discovery-caption")).toContainText("Saurier im Wald");
  await page.waitForLoadState("networkidle");
  const herd = page.locator(animals);
  await expect(herd).toHaveCount(10);
  for (const animal of await herd.all()) {
    await expect(animal).toBeInViewport({ ratio: 0.99 });
    await expect.poll(() => painted(animal)).toBe(true);
  }
  expect(
    responses.some((r) =>
      /\/_atlas\/[a-f0-9]+\/map\/encounters\/wald-dinos\/t-rex\.pack$/.test(r.url()),
    ),
  ).toBe(true);
  const bytes = await Promise.all(responses.map(async (r) => (await r.body()).length));
  expect(bytes.reduce((a, b) => a + b, 0)).toBeLessThan(400_000);
  const positions = () =>
    herd.evaluateAll((nodes) =>
      nodes.map((n) => {
        const rect = n.getBoundingClientRect();
        return [rect.x, rect.y];
      }),
    );
  const start = await positions();
  const frames = () =>
    herd.evaluateAll((nodes) => nodes.map((node) => (node as HTMLCanvasElement).toDataURL()));
  const still = await frames();
  await page.clock.setFixedTime(new Date(18500));
  expect((await frames()).every((frame, i) => frame === still[i])).toBe(true);
  expect(await positions()).toEqual(start);
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await expect
    .poll(async () => (await frames()).filter((frame, i) => frame !== still[i]).length)
    .toBe(10);
  const end = await positions();
  for (const [i, [x, y]] of end.entries()) {
    expect(Math.hypot(x - start[i][0], y - start[i][1])).toBeGreaterThan(12);
  }
  const trike = page.locator('canvas[data-route="triceratops-1"]');
  await page.clock.setFixedTime(new Date(31000));
  await expect.poll(() => painted(trike)).toBe(false);
  await expect(trike).toBeInViewport();
  await page.clock.setFixedTime(new Date(33000));
  await expect.poll(() => painted(trike)).toBe(true);
  await page.clock.setFixedTime(new Date(721500));
  await expect.poll(positions).toEqual(start);
  expect((await frames()).every((frame, i) => frame === still[i])).toBe(true);
});

test("the sauropod stops, takes leaves from the crown and walks on", async ({ page }) => {
  await page.clock.setFixedTime(new Date(33000));
  await page.goto("/?view=-5074,-1067,6");
  const neck = page.locator('canvas[data-route="sauropod-1"]');
  await expect.poll(() => painted(neck)).toBe(true);
  await page.waitForLoadState("networkidle");
  const sample = () =>
    neck.evaluate((c: HTMLCanvasElement) => {
      const data = c.getContext("2d")?.getImageData(0, 0, c.width, c.height).data;
      if (!data) throw Error("No canvas");
      let clipped = false;
      let leaves = 0,
        top = c.height;
      for (let i = 0; i < data.length; i += 4) {
        if (data[i + 3] && (i / 4) % c.width === c.width - 1) clipped = true;
        if (data[i + 3] !== 255 || (i / 4) % c.width < c.width * 0.68) continue;
        top = Math.min(top, Math.floor(i / 4 / c.width));
        if (data[i + 1] > data[i] * 1.22 && data[i + 1] > data[i + 2] * 1.8) leaves++;
      }
      return { position: c.style.transform, leaves, top, clipped };
    });
  const before = await sample();
  expect(before.leaves).toBe(0);
  await page.clock.setFixedTime(new Date(35000));
  await expect.poll(async () => (await sample()).leaves).toBeGreaterThan(10);
  const bite = await sample();
  expect(bite.clipped).toBe(false);
  expect(bite.position).toBe(before.position);
  expect(bite.top).toBeGreaterThan(before.top + 20);
  await page.clock.setFixedTime(new Date(37000));
  await expect.poll(async () => (await sample()).leaves).toBe(0);
  expect((await sample()).position).toBe(before.position);
  await page.clock.setFixedTime(new Date(61000));
  await expect.poll(async () => (await sample()).position).not.toBe(before.position);
});

test("a missing mesh leaves only its own animal at base resolution", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date(1500));
  await page.route("**/wald-dinos/t-rex.pack", (route) => route.abort());
  await page.goto("/?view=-5045,-957,6");
  const rex = page.locator(tyrannosaur);
  const trike = page.locator('canvas[data-route="triceratops-1"]');
  await expect.poll(() => painted(rex)).toBe(true);
  await expect.poll(() => trike.evaluate((c: HTMLCanvasElement) => c.width)).toBeGreaterThan(300);
  expect(await rex.evaluate((c: HTMLCanvasElement) => c.width)).toBeLessThan(160);
  await page.goto("/#segelflug");
  await expect(rex).toBeHidden();
  await page.unroute("**/wald-dinos/t-rex.pack");
  await page.goto("/?view=-5015,-957,6");
  await expect.poll(() => rex.evaluate((c: HTMLCanvasElement) => c.width)).toBeGreaterThan(400);
});

test("the five dinosaur types keep their painted sizes at overview and close zoom", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1920, height: 1200 });
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date(1500));
  for (const zoom of [3, 6]) {
    await page.goto(`/?view=-5057,-993,${zoom}`);
    await page.waitForLoadState("networkidle");
    for (const [id, width, height] of [
      ["sauropod-1", 72, 55],
      ["t-rex", 47, 17],
      ["stegosaurus-1", 13, 27],
      ["triceratops-1", 20, 15],
      ["raptor-2", 9, 8],
    ] as const) {
      const actor = page.locator(`canvas[data-route="${id}"]`);
      await expect
        .poll(() => actor.evaluate((c: HTMLCanvasElement) => c.width / parseFloat(c.style.width)))
        .toBe(zoom === 3 ? 2 : 8);
      const dimensions = await actor.evaluate((c: HTMLCanvasElement) => {
        const data = c.getContext("2d")?.getImageData(0, 0, c.width, c.height).data;
        if (!data) throw Error("No canvas");
        let l = c.width,
          r = 0,
          t = c.height,
          b = 0;
        for (let i = 3; i < data.length; i += 4) {
          if (data[i] !== 255) continue;
          const x = (i >> 2) % c.width,
            y = Math.floor((i >> 2) / c.width);
          l = Math.min(l, x);
          r = Math.max(r, x);
          t = Math.min(t, y);
          b = Math.max(b, y);
        }
        const rect = c.getBoundingClientRect();
        return [((r - l + 1) * rect.width) / c.width, ((b - t + 1) * rect.height) / c.height];
      });
      const scale = 2 ** (zoom - 3);
      // Includes the projected distance along the ground from toes to snout.
      expect(Math.abs(dimensions[0] / scale - width)).toBeLessThan(2);
      expect(Math.abs(dimensions[1] / scale - height)).toBeLessThan(2);
    }
  }
});
