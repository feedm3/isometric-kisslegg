import { expect, type Page, test } from "@playwright/test";

test.use({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, isMobile: true });

// Read the centre tile's own artwork to exclude transient actors. The samples
// are in native map coordinates from independent 16× Python raster renders.
async function sampleTile(
  page: Page,
  x: number,
  y: number,
  samples: Record<string, [number, number]>,
) {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto(`/?view=${x},${y},6`);
  const tiles = page.locator(".leaflet-tile-loaded canvas.regional-detail");
  return expect.poll(() =>
    tiles.evaluateAll(
      (nodes, { x, y, samples }) => {
        const view = document.querySelector(".map-canvas")?.getBoundingClientRect();
        if (!view) return null;
        const cx = view.left + view.width / 2;
        const cy = view.top + view.height / 2;
        const tile = nodes.find((node) => {
          const r = node.parentElement?.getBoundingClientRect();
          return r && r.left <= cx && cx < r.right && r.top <= cy && cy < r.bottom;
        });
        if (!(tile instanceof HTMLCanvasElement)) return null;
        const ctx = tile.getContext("2d");
        if (!ctx) throw Error("Missing regional canvas");
        // The last two device pixels extend under the adjoining tile.
        const scale = (8 * tile.width) / parseFloat(tile.style.width);
        const left = Math.floor(x / 32) * 32;
        const top = Math.floor(y / 32) * 32;
        return Object.fromEntries(
          Object.entries(samples).map(([name, [u, v]]) => [
            name,
            Array.from(
              ctx.getImageData((u - left) * scale, (v - top) * scale, 1, 1).data.slice(0, 3),
            ),
          ]),
        );
      },
      { x, y, samples },
    ),
  );
}

test("the upper window at Straßburg has two panes, a mullion and a sill", async ({ page }) => {
  // LoD2 building 1643410975 uses the fitted window shader.
  const detail = await sampleTile(page, 2473, 4090, {
    plaster: [2477.53125, 4087.03125],
    left: [2472.15625, 4090.78125],
    mullion: [2473.28125, 4090.15625],
    right: [2474.40625, 4090.09375],
    sill: [2471.71875, 4092.78125],
  });
  await detail.toEqual({
    plaster: rgb(217, 197, 176),
    left: rgb(91, 100, 104),
    mullion: rgb(206, 187, 167),
    right: rgb(98, 108, 112),
    sill: rgb(245, 223, 199),
  });
});

test("Burgermoos has shutters, flowers and attic glazing in a plain timber gable", async ({
  page,
}) => {
  // The inn has individually modelled windows on LoD2 building 984863059.
  const detail = await sampleTile(page, -4907, 4732, {
    plaster: [-4912.84375, 4730.46875],
    shutter: [-4921.90625, 4729.65625],
    left: [-4919.09375, 4729.96875],
    mullion: [-4917.96875, 4729.96875],
    right: [-4917.15625, 4729.96875],
    sill: [-4920.78125, 4732.53125],
    flower: [-4918.96875, 4732.28125],
    attic: [-4917.15625, 4721.71875],
    divider: [-4916.03125, 4721.90625],
    ledge: [-4916.21875, 4723.53125],
    timber: [-4911.78125, 4717.78125],
    gableCentre: [-4906.65625, 4722.40625],
  });
  await detail.toEqual({
    plaster: rgb(236, 224, 188),
    shutter: rgb(56, 104, 90),
    left: rgb(105, 134, 138),
    mullion: rgb(255, 244, 218),
    right: rgb(55, 82, 99),
    sill: rgb(154, 137, 116),
    flower: rgb(251, 195, 91),
    attic: rgb(105, 134, 138),
    divider: rgb(255, 244, 218),
    ledge: rgb(154, 137, 116),
    timber: rgb(137, 80, 55),
    gableCentre: rgb(137, 80, 55),
  });
});

test("St. Anna retains both panes and the small round window below the roof", async ({ page }) => {
  const south = await sampleTile(page, -114, 1236, {
    plaster: [-117.5, 1237.74],
    left: [-112.85, 1236.47],
    right: [-109.3, 1235.51],
    mullion: [-110.99, 1236.34],
    oculus: [-122.71, 1232.4],
    stone: [-121.51, 1231.5],
  });
  await south.toEqual({
    plaster: rgb(241, 239, 223),
    left: rgb(119, 139, 143),
    right: rgb(119, 139, 143),
    mullion: rgb(65, 75, 80),
    oculus: rgb(119, 139, 143),
    stone: rgb(201, 196, 184),
  });
});

