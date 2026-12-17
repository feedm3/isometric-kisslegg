import { devices, expect, test } from "@playwright/test";

test.use({ ...devices["Pixel 7"], browserName: "chromium" });

for (const [subject, view, selector, start] of [
  ["station coach", "1046,-89,6", '.train-car[data-route="bodo"]:visible', 0],
  ["pizza delivery car", "2779,1076,6", '[data-route="punto"]:visible', 316000],
] as const) {
  test(`a ${subject} crossing masks reuses its shadow and matches a fresh paint`, async ({
    page,
  }) => {
    const epoch = Date.UTC(2026, 0, 1, 10) + start;
    await page.emulateMedia({ reducedMotion: "no-preference" });
    await page.clock.setFixedTime(epoch);
    await page.goto(`/?view=${view}`);
    const vehicle = page.locator(selector).first();
    const ready = () => expect.poll(() => vehicle.evaluate((c) => c.style.padding)).not.toBe("");
    await ready();
    // Count shadow layers on this vehicle only, independently of other traffic.
    await vehicle.evaluate((canvas: HTMLCanvasElement) => {
      const ctx = canvas.getContext("2d");
      if (!ctx) throw Error("No vehicle canvas");
      canvas.dataset.fills = "0";
      ctx.fill = new Proxy(ctx.fill, {
        apply(fill, context, args) {
          if (ctx.globalCompositeOperation === "destination-over")
            canvas.dataset.fills = String(Number(canvas.dataset.fills) + 1);
          return Reflect.apply(fill, context, args);
        },
      });
    });
    const pixels = () =>
      vehicle.evaluate(async (canvas: HTMLCanvasElement) => {
        const ctx = canvas.getContext("2d");
        if (!ctx) throw Error("No vehicle canvas");
        const image = ctx.getImageData(0, 0, canvas.width, canvas.height);
        return Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256", image.data)));
      });
    const advance = async (ms: number) => {
      const transform = await vehicle.evaluate((c) => c.style.transform);
      await page.clock.setFixedTime(epoch + ms);
      await expect.poll(() => vehicle.evaluate((c) => c.style.transform)).not.toBe(transform);
    };
    await advance(250);
    const fills = Number(await vehicle.getAttribute("data-fills"));
    expect(fills).toBeGreaterThan(0);
    const before = await pixels();
    await advance(700);
    const after = await pixels();
    expect(after).not.toEqual(before);
    expect(Number(await vehicle.getAttribute("data-fills"))).toBe(fills);

    await page.reload();
    await ready();
    expect(await pixels()).toEqual(after);
  });
}
