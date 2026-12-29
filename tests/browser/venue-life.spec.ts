import { expect, type Locator, test } from "@playwright/test";
import venues from "../../src/data/venues/venue-views.json";
import { toggleMotion } from "./neighbourhood-helpers";

async function painted(actor: Locator) {
  return actor.evaluate((node: HTMLCanvasElement) => {
    if (!node.checkVisibility()) return 0;
    const pixels = node.getContext("2d")?.getImageData(0, 0, node.width, node.height).data;
    return pixels?.filter((value, i) => i % 4 === 3 && value >= 200).length ?? 0;
  });
}

test("the shopping trip loads ahead of its return through town, even on a slow connection", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 728 });
  await page.clock.setFixedTime(new Date(0));
  const requests: string[] = [];
  page.on("request", (request) => {
    if (request.url().includes("/map/besorgung-netto/")) requests.push(request.url());
  });
  await page.goto("/?view=1871.75,1114.75,5");
  await page.waitForLoadState("networkidle");
  expect(requests).toEqual([]);

  const sheet = "**/map/besorgung-netto/actors.webp";
  const release = Promise.withResolvers<void>();
  await page.route(sheet, async (route) => {
    await release.promise;
    await route.continue();
  });
  const car = page.locator('[data-route="besorgung-netto-car"]');
  const started = page.waitForRequest(sheet);
  const received = page.waitForResponse(sheet);
  // The car is 272 native pixels east of this view, then 117 pixels.
  // Even after the delay the sheet arrives before the car reaches the map.
  await page.clock.setFixedTime(new Date(505_500));
  await started;
  await page.clock.setFixedTime(new Date(517_000));
  release.resolve();
  await received;
  await page.waitForLoadState("networkidle");
  await expect(car).not.toBeInViewport();
  await page.clock.setFixedTime(new Date(525_000));
  await expect(car).toBeInViewport();
  await expect.poll(() => painted(car)).toBeGreaterThan(100);

  await toggleMotion(page);
  await page.clock.setFixedTime(new Date(0));
  await expect(car).toBeInViewport();
  await toggleMotion(page);
  await expect(car).toBeHidden();
  await page.clock.setFixedTime(new Date(525_000));
  await expect(car).toBeInViewport();
  expect(requests.filter((url) => url.endsWith("/actors.webp"))).toHaveLength(1);
});

test("the editor keeps the shopping car in view over seeks and the loop seam", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date(0));
  await page.goto("/?editMode=true#besorgung-netto");
  const timeline = page.getByRole("region", { name: "Streckenverlauf" });
  const slider = timeline.getByRole("slider");
  const car = page.locator('[data-route="besorgung-netto-car"]');
  const position = () => car.evaluate((node: HTMLElement) => node.style.transform);
  await slider.fill("525");
  await timeline.getByRole("button", { name: "Folgen", exact: true }).click();
  await expect(car).toBeInViewport();
  await expect.poll(() => painted(car)).toBeGreaterThan(100);
  const town = await position();
  await slider.fill("720");
  await expect.poll(position).not.toBe(town);
  await expect(car).toBeInViewport();
  const seam = await position();
  await slider.fill("0");
  await expect(car).toBeInViewport();
  expect(await position()).toBe(seam);
  await slider.fill("525");
  await expect.poll(position).toBe(town);
  await expect(car).toBeInViewport();
});

test("venue art loads at its location and paints recognizable close-up actors", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date(0));
  const requests = new Set<string>();
  page.on("request", (request) => requests.add(new URL(request.url()).pathname));
  await page.goto("/#segelflug");
  await expect(page.locator(".sailplane").first()).toBeAttached();
  for (const id of Object.keys(venues)) {
    // The airfield's view takes in the cars parked at an inn nearby.
    if (id === "venue-parking") continue;
    expect([...requests].some((url) => url.includes(`/map/${id}/`))).toBe(false);
  }

  for (const [id, route, point] of [
    ["pizza-express", "punto", venues["pizza-express"].point],
    ["einkaufsfahrt", "tour-car", venues.einkaufsfahrt.point],
    ["besorgung-aldi", "besorgung-aldi-car", [5934.5, 2480.25]],
    ["besorgung-netto", "besorgung-netto-car", [2609, 1107.5]],
    ["besorgung-edeka", "besorgung-edeka-car", [4940.25, 1204.25]],
    ["hotel-yoga", "yoga-0", venues["hotel-yoga"].point],
    ["klaeranlage", "sample-bottle", [5232, 3132]],
    ["schlosspark-spielplatz", "swing", venues["schlosspark-spielplatz"].point],
    ["strandbad", "pool-swimmer", [-557.75, -387.75]],
    ["strandbad", "swimmer-0", [-549, -581]],
    ["strandbad", "towel-0", [-419, -461.5]],
    ["strandbad", "pommes-0", [-438, -427]],
    ["strandbad", "strandbad-parked-0", [-251, -451]],
  ] as const) {
    await page.goto(`/?view=${point.join(",")},6`);
    const actor = page.locator(`[data-route="${route}"]`);
    await expect(actor).toBeInViewport();
    await expect.poll(() => painted(actor)).toBeGreaterThan(35);
    await expect
      .poll(() =>
        [...requests].some((url) =>
          new RegExp(`/_atlas/[a-f0-9]+/map/${id}/models/[0-9]+\\.rgba\\.webp$`).test(url),
        ),
      )
      .toBe(true);
    await page.waitForLoadState("networkidle");
    if (route === "pool-swimmer" || route === "sample-bottle") {
      const fixture = page.locator(`.scene-decor-tile[src*="/${id}/"]`).first();
      await expect(fixture).toBeAttached();
      await expect
        .poll(() => fixture.evaluate((img: HTMLImageElement) => img.naturalWidth))
        .toBeGreaterThan(0);
    }
    const bytes = await page.evaluate(
      (id) =>
        performance
          .getEntriesByType("resource")
          .filter((entry) => entry.name.includes(`/map/${id}/`))
          .reduce((sum, entry) => sum + (entry as PerformanceResourceTiming).encodedBodySize, 0),
      id,
    );
    expect(bytes).toBeLessThan(150_000);
  }
});

