import { devices, expect, test } from "@playwright/test";
import schoolyard from "../../src/data/schoolyard.json";
import { expectSameView } from "./map-view";
import { paintedSize } from "./model-scale";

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
test("zoom 6 paints Retina park guests, mixers and train carriages", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date("2026-01-01T10:00:00Z"));
  for (const [view, selector, minimumWidth] of [
    ["693,-343,6", '.works-actor[data-route="fahrmischer"]', 180],
    ["1936,1007,6", ".party-guest", 140],
    ["1046,-89,6", '.train-car[data-route="ice"]', 600],
  ] as const) {
    await page.goto(`/?view=${view}`);
    await expect(page.getByRole("button", { name: "Vergrößern" })).toBeEnabled();
    await expect
      .poll(async () =>
        page.locator(selector).evaluateAll((nodes, minWidth) => {
          return nodes.some((n) => {
            const c = n as HTMLCanvasElement;
            const r = c.getBoundingClientRect();
            const style = getComputedStyle(c);
            const contentWidth =
              ((c.offsetWidth -
                Number.parseFloat(style.paddingLeft) -
                Number.parseFloat(style.paddingRight)) *
                r.width) /
              c.offsetWidth;
            const sharp =
              c.matches(".train-car") || c.width >= contentWidth * devicePixelRatio * 0.95;
            return (
              sharp &&
              !c.hidden &&
              c.width >= minWidth &&
              r.right > 0 &&
              r.left < innerWidth &&
              r.bottom > 0 &&
              r.top < innerHeight &&
              c
                .getContext("2d")
                ?.getImageData(0, 0, c.width, c.height)
                .data.some((v, i) => i % 4 === 3 && v === 255)
            );
          });
        }, minimumWidth),
      )
      .toBe(true);
    if (selector.includes("fahrmischer"))
      await page.screenshot({ path: test.info().outputPath("fahrmischer-retina.png") });
  }
});

for (const inward of [true, false]) {
  test(`the ICE stays painted while zooming ${inward ? "into" : "out of"} the station layer`, async ({
    page,
  }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.clock.setFixedTime(new Date("2026-01-01T10:00:00Z"));
    await page.goto(`/?view=1034,-80,${inward ? -0.25 : 0.25}`);
    const train = page.locator('canvas[data-route="ice"]:visible');
    const painted = () =>
      train.evaluateAll(
        (coaches) =>
          coaches.filter((node) => {
            const c = node as HTMLCanvasElement;
            return c
              .getContext("2d")
              ?.getImageData(0, 0, c.width, c.height)
              .data.some((v, i) => i % 4 === 3 && v > 150);
          }).length,
      );
    await expect.poll(painted).toBe(4);
    const source = inward ? "**/station/trains.pack" : "**/railway-art/ice-*.webp";
    const gate = Promise.withResolvers<void>();
    await page.route(source, async (route) => {
      await gate.promise;
      await route.continue();
    });
    const loading = page.waitForRequest(source);
    try {
      await page
        .getByRole("button", {
          name: inward ? "Vergrößern" : "Verkleinern",
          exact: true,
        })
        .click();
      await loading;
      await expect(page).toHaveURL(
        (url) => url.searchParams.get("view")?.endsWith(inward ? ",0.25" : ",-0.25") === true,
      );
      expect(await painted()).toBe(4);
    } finally {
      gate.resolve();
    }
    const settled = inward ? ".train-car" : ".rural-coach";
    await expect(page.locator(`${settled}[data-route="ice"]:visible`)).toHaveCount(4);
    if (!inward) {
      // At this fixed station pose and zoom the 27.45 m cabs occupy
      // 100 samples, the 25.90 m coaches 94. Each canvas adds whole samples
      // on both sides for its cast shadow, most for the cab whose free end
      // faces away from the sun. A pending preview is square.
      await expect
        .poll(() =>
          train.evaluateAll((coaches) => coaches.map((node) => (node as HTMLCanvasElement).width)),
        )
        .toEqual([102, 100, 100, 112]);
    }
    await expect.poll(painted).toBe(4);
  });
}

