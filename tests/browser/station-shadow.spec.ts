import { expect, test } from "@playwright/test";

const epoch = Date.UTC(2026, 0, 1, 10);

for (const [route, coach, arrival, rolling] of [
  ["ice", 2, 0, 16],
  ["bodo", 0, 5, 24],
] as const) {
  test(`the ${route} casts a shadow on exposed tracks and leaves the station roof clear`, async ({
    page,
  }) => {
    await page.emulateMedia({ reducedMotion: "no-preference" });
    await page.clock.setFixedTime(epoch + arrival * 1000);
    await page.goto("/?view=1125,-65,5");
    const car = page.locator(`canvas.train-car[data-route="${route}"]`).nth(coach);
    const transform = () => car.evaluate((c) => c.style.transform);
    const inspect = async () => {
      // The base preview also omits a shadow under a roof. Wait for detail.
      await expect.poll(() => car.evaluate((c) => c.style.padding)).not.toBe("");
      const pixels = await car.evaluate((canvas: HTMLCanvasElement) => {
        const ctx = canvas.getContext("2d");
        if (!ctx) throw Error("No train canvas");
        const { width, height } = canvas;
        const rgba = ctx.getImageData(0, 0, width, height).data;
        const m = new DOMMatrix(canvas.style.transform);
        const style = getComputedStyle(canvas);
        const left = parseFloat(style.paddingLeft);
        const top = parseFloat(style.paddingTop);
        const dx = (parseFloat(style.width) - left - parseFloat(style.paddingRight)) / width;
        const dy = (parseFloat(style.height) - top - parseFloat(style.paddingBottom)) / height;
        let body = 0;
        let shade = 0;
        let roof = 0;
        let samples = 0;
        for (let i = 0; i < rgba.length; i += 4) {
          const alpha = rgba[i + 3];
          const x = m.e + left + (((i / 4) % width) + 0.5) * dx;
          const y = m.f + top + (Math.floor(i / 4 / width) + 0.5) * dy;
          // Interior strips on the solar roof and the eastern gable,
          // independently of the generated carriage masks.
          const covered =
            canvas.dataset.route === "ice"
              ? x > 1052 && x < 1114 && Math.abs(y + 87 + 0.24 * (x - 1052)) < 2
              : x > 1104 && x < 1114 && y > -112 && y < -108;
          if (covered) {
            samples++;
            if (alpha > 3) roof++;
          } else if (alpha > 200) body++;
          else if (alpha > 3 && rgba[i] + rgba[i + 1] + rgba[i + 2] < 24) shade++;
        }
        return { body, shade, roof, samples };
      });
      expect(pixels.body).toBeGreaterThan(1000);
      expect(pixels.shade).toBeGreaterThan(100);
      expect(pixels.samples).toBeGreaterThan(100);
      expect(pixels.roof).toBe(0);
      return pixels;
    };

    const stopped = await inspect();
    const anchor = await transform();
    await page.clock.setFixedTime(epoch + rolling * 1000);
    await expect.poll(transform).not.toBe(anchor);
    await inspect();
    await page.clock.setFixedTime(epoch + 720_000 + arrival * 1000);
    await expect.poll(transform).toBe(anchor);
    expect(await inspect()).toEqual(stopped);
  });
}