test("the playground stays visible while close artwork is unavailable", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date(0));
  await page.route("**/schlosspark-spielplatz/models/*.webp", (route) => route.abort());
  await page.goto(`/?view=${venues["schlosspark-spielplatz"].point.join(",")},6`);
  const swing = page.locator('[data-route="swing"]');
  const tower = page.locator('[data-route="tower"]');
  await expect.poll(() => painted(swing)).toBeGreaterThan(30);
  await expect.poll(() => painted(tower)).toBeGreaterThan(30);
  await expect.poll(() => painted(page.locator('[data-route="decks"]'))).toBeGreaterThan(30);
  await page.goto("/#hotel-yoga");
  await expect(page.locator('[data-route="yoga-0"]')).toBeInViewport();
  await page.unroute("**/schlosspark-spielplatz/models/*.webp");
  const strip = page.waitForResponse(
    (response) =>
      response.ok() && /schlosspark-spielplatz\/models\/\d+\.rgba\.webp$/.test(response.url()),
  );
  await page.goto(`/?view=${venues["schlosspark-spielplatz"].point.join(",")},6`);
  await strip;
  await expect.poll(() => painted(tower)).toBeGreaterThan(300);
});

for (const [id, carId, arrive, wait, returnHome] of [
  ["pizza-express", "punto", 330, 4, 704],
  ["einkaufsfahrt", "tour-car", 82, 3, 230],
] as const) {
  test(`${id} follows the car to a stop and home while its driver runs the errand`, async ({
    page,
  }) => {
    await page.clock.install({ time: new Date(-1000) });
    await page.clock.pauseAt(new Date(0));
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.goto(`/#${id}`);
    const car = page.locator(`[data-route="${carId}"]`);
    const driver = page.locator(`[data-route="${id}-driver"]`);
    await expect(car).toBeInViewport();
    await expect.poll(() => painted(car)).toBeGreaterThan(120);
    await expect.poll(() => painted(driver)).toBeGreaterThan(5);
    const position = () => car.evaluate((el: HTMLElement) => el.style.transform);
    const home = await position();
    await page.getByRole("button", { name: "Optionen" }).click();
    const motion = page.getByRole("switch", { name: "Leben auf der Karte" });
    await motion.click();
    await page.clock.fastForward(25000);
    await expect.poll(position).not.toBe(home);
    await expect(car).toBeInViewport();
    await expect.poll(() => painted(driver)).toBe(0);
    await page.clock.fastForward((arrive - 25) * 1000);
    await expect(car).toBeInViewport();
    await expect.poll(() => painted(driver)).toBeGreaterThan(5);
    const atDestination = await position();
    expect(atDestination).not.toBe(home);
    if (id === "einkaufsfahrt") {
      // Third bay from the south in the Feneberg west row. The second is occupied.
      const distanceFromBay = await car.evaluate((node: HTMLCanvasElement) => {
        const { e, f } = new DOMMatrix(node.style.transform);
        const anchor = Number.parseFloat(node.style.width) / 2;
        return Math.hypot(e + anchor - 2553, f + anchor - 2221.7);
      });
      expect(distanceFromBay).toBeLessThan(1);
    }
    await page.clock.fastForward(wait * 1000);
    expect(await position()).toBe(atDestination);
    if (id === "pizza-express") {
      await expect(page.locator(".drive-follow")).toHaveText("Pizza-Tour");
      await expect
        .poll(() => painted(page.locator('[data-route="pizza-recipient"]')))
        .toBeGreaterThan(5);
    }
    await motion.click();
    await page.clock.fastForward(30000);
    expect(await position()).toBe(atDestination);
    await motion.click();
    let now = arrive + wait + 30;
    if (id === "pizza-express") {
      // Resume at live time on the way to the second house.
      await expect.poll(position).not.toBe(atDestination);
      await expect.poll(() => painted(driver)).toBe(0);
      await page.clock.fastForward((381 - now) * 1000);
      now = 381;
      await expect(car).toBeInViewport();
      await expect.poll(() => painted(driver)).toBeGreaterThan(5);
      await expect
        .poll(() => painted(page.locator('[data-route="pizza-recipient"]')))
        .toBeGreaterThan(5);
      expect(await position()).not.toBe(atDestination);
    }
    await page.clock.fastForward((returnHome - now) * 1000);
    await expect.poll(position).toBe(home);
    await expect(car).toBeInViewport();
  });
}
