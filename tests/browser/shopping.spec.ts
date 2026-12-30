import { expect, test } from "@playwright/test";
import shopping from "../../src/data/shopping.json";
import { painted } from "./neighbourhood-helpers";

// Native map centres checked against each forecourt's painted bays.
const parkingCentres = {
  aldi: [7222.5, 4154.25],
  feneberg: [2585.6, 2205.3],
  edeka: [4910, 1197.5],
  netto: [5055.6, 1208.2],
};

test("each shop frames its own customers and loads its close-up forecourt on demand", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date(0));
  const sceneRequests: string[] = [];
  page.on("request", (request) => {
    if (/\/map\/shopping-/.test(request.url())) sceneRequests.push(request.url());
  });
  await page.goto("/#grundschule");
  await expect(page.locator(".schoolyard-person").first()).toBeAttached();
  expect(sceneRequests).toHaveLength(0);

  const scenes = page.getByRole("list", { name: "Szenen" });
  await expect(scenes).toBeVisible();
  await expect(
    scenes.getByRole("button", { name: /^Einkauf bei (ALDI|Feneberg|Netto|EDEKA)/i }),
  ).toHaveCount(0);

  for (const key of ["aldi", "feneberg", "edeka", "netto"] as const) {
    await page.goto(`/#einkauf-${key}`);
    await expect(page.locator(".drive-follow")).toHaveText(/^Einkauf bei /);
    const driver = page.locator(`[data-route="${key}-driver"]`);
    await expect(driver).toBeInViewport();
    await page.goto(`/?view=${shopping[key].point.join(",")},6`);
    for (const role of ["driver", "customer-car"]) {
      const actor = page.locator(`[data-route="${key}-${role}"]`);
      await expect(actor).toBeInViewport();
      await expect
        .poll(() =>
          actor.evaluate((node: HTMLCanvasElement) =>
            node
              .getContext("2d")
              ?.getImageData(0, 0, node.width, node.height)
              .data.some((v, i) => i % 4 === 3 && v === 255),
          ),
        )
        .toBe(true);
    }
    await expect.poll(() => painted(page.locator(`[data-route^="${key}-parked-"]`))).toBe(true);
    const bayError = await page
      .locator(`[data-route="${key}-customer-car"]`)
      .evaluate((car: HTMLCanvasElement, [x, y]) => {
        const { e, f } = new DOMMatrix(car.style.transform);
        const anchor = Number.parseFloat(car.style.width) / 2;
        return Math.hypot(e + anchor - x, f + anchor - y);
      }, parkingCentres[key]);
    expect(bayError).toBeLessThan(1);
    await expect(
      page.locator(`.scene-decor-tile[src*="/shopping-${key}/"]`).first(),
    ).toHaveJSProperty("complete", true);
    expect(
      sceneRequests.some((url) =>
        new RegExp(`/_atlas/[a-f0-9]+/map/shopping-${key}/detail-`).test(url),
      ),
    ).toBe(true);
  }
});

test("the ALDI driver enters the shop and comes back before the car leaves its bay", async ({
  page,
}) => {
  await page.clock.install({ time: new Date(-60_000) });
  await page.clock.pauseAt(new Date(0));
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/#einkauf-aldi");
  const car = page.locator('[data-route="aldi-customer-car"]');
  const driver = page.locator('[data-route="aldi-driver"]');
  await expect(car).toBeInViewport();
  const carPosition = () => car.evaluate((node: HTMLElement) => node.style.transform);
  const driverPainted = () =>
    driver.evaluate((node: HTMLCanvasElement) =>
      node
        .getContext("2d")
        ?.getImageData(0, 0, node.width, node.height)
        .data.some((v, i) => i % 4 === 3 && v === 255),
    );
  const bay = await carPosition();
  await expect.poll(driverPainted).toBe(true);
  await page.getByRole("button", { name: "Optionen" }).click();
  await page.getByRole("switch", { name: "Leben auf der Karte" }).click();
  await page.clock.fastForward(25000);
  await expect.poll(driverPainted).toBe(false);
  expect(await carPosition()).toBe(bay);
  await page.clock.fastForward(25000);
  await expect.poll(driverPainted).toBe(true);
  expect(await carPosition()).toBe(bay);
  await page.clock.fastForward(34000);
  await expect.poll(carPosition).not.toBe(bay);
  expect(await driverPainted()).toBe(false);
});