test("the schoolyard keeps its Retina artwork through a reversing pinch", async ({ page }) => {
  await page.goto("/?view=3147,879,6");
  const decor = page.locator(".schoolyard-decor");
  await decor.waitFor({ state: "attached" });
  await expect(decor).toBeHidden();
  const pupil = page
    .locator(`.schoolyard-person:not([hidden]):not([width="${schoolyard.frame.width}"])`)
    .first();
  await expect(pupil).toBeInViewport();
  const original = await pupil.elementHandle();
  const pinch = (type: string, radius: number) =>
    page.locator(".map-canvas").evaluate(
      (map, { type, radius }) => {
        const rect = map.getBoundingClientRect();
        const touches = radius
          ? [-1, 1].map((side, index) => ({
              target: map,
              identifier: index,
              clientX: rect.x + rect.width / 2 + side * radius,
              clientY: rect.y + rect.height / 2,
            }))
          : [];
        const event = new Event(type, { bubbles: true, cancelable: true });
        map.dispatchEvent(
          Object.assign(event, { touches, targetTouches: touches, changedTouches: touches }),
        );
      },
      { type, radius },
    );
  const pane = page.locator(".leaflet-traffic-pane");
  const transformScale = () =>
    pane.evaluate((node) => new DOMMatrix(getComputedStyle(node).transform).a);
  // The actual iPhone composites a transformed bitmap at the pane's layout
  // resolution. A high-density canvas alone can still produce an eightfold blur.
  await expect.poll(transformScale).toBe(1);
  await pinch("touchstart", 120);
  await pinch("touchmove", 30);
  await expect.poll(transformScale).toBeCloseTo(0.25);
  await expect(decor).toBeHidden();
  expect(await pupil.evaluate((node, first) => node === first, original)).toBe(true);
  // Leaflet ignores a move exactly back to the starting touch coordinates.
  await pinch("touchmove", 121);
  await expect.poll(transformScale).toBeCloseTo(121 / 120);
  await pinch("touchend", 0);
  const zoomIn = page.getByRole("button", { name: "Vergrößern" });
  await expect(zoomIn).toBeEnabled();
  await expect.poll(transformScale).toBe(1);
  await expect(pupil).toBeInViewport();
  // The backing excludes the transparent margins. The painted part still
  // has 24 samples per native pixel at zoom 6 on a Retina phone.
  const density = await pupil.evaluate((node: HTMLCanvasElement) => {
    const { width, paddingLeft, paddingRight } = node.style;
    return node.width / (parseFloat(width) - parseFloat(paddingLeft) - parseFloat(paddingRight));
  });
  expect(density).toBeCloseTo(24, 2);
  expect(
    await pupil.evaluate((node) => node.getBoundingClientRect().width * devicePixelRatio),
  ).toBe(264);
  await pinch("touchstart", 30);
  await pinch("touchmove", 150);
  await expect.poll(transformScale).toBe(4);
  await pinch("touchend", 0);
  await expect(zoomIn).toBeDisabled();
  await expect.poll(transformScale).toBe(1);
  await expect(pupil).toBeInViewport();
  expect(
    await pupil.evaluate((node) => node.getBoundingClientRect().width * devicePixelRatio),
  ).toBe(1056);
});

test("the ASK 13 keeps its blue tips on both gold wings at zoom 6", async ({ page }, info) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date("2026-01-01T10:00:00Z"));
  await page.goto("/?view=3937,10837,6");
  const plane = page.locator('.sailplane[data-model="ASK 13"]');
  // The scene creates its canvases after fetching and decoding the flight model.
  await plane.waitFor({ state: "attached" });
  await expect(plane).toBeInViewport();
  const pixels = await plane.evaluate((canvas: HTMLCanvasElement) => {
    const { width: w, height: h } = canvas;
    const rgba = canvas.getContext("2d")?.getImageData(0, 0, w, h).data;
    let gold = 0,
      farTip = 0,
      nearTip = 0;
    if (rgba)
      for (let i = 0; i < rgba.length; i += 4) {
        if (rgba[i + 3] !== 255) continue;
        const r = rgba[i],
          g = rgba[i + 1],
          b = rgba[i + 2];
        if (r > 200 && g > 125 && b < 110) gold++;
        const y = Math.floor(i / 4 / w) / h;
        if (r < 85 && g < 125 && b > 110) {
          if (y < 0.3) farTip++;
          if (y > 0.67) nearTip++;
        }
      }
    return { gold, farTip, nearTip };
  });
  expect(pixels.gold).toBeGreaterThan(5000);
  expect(Math.min(pixels.farTip, pixels.nearTip)).toBeGreaterThan(10);
  await page.screenshot({ path: info.outputPath("ask-13-retina.png") });
});

