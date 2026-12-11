import { expect, test } from "@playwright/test";
import encounters from "../../src/data/encounters.json";
import { painted } from "./neighbourhood-helpers";

const details = [
  ["fliegende-scheibe", "Fang die Scheibe!", [252, 113, 66]], // orange disc
  ["doppelpass", "Doppelpass auf dem Bolzplatz", [247, 233, 201]], // ball and cone stripes
  ["kaffeepause-am-see", "Kaffeepause am Zellersee", [84, 137, 174]], // bicycle frame
] as const;

test("outdoor encounters stay local, animate at inspection zoom and open from their painted props", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date(0));
  const requests: string[] = [];
  page.on("request", (request) => {
    const path = new URL(request.url()).pathname;
    if (path.includes("/map/encounters/")) requests.push(path);
  });
  await page.goto("/#segelflug");
  await expect(page.locator(".sailplane").first()).toBeAttached();
  await page.waitForLoadState("networkidle");
  expect(requests).toEqual([]);

  for (const [id, title, colour] of details) {
    const site = encounters.find((entry) => entry.id === id);
    if (!site) throw Error(`Missing encounter ${id}`);
    await page.clock.setFixedTime(new Date(0));
    await page.goto(`/?view=${site.point.join(",")},6`);
    const artwork = page.locator(`canvas[data-map-activity="${id}"]`);
    await expect(artwork).toBeInViewport();
    await expect
      .poll(() => artwork.evaluate((canvas: HTMLCanvasElement) => canvas.width))
      .toBeGreaterThan(200);
    expect(
      requests.some((url) =>
        new RegExp(`/_atlas/[a-f0-9]+/map/encounters/${id}/close.rgba.webp$`).test(url),
      ),
    ).toBe(true);
    const bytes = await page.evaluate(
      (id) =>
        performance
          .getEntriesByType("resource")
          .filter((entry) => entry.name.includes(`/map/encounters/${id}/`))
          .reduce((n, entry) => n + (entry as PerformanceResourceTiming).encodedBodySize, 0),
      id,
    );
    expect(bytes).toBeLessThan(60_000);

    const prop = await artwork.evaluate((canvas: HTMLCanvasElement, rgb) => {
      const box = canvas.getBoundingClientRect();
      const pixels = canvas.getContext("2d")?.getImageData(0, 0, canvas.width, canvas.height).data;
      if (!pixels) throw Error("No canvas");
      for (let i = 0; i < pixels.length; i += 4) {
        if (pixels[i + 3] !== 255 || !rgb.every((v, k) => Math.abs(v - pixels[i + k]) < 3))
          continue;
        const pixel = i / 4;
        return {
          x: box.x + (((pixel % canvas.width) + 0.5) * box.width) / canvas.width,
          y: box.y + ((Math.floor(pixel / canvas.width) + 0.5) * box.height) / canvas.height,
        };
      }
      throw Error("Close-up prop missing");
    }, colour);
    await page.mouse.click(prop.x, prop.y);
    await expect(page).toHaveURL(new RegExp(`#${id}$`));
    await expect(page.locator(".discovery-caption")).toContainText(title);
    await expect(page.locator(".actor-highlight")).toBeAttached();
    const frame = () => artwork.evaluate((canvas: HTMLCanvasElement) => canvas.toDataURL());
    const still = await frame();
    await page.clock.setFixedTime(new Date(1500));
    await expect.poll(frame).toBe(still);
    await page.emulateMedia({ reducedMotion: "no-preference" });
    await expect.poll(frame).not.toBe(still);
    await page.emulateMedia({ reducedMotion: "reduce" });
  }
});

test("the base dog scene works without the close-up sheet and comes back on a later visit", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  const detail = "**/map/encounters/fliegende-scheibe/close.rgba.webp";
  await page.route(detail, (route) => route.abort());
  const site = encounters.find((entry) => entry.id === "fliegende-scheibe");
  if (!site) throw Error("Missing dog scene");
  await page.goto(`/?view=${site.point.join(",")},6`);
  const dog = page.locator('canvas[data-map-activity="fliegende-scheibe"]');
  await expect.poll(() => painted(dog)).toBe(true);
  await expect(dog).toHaveJSProperty("width", 43);
  await page.unroute(detail);
  await page.goto("/#segelflug");
  await expect(dog).toBeHidden();
  await page.goto("/#fliegende-scheibe");
  await expect.poll(() => painted(dog)).toBe(true);
  await expect(page.locator(".discovery-caption")).toContainText("Fang die Scheibe!");
  await expect(page.locator(".actor-highlight")).toBeAttached();
});
