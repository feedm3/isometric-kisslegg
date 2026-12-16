import { expect, test } from "@playwright/test";
import runs from "../../src/data/runs.json";

test("running scenes load only nearby artwork and retain their shirts at maximum zoom", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date(0));
  const paths: string[] = [];
  page.on("request", (r) => paths.push(new URL(r.url()).pathname));
  await page.goto("/#segelflug");
  await expect(page.locator(".sailplane").first()).toBeAttached();
  for (const [id, { point }] of Object.entries(runs)) {
    const folder = `/map/${id}/`;
    expect(paths.some((path) => path.includes(folder))).toBe(false);
    await page.goto(`/?view=${point.join(",")},8`);
    const runner = page.locator(`[data-route="${id}"]`);
    await expect(runner).toBeInViewport();
    await expect
      .poll(() =>
        runner.evaluate((canvas: HTMLCanvasElement) => {
          const pixels = canvas
            .getContext("2d")
            ?.getImageData(0, 0, canvas.width, canvas.height).data;
          if (!pixels) return 0;
          let colour = 0;
          for (let i = 0; i < pixels.length; i += 4) {
            if (pixels[i + 3] === 255 && Math.abs(pixels[i] - pixels[i + 2]) > 75) colour++;
          }
          return colour;
        }),
      )
      .toBeGreaterThan(90);
    expect(
      paths.some(
        (path) =>
          path.startsWith("/_atlas/") &&
          path.includes(`${folder}models/`) &&
          path.endsWith(".webp"),
      ),
    ).toBe(true);
    const bytes = await page.evaluate(
      (folder) =>
        performance
          .getEntriesByType("resource")
          .filter((r) => r.name.includes(folder))
          .reduce((sum, r) => sum + (r as PerformanceResourceTiming).encodedBodySize, 0),
      folder,
    );
    expect(bytes).toBeLessThan(60000);
  }
});

test("the park run keeps its base art on a failed upgrade and rejoins live time", async ({
  page,
}) => {
  await page.clock.setFixedTime(new Date(0));
  await page.route("**/parklauf/models/*.webp", (route) => route.abort());
  await page.goto("/#parklauf");
  const runner = page.locator('[data-route="parklauf"]');
  await expect(runner).toBeInViewport();
  await expect(page.locator(".drive-follow strong")).toHaveText("Lauf im Schlosspark");
  const at = () => runner.evaluate((canvas: HTMLCanvasElement) => canvas.style.transform);
  await page.waitForLoadState("networkidle");
  expect(
    await runner.evaluate(
      (canvas: HTMLCanvasElement) =>
        canvas
          .getContext("2d")
          ?.getImageData(0, 0, canvas.width, canvas.height)
          .data.filter((x, i) => i % 4 === 3 && x === 255).length,
    ),
  ).toBeGreaterThan(20);
  await page.getByRole("button", { name: "Optionen", exact: true }).click();
  const motion = page.getByRole("switch", { name: "Leben auf der Karte" });
  await motion.click();
  const paused = await at();
  await page.clock.setFixedTime(new Date(3000));
  // Give the street painter a display cycle before inspecting the frozen pose.
  await page.evaluate(
    () =>
      new Promise<void>((done) => {
        const start = performance.now();
        function frame() {
          if (performance.now() - start > 100) done();
          else requestAnimationFrame(frame);
        }
        requestAnimationFrame(frame);
      }),
  );
  expect(await at()).toEqual(paused);
  await motion.click();
  await expect.poll(at).not.toEqual(paused);
  await expect(runner).toBeInViewport();
});
