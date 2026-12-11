import { expect, type Response, test } from "@playwright/test";
import encounters from "../../src/data/encounters.json";
import { painted } from "./neighbourhood-helpers";

const details = [
  ["schlossstoerche", "Klappern auf dem Schlossdach", [255, 253, 241]], // stork plumage
  ["apfel-im-hut", "Ein Apfel im Hut", [190, 66, 81]], // striped awning
  ["platsch-am-obersee", "Platsch! Eine Arschbombe im Obersee", [255, 202, 49]], // duck ring
  ["handstand", "Papa, so geht das!", [34, 123, 130]], // father's jersey
  ["hatschi", "Hatschi, kleines Kälbchen!", [171, 81, 48]], // chestnut flank
  ["hochzeitsfoto", "Alle mal lächeln!", [45, 67, 87]], // groom's suit
  ["fliegende-scheibe", "Fang die Scheibe!", [252, 113, 66]], // orange disc
  ["doppelpass", "Doppelpass auf dem Bolzplatz", [247, 233, 201]], // ball and cone stripes
  ["kaffeepause-am-see", "Kaffeepause am Zellersee", [84, 137, 174]], // bicycle frame
] as const;

test("outdoor encounters stay local, animate at inspection zoom and open from their painted props", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date(0));
  const responses: Response[] = [];
  page.on("response", (response) => {
    if (response.url().includes("/map/encounters/")) responses.push(response);
  });
  await page.goto("/#segelflug");
  await expect(page.locator(".sailplane").first()).toBeAttached();
  await page.waitForLoadState("networkidle");
  expect(responses).toEqual([]);

  for (const [id, title, colour] of details) {
    const site = encounters.find((entry) => entry.id === id);
    if (!site) throw Error(`Missing encounter ${id}`);
    responses.length = 0;
    await page.clock.setFixedTime(new Date(0));
    await page.goto(`/?view=${site.point.join(",")},6`);
    const artwork = page.locator(`canvas[data-map-activity="${id}"]`);
    await expect(artwork).toBeInViewport();
    await expect
      .poll(() =>
        artwork.evaluate(
          (canvas: HTMLCanvasElement) => canvas.width / canvas.getBoundingClientRect().width,
        ),
      )
      .toBeCloseTo(1.5, 1); // zoom 6 uses 8 CSS pixels per 12 detail samples
    const assets = responses.filter((r) => r.url().includes(`/map/encounters/${id}/`));
    for (const tier of ["actors", "close"]) {
      expect(
        assets.some((r) =>
          new RegExp(`/_atlas/[a-f0-9]+/map/encounters/${id}/${tier}.rgba.webp$`).test(r.url()),
        ),
      ).toBe(true);
    }
    // Measure the WebP bodies even with the frozen page clock.
    const sizes = await Promise.all(assets.map(async (r) => (await r.body()).length));
    const bytes = sizes.reduce((n, size) => n + size, 0);
    expect(bytes, id).toBeGreaterThan(0);
    expect(bytes, id).toBeLessThan(id === "platsch-am-obersee" ? 110_000 : 60_000);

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

test("the market stays animated on the fallback and upgrades after a return visit", async ({
  page,
}) => {
  const close = "**/map/encounters/apfel-im-hut/close.rgba.webp";
  await page.route(close, (route) => route.abort());
  await page.goto("/#apfel-im-hut");
  const market = page.locator('canvas[data-map-activity="apfel-im-hut"]');
  const snapshot = () => market.evaluate((c: HTMLCanvasElement) => c.toDataURL());
  await expect.poll(() => painted(market)).toBe(true);
  await page.waitForLoadState("networkidle");
  await expect.poll(() => market.evaluate((c: HTMLCanvasElement) => c.width)).toBeLessThan(60);
  const initial = await snapshot();
  await expect.poll(snapshot).not.toBe(initial);
  await page.goto("/#segelflug");
  await expect(market).toBeHidden();
  await page.unroute(close);
  await page.goto("/#apfel-im-hut");
  await expect.poll(() => market.evaluate((c: HTMLCanvasElement) => c.width)).toBeGreaterThan(240);
  await expect.poll(() => painted(market)).toBe(true);
  await page.goto("/#segelflug");
  await expect(market).toBeHidden();
  await expect.poll(() => market.evaluate((c: HTMLCanvasElement) => c.width)).toBeLessThan(60);
});