test("the forecourt preserves translucent edges when scaled over the map", async ({ page }) => {
  // Identical 2×2 artwork with an opaque pixel, a transparent pixel and two translucent colours.
  const webp =
    "UklGRkQAAABXRUJQVlA4TDcAAAAvAUAAEB9AIEARjtji/yBTxDREAH28+k8pgQBxIMKZfBcCAUKYOG/GYsjF9rmgJEAAFGUkov/BAA==";
  const png =
    "iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAYAAABytg0kAAAAGklEQVR4nGN0tDKwsVd4eZjlFMenI1zMiQ0ANiAGbqHc0GUAAAAASUVORK5CYII=";
  await page.route("**/map/shopping-aldi/forecourt.rgba.webp", (route) =>
    route.fulfill({ contentType: "image/webp", body: Buffer.from(webp, "base64") }),
  );
  await page.goto("/#einkauf-aldi");
  const forecourt = page.locator('.scene-base-decor[class*="shopping-aldi/forecourt"]');
  const equal = await forecourt.evaluate(
    async (art: HTMLImageElement | HTMLCanvasElement, original) => {
      const reference = new Image();
      reference.src = `data:image/png;base64,${original}`;
      await reference.decode();
      const canvas = document.createElement("canvas");
      canvas.width = canvas.height = 7;
      const ctx = canvas.getContext("2d", { willReadFrequently: true });
      if (!ctx) throw Error("Canvas unavailable");
      const paint = (image: CanvasImageSource) => {
        ctx.fillStyle = "#ede6db";
        ctx.fillRect(0, 0, 7, 7);
        ctx.drawImage(image, 0, 0, 7, 7);
        return ctx.getImageData(0, 0, 7, 7).data;
      };
      const before = paint(reference),
        after = paint(art);
      return before.every((value, i) => value === after[i]);
    },
    png,
  );
  expect(equal).toBe(true);
});

test("the store buildings retain their details at maximum zoom", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date(0));
  // Native samples on the sliding doors, mosaic and both new Erlenweg PV roofs.
  for (const [key, x, y, colour] of [
    ["aldi", 7188.9, 4066.6, [91, 118, 123]],
    ["netto", 5100.47, 1154.7, [82, 108, 115]],
    ["feneberg", 2581.24, 2271.8, [131, 172, 79]],
    ["edeka", 4969.94, 1091.63, [62, 80, 97]],
    ["edeka", 5029.25, 1319.86, [62, 80, 97]],
  ] as const) {
    await page.goto(`/?view=${x},${y},8`);
    const tiles = page.locator(`.scene-decor-tile[src*="/shopping-${key}/"]`);
    await expect
      .poll(() =>
        tiles.evaluateAll(
          (images, [x, y]) => {
            for (const node of images) {
              const image = node as HTMLImageElement;
              if (!image.complete || !image.naturalWidth) continue;
              const u = (x - parseFloat(image.style.left)) / parseFloat(image.style.width);
              const v = (y - parseFloat(image.style.top)) / parseFloat(image.style.height);
              if (u < 0 || u >= 1 || v < 0 || v >= 1) continue;
              const canvas = document.createElement("canvas");
              canvas.width = canvas.height = 1;
              const ctx = canvas.getContext("2d");
              if (!ctx) throw Error("Canvas unavailable");
              ctx.drawImage(
                image,
                Math.floor(u * image.naturalWidth),
                Math.floor(v * image.naturalHeight),
                1,
                1,
                0,
                0,
                1,
                1,
              );
              return Array.from(ctx.getImageData(0, 0, 1, 1).data);
            }
          },
          [x, y],
        ),
      )
      .toEqual([...colour, 255]);
  }
});
