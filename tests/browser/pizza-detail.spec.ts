import { expect, type Locator, test } from "@playwright/test";

const terrace = "/?view=7845,3924,6";
const models = "**/map/pizza-express/models/";

async function samples(actor: Locator) {
  return actor.evaluate((canvas: HTMLCanvasElement) => {
    const data = canvas.getContext("2d")?.getImageData(0, 0, canvas.width, canvas.height).data;
    if (!data) throw Error("Canvas unavailable");
    let opaque = 0;
    for (let i = 3; i < data.length; i += 4) if (data[i] > 200) opaque++;
    return { opaque, position: canvas.style.transform };
  });
}

test("the parked car and terrace sharpen behind the trees without moving the camera", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date(0));
  const index = `${models}frames.bin`;
  const release = Promise.withResolvers<void>();
  await page.route(index, async (route) => {
    await release.promise;
    await route.continue();
  });
  const requested = page.waitForRequest(index);
  await page.goto(terrace);
  await requested;
  const actors = ["parasol-0", "parasol-1", "parasol-2", "parked-2"].map((id) =>
    page.locator(`canvas[data-route="pizza-express-${id}"]`),
  );
  const read = () => Promise.all(actors.map(samples));
  const base = await read();
  release.resolve();
  // At zoom six the model supplies eight samples per pixel on each axis,
  // up from two. Allow for the different rounding along the silhouettes.
  for (const i of [0, 1, 3]) {
    expect(base[i].opaque).toBeGreaterThan(100);
    await expect
      .poll(async () => (await samples(actors[i])).opaque)
      .toBeGreaterThan(12 * base[i].opaque);
  }
  // The crown clips the second parasol and completely covers the third.
  const close = await read();
  expect(close.map((a) => a.position)).toEqual(base.map((a) => a.position));
  expect(close[1].opaque).toBeLessThan(close[0].opaque);
  expect(close[2].opaque).toBe(0);
});

for (const asset of ["frames.bin", "0.rgba.webp"]) {
  test(`the paused terrace recovers a dropped ${asset} without leaving the scene`, async ({
    page,
  }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.clock.install({ time: new Date(0) });
    await page.clock.pauseAt(new Date(4000));
    let attempts = 0;
    await page.route(models + asset, (route) =>
      ++attempts === 1 ? route.abort() : route.continue(),
    );
    await page.goto(terrace);
    await expect.poll(() => attempts).toBe(1);
    await page.waitForLoadState("networkidle");
    const car = page.locator('canvas[data-route="pizza-express-parked-2"]');
    const base = await samples(car);
    expect(base.opaque).toBeGreaterThan(100);
    if (asset.endsWith(".webp")) {
      // The short pan keeps the car visible and the failed page in its cooldown.
      await page.clock.fastForward(5000);
      const left = () => car.evaluate((node) => node.getBoundingClientRect().left);
      const before = await left();
      await page.keyboard.press("ArrowRight");
      await page.clock.runFor(400);
      expect(await left()).toBeLessThan(before - 40);
      expect(attempts).toBe(1);
    }
    await page.clock.fastForward(31_000);
    await expect.poll(async () => (await samples(car)).opaque).toBeGreaterThan(12 * base.opaque);
    expect(attempts).toBe(2);
  });
}