test("on iPhone an individual glider can be followed and dismissed by touch", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await page.getByRole("button", { name: "Entdecken", exact: true }).tap();
  await page
    .getByRole("list", { name: "Szenen" })
    .getByRole("button", { name: /^Twin Astir II Acro / })
    .tap();
  await expect(page.locator('.sailplane[data-model="Twin Astir II Acro"]')).toBeInViewport();
  await page.getByRole("button", { name: "Verkleinern" }).tap();
  await page.getByRole("button", { name: "Entdecken", exact: true }).tap();
  const follow = page.getByRole("button", { name: /^Twin Astir II Acro / });
  await expect(page).toHaveURL(/#segelflug-twin-astir-ii-acro$/);
  await expect(follow).toHaveAccessibleName("Twin Astir II Acro Stopp");
  await expect(follow).toHaveAttribute("aria-pressed", "true");
  await follow.tap();
  await expect(follow).toHaveAttribute("aria-pressed", "false");
  await expect(page).toHaveURL(/\?view=[^#]+$/);
});

test("the same fish has the same physical size close up and on the lake", async ({ page }) => {
  await page.clock.setFixedTime(720_000);
  await page.goto("/?view=1399,2357.92,8");
  const fish = page.locator(".fish-shoal:visible");
  await expect(fish).toBeInViewport();
  const close = await paintedSize(fish);
  expect(close.density).toBeGreaterThanOrEqual(16);
  expect(close.gold / 3.8).toBeGreaterThan(0.72);
  expect(close.gold / 3.8).toBeLessThan(0.89);
  await page.touchscreen.tap(185, 390);
  await expect(page.locator(".lake-ripple")).toBeInViewport();
  await page.goto("/?view=1399,2357.92,4");
  await expect(fish).toBeInViewport();
  expect(Math.abs((await paintedSize(fish)).gold - close.gold)).toBeLessThan(0.4);
});
test("the plane spans the lake at model scale, clears its cell and responds to a tap", async ({
  page,
}) => {
  await page.clock.setFixedTime(720_000);
  await page.goto("/?view=1065,2016.49,8");
  const plane = page.locator(".sightseeing-plane");
  await expect(plane).toBeInViewport();
  const close = await paintedSize(plane);
  expect(close.density).toBeGreaterThanOrEqual(16);
  expect(close.margin).toBeGreaterThan(2);
  expect(close.width / 3.8).toBeGreaterThan(9);
  expect(close.width / 3.8).toBeLessThan(10);
  await plane.tap({ force: true });
  await expect(page).toHaveURL(/#rundflug$/);
  await expect(page.locator(".lake-ripple")).toHaveCount(0);
});

test("touching the airborne duck picks the story above the lake, and the basket returns to the ride", async ({
  page,
}) => {
  await page.clock.setFixedTime(420_000);
  await page.goto("/?view=1230.59,1793.63,6");
  const birds = page.locator(".balloon-duet");
  await expect(birds).toHaveCount(0);
  await page.clock.setFixedTime(753_720);
  await expect(birds).toBeInViewport();
  const size = await paintedSize(birds);
  expect(size.density).toBeGreaterThanOrEqual(12);
  expect(size.margin).toBeGreaterThan(0.5);
  const fabric = await paintedSize(page.locator(".balloon-envelope"));
  expect(fabric.width / 3.8).toBeCloseTo(17, 0);
  expect(fabric.margin).toBeGreaterThan(0.5);
  const point = await birds.evaluate((c: HTMLCanvasElement) => {
    const rect = c.getBoundingClientRect();
    const pixels = c.getContext("2d")?.getImageData(0, 0, c.width, c.height).data;
    if (!pixels) throw Error("The duck has no painted surface");
    for (let i = 0; i < pixels.length; i += 4) {
      if (
        pixels[i] !== 255 ||
        pixels[i + 1] !== 223 ||
        pixels[i + 2] !== 67 ||
        pixels[i + 3] !== 255
      )
        continue;
      const n = i / 4;
      return {
        x: rect.left + (((n % c.width) + 0.5) * rect.width) / c.width,
        y: rect.top + ((Math.floor(n / c.width) + 0.5) * rect.height) / c.height,
      };
    }
    throw Error("Missing yellow duck");
  });
  await page.touchscreen.tap(point.x, point.y);
  await expect(page).toHaveURL(/#gans-schoen-verliebt$/);
  await expect(page.locator(".lake-ripple")).toHaveCount(0);
  const basket = page.locator(".balloon-basket");
  expect((await paintedSize(basket)).width / 3.8).toBeLessThan(2.6);
  const rect = await basket.boundingBox();
  if (!rect) throw Error("Basket missing");
  await page.touchscreen.tap(rect.x + rect.width / 2, rect.y + rect.height * 0.78);
  await expect(page).toHaveURL(/#ballonfahrt$/);
  await expectSameView(page, { x: 1217.59, y: 1759.63, scale: 2 ** 1.25 });
});
