import { expect, test } from "@playwright/test";
import shopping from "../../src/data/shopping.json";

// Native map centres checked against each forecourt's painted bays.
const parkingCentres = {
  aldi: [7216.7, 4155.5],
  feneberg: [2585.6, 2205.3],
  edeka: [4746.4, 1097.5],
  netto: [5055.6, 1208.2],
};

test("each shop frames its own customers and loads its close-up forecourt on demand", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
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
  await page.clock.install();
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
  await page.getByRole("button", { name: "Ebenen" }).click();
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