test("roof fields in Zaisenhofen retain their dividers and exposed roof seams", async ({
  page,
}) => {
  // LoD2 building 2153405118. Three samples cross a divider and its
  // highlight. The last two lie on a strip of the uncovered flat roof.
  const hall = await sampleTile(page, 7132, 3442, {
    glass: [7105.25, 3433.125],
    divider: [7107.375, 3433.125],
    highlight: [7109.5, 3433.125],
    seam: [7105.625, 3442.125],
    roof: [7110.25, 3445.125],
  });
  await hall.toEqual({
    glass: rgb(61, 78, 100),
    divider: rgb(105, 135, 172),
    highlight: rgb(69, 89, 113),
    seam: rgb(149, 146, 133),
    roof: rgb(163, 160, 146),
  });
});

test("the stop outside town shows its green H, yellow disc, pole and timetable", async ({
  page,
}) => {
  // Boarding platform 389498448. These narrow details must survive the
  // journey from survey height through the mesh pack to a mobile tile.
  const stop = await sampleTile(page, 6996, 2954, {
    letter: [6995.4688, 2949.9062],
    disc: [6995.8438, 2949.4688],
    post: [6995.8438, 2950.9062],
    timetable: [6995.4688, 2952.2812],
  });
  await stop.toEqual({
    letter: rgb(38, 102, 76),
    disc: rgb(247, 217, 90),
    post: rgb(91, 97, 91),
    timetable: rgb(230, 220, 192),
  });
});

test("light and dark field rows at Straßburg remain distinct on a phone", async ({ page }) => {
  // Cross two runs and the surrounding green on the way towards the road.
  const field = await sampleTile(page, 2680, 4390, {
    above: [2685, 4386.625],
    hollow: [2685, 4395.5],
    between: [2685, 4402.875],
    ridge: [2685, 4408.625],
    below: [2685, 4414.625],
  });
  await field.toEqual({
    above: rgb(149, 178, 97),
    hollow: rgb(136, 168, 89),
    between: rgb(150, 179, 98),
    ridge: rgb(165, 190, 115),
    below: rgb(150, 179, 98),
  });
});

test("Straßburg dormers have glazed fronts, flashing and a raised cover", async ({ page }) => {
  const detail = await sampleTile(page, 2418, 4183, {
    face: [2424.7812, 4187.5938],
    glass: [2424.7188, 4186.7812],
    step: [2425.4688, 4185.3438],
    cover: [2412.8438, 4181.0938],
  });
  await detail.toEqual({
    face: rgb(66, 89, 101),
    glass: rgb(113, 147, 158),
    step: rgb(88, 98, 101),
    cover: rgb(162, 175, 172),
  });
});

test("the attic glazing and sill sit below the Straßburg gable", async ({ page }) => {
  const detail = await sampleTile(page, 2468, 4083, {
    attic: [2467.78125, 4082.90625],
    divider: [2468.40625, 4082.90625],
    sill: [2468.90625, 4084.15625],
    trim: [2470.96875, 4078.40625],
  });
  await detail.toEqual({
    attic: rgb(78, 96, 104),
    divider: rgb(198, 179, 160),
    sill: rgb(152, 138, 123),
    trim: rgb(187, 169, 152),
  });
});

test("two chimney tops stand above the roof at Bachmühle", async ({ page }) => {
  const detail = await sampleTile(page, 1125, 9435, {
    opening: [1124.5312, 9434.8438],
    brick: [1125.1562, 9437.4688],
    flank: [1123.6562, 9437.3438],
    rim: [1144.7188, 9436.0938],
  });
  await detail.toEqual({
    opening: rgb(68, 72, 73),
    brick: rgb(162, 125, 95),
    flank: rgb(182, 140, 107),
    rim: rgb(225, 220, 203),
  });
});

test("the silage covers meet at a concrete divider with a dark strap", async ({ page }) => {
  const detail = await sampleTile(page, 1392, -3662, {
    greenPanel: [1378.9688, -3654.9062],
    palePanel: [1403.9688, -3675.7188],
    divider: [1392.4062, -3679.2812],
    strap: [1405.1562, -3658.9062],
  });
  await detail.toEqual({
    greenPanel: rgb(128, 151, 147),
    palePanel: rgb(189, 205, 203),
    divider: rgb(232, 225, 205),
    strap: rgb(114, 122, 118),
  });
});

async function checkStorageBay(page: Page) {
  const detail = await sampleTile(page, -445, 11066, {
    earth: [-440.1562, 11043.2812],
    crown: [-444.2812, 11065.0312],
    rim: [-436.9062, 11040.7812],
  });
  await detail.toEqual({
    earth: rgb(106, 84, 62),
    crown: rgb(139, 178, 91),
    rim: rgb(232, 225, 205),
  });
}

test("a foreground crown still screens the near end of the storage bay", async ({ page }) => {
  await checkStorageBay(page);
});

