import { expect, test } from "@playwright/test";
import dressing from "../../src/data/scene-dressing.json";
import { renderedView } from "./map-view";
import { painted } from "./neighbourhood-helpers";

const lf20 = dressing.feuerwehr.lf20;
const landscape = { width: 844, height: 390 };
const portrait = { width: 390, height: 844 };

test("the old garden race link still opens the race and updates the shared link", async ({
  page,
}) => {
  await page.goto("/#minifeuerwehr");
  await expect(page.locator(".discovery-caption")).toContainText(
    "Rennschnecke gegen Karottenflitzer",
  );
  await expect(page).toHaveURL(/#karottenflitzer$/);
});

test("rotating after zooming into the fire engine keeps the chosen scale", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.setViewportSize(portrait);
  await page.goto("/#feuerwehr");
  await expect(page.locator(".discovery-caption")).toBeVisible();
  await page.getByRole("button", { name: "Vergrößern", exact: true }).click();
  await expect(page).toHaveURL(/\?view=/);
  const { scale } = await renderedView(page);
  await page.setViewportSize(landscape);
  await expect
    .poll(() => page.locator(".map-canvas").evaluate((map) => map.clientHeight))
    .toBeLessThan(400);
  expect((await renderedView(page)).scale).toBeCloseTo(scale, 2);
});

test("the base LF 20 can open the whole drill even when its detail pack fails", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.setViewportSize({ width: 390, height: 790 });
  const pack = "**/map/scene-dressing/feuerwehr/close.pack";
  await page.route(pack, (route) => route.abort());
  const request = page.waitForEvent("requestfailed", (r) =>
    r.url().endsWith("/feuerwehr/close.pack"),
  );
  await page.goto(`/?view=${lf20.routes[0].point.join(",")},8`);
  await request;
  const truck = page.locator('canvas[data-route="feuerwehr-lf20"]');
  await expect.poll(() => painted(truck)).toBe(true);
  await expect(truck).toHaveJSProperty("width", lf20.frame.width);
  // Tap the silver equipment shutters while the basin lies outside this close-up.
  const box = await truck.boundingBox();
  if (!box) throw Error("Missing fire engine");
  await page.mouse.click(box.x + box.width * 0.58, box.y + box.height * 0.46);
  await expect(page).toHaveURL(/#feuerwehr$/);
  await expect(page.locator(".discovery-caption")).toContainText("Löschübung mit Badeente");
  await expect(truck).toBeInViewport({ ratio: 0.99 });
  await expect(page.locator('canvas[data-route="feuerwehr"]')).toBeInViewport({ ratio: 0.99 });
  await page.unroute(pack);
  await page.reload();
  await expect(truck).toHaveJSProperty("width", lf20.details.at(-1)?.groups[0].frame.width);
});