test("WebGL 1 keeps the tree and storage bay in the right depth order", async ({ page }) => {
  await page.addInitScript(() => {
    const canvas = HTMLCanvasElement.prototype;
    canvas.getContext = new Proxy(canvas.getContext, {
      apply(target, context, args) {
        if (args[0] === "webgl2") return null;
        return Reflect.apply(target, context, args);
      },
    });
  });
  await checkStorageBay(page);
});

test("the storage bay and foreground tree survive WebGL context loss", async ({ page }) => {
  await page.addInitScript(() => {
    const gl = WebGL2RenderingContext.prototype;
    const draw = gl.drawArrays;
    gl.drawArrays = function (...args) {
      if (this.drawingBufferWidth > 1) {
        gl.drawArrays = draw;
        this.getExtension("WEBGL_lose_context")?.loseContext();
        if (this.isContextLost()) performance.mark("lost-survey");
        return;
      }
      return draw.apply(this, args);
    };
  });
  await checkStorageBay(page);
  expect(await page.evaluate(() => performance.getEntriesByName("lost-survey").length)).toBe(1);
});

test("training poles are visible on the sand at the open riding arena", async ({ page }) => {
  // Midpoints from the 20 cm crop. The old storage roof hid all three.
  const detail = await sampleTile(page, 8648, 7002, {
    west: [8644.01, 7001.9],
    middle: [8647.95, 7001.71],
    east: [8651.9, 7001.53],
    sand: [8646, 7001.6],
  });
  await detail.toEqual({
    west: rgb(242, 235, 218),
    middle: rgb(242, 235, 218),
    east: rgb(242, 235, 218),
    sand: rgb(223, 202, 171),
  });
});

async function recordSurveyUploads(page: Page) {
  await page.addInitScript(() => {
    const buffers: number[] = [];
    Object.assign(window, { surveyUploads: buffers });
    for (const gl of [WebGLRenderingContext.prototype, WebGL2RenderingContext.prototype]) {
      gl.bufferData = new Proxy(gl.bufferData, {
        apply(target, context, args) {
          if (args[0] === context.ARRAY_BUFFER && ArrayBuffer.isView(args[1]))
            buffers.push(args[1].byteLength);
          return Reflect.apply(target, context, args);
        },
      });
    }
  });
}

async function expectMobileUploadBudget(page: Page) {
  const uploads = await page.evaluate(
    () => (window as typeof window & { surveyUploads: number[] }).surveyUploads,
  );
  expect(uploads.some((bytes) => bytes > 1024)).toBe(true);
  expect(Math.max(...uploads)).toBeLessThan(384 * 1024);
  expect(uploads.reduce((sum, bytes) => sum + bytes, 0)).toBeLessThan(1.5 * 1024 * 1024);
}

test("dense woodland stays below 384 KiB per upload and keeps its colours", async ({ page }) => {
  // 438 measured crowns share the forest cell west of town.
  await recordSurveyUploads(page);
  const forest = await sampleTile(page, -4407, 2348, {
    crown: [-4398.66, 2358.09],
    trunk: [-4404.16, 2339.66],
    tip: [-4400.16, 2366.47],
  });
  await forest.toEqual({
    crown: rgb(131, 167, 85),
    trunk: rgb(96, 86, 62),
    tip: rgb(157, 197, 96),
  });
  await expectMobileUploadBudget(page);
});

test("the nursery keeps both silver-green shades within the mobile upload budget", async ({
  page,
}) => {
  await recordSurveyUploads(page);
  const crowns = await sampleTile(page, 11997, 3706, {
    green: [11974.16, 3696.22],
    silver: [11978.59, 3697.59],
    shaded: [11980.78, 3700.28],
    tip: [11974.84, 3692.97],
  });
  await crowns.toEqual({
    green: rgb(123, 157, 139),
    silver: rgb(124, 169, 166),
    shaded: rgb(100, 137, 134),
    tip: rgb(143, 183, 162),
  });
  await expectMobileUploadBudget(page);
});

test("the nursery tunnel has two doors beneath its curved roof", async ({ page }) => {
  const entrance = await sampleTile(page, 11267, 4643, {
    endWall: [11273.72, 4643.59],
    leftDoor: [11265.41, 4641.91],
    rightDoor: [11268.97, 4642.72],
    roof: [11276.03, 4640.84],
  });
  await entrance.toEqual({
    endWall: rgb(161, 172, 162),
    leftDoor: rgb(137, 165, 161),
    rightDoor: rgb(115, 147, 148),
    roof: rgb(173, 186, 186),
  });
});

// Allow minor rounding of the packed colour and framebuffer conversion.
function rgb(...values: number[]) {
  return values.map((value) => expect.closeTo(value, -1));
}
