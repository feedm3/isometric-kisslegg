import { expect, test } from "@playwright/test";
import { version } from "../../package.json";
import atlas from "../../src/data/atlas.json";
import { homeView } from "../../src/lib/home-view";
import { expectSameView } from "./map-view";

test("desktop atlas, place links, controls and attribution", async ({ page }) => {
  const failures: string[] = [];
  page.on("pageerror", (e) => failures.push(e.message));
  page.on("response", (r) => {
    if (r.status() >= 400) failures.push(r.url());
  });
  await page.goto("/");
  await expect(page.locator(".leaflet-tile-loaded").first()).toBeVisible();
  await expect(page.locator("canvas.vehicle").first()).toBeAttached();
  await expect(page.locator(".map-canvas")).not.toContainText("Neues Schloss");
  await page.locator("summary").filter({ hasText: "Orte" }).click();
  await page.getByRole("button", { name: "Neues Schloss", exact: true }).click();
  await expect(page).toHaveURL(/#palace$/);
  await expect(page.getByRole("heading", { name: "Neues Schloss" })).toBeVisible();
  await page.reload();
  await expect(page.getByRole("heading", { name: "Neues Schloss" })).toBeVisible();
  await expect(page.locator(".map-canvas [title='Neues Schloss']")).toHaveCount(0);
  await page.getByRole("button", { name: "Über die Karte" }).click();
  await expect(page.getByRole("dialog")).toContainText("OpenStreetMap");
  const dialog = page.getByRole("dialog");
  await expect(dialog).toContainText(`Version ${version}`);
  await expect(dialog.getByRole("link", { name: "Fabian Dietenberger" })).toHaveAttribute(
    "href",
    "https://www.dietenberger.me/",
  );
  await dialog.getByRole("button", { name: "Schließen", exact: true }).click();
  await expect(dialog).toBeHidden();
  await page.getByRole("button", { name: "Kißlegg – zur Kartenübersicht" }).click();
  await expect(page.getByRole("list", { name: "Szenen", exact: true })).toBeVisible();
  expect(failures).toEqual([]);
});

test("keyboard navigation opens a focused place detail and returns to scenes", async ({ page }) => {
  await page.goto("/");
  await page.locator("summary").filter({ hasText: "Orte" }).press("Enter");
  await page.getByRole("button", { name: "Schaupunkt am Zellersee" }).press("Enter");
  const [x, y] = atlas.points.lakeside;
  // A place link keeps the zoom of the opening view.
  await expectSameView(page, { x, y, scale: 2 ** (homeView.zoom - atlas.nativeZoom) });
  await expect(page.getByRole("heading", { name: "Schaupunkt am Zellersee" })).toBeFocused();
  await expect(page).toHaveURL(/#lakeside$/);
  await page.getByRole("button", { name: "Zu den Szenen" }).click();
  await expect(page.getByRole("heading", { name: "Szenen" })).toBeFocused();
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.getByRole("button", { name: "Ebenen" }).click();
  await expect(page.getByRole("switch", { name: "Leben auf der Karte" })).not.toBeChecked();
});

test("a direct story link opens details without a map pin", async ({ page }) => {
  await page.goto("/#column");
  await expect(page.getByRole("heading", { name: "Mariensäule" })).toBeVisible();
  await expect(page.locator(".map-canvas [title='Mariensäule']")).toHaveCount(0);
  await page.getByRole("button", { name: "Zu den Szenen" }).click();
  await expect(page.getByRole("list", { name: "Szenen" })).toBeVisible();
});

test("the mobile guide opens places from the list and the unlocked search", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 640 });
  await page.goto("/");
  await page.getByRole("button", { name: "Entdecken", exact: true }).click();
  await page.locator("summary").filter({ hasText: "Orte" }).click();
  const places = page.getByRole("list", { name: "Orte", exact: true });
  await places.getByRole("button", { name: "Schaupunkt am Zellersee" }).click();
  await expect(page.getByRole("heading", { name: "Schaupunkt am Zellersee" })).toBeInViewport();
  await expect(page).toHaveURL(/#lakeside$/);
  await page
    .getByRole("button", { name: "Kißlegg – zur Kartenübersicht" })
    .click({ clickCount: 4 });
  await page.getByRole("searchbox").fill("altes schloss");
  await places.getByRole("button", { name: "Altes Schloss" }).click();
  await expect(page.getByRole("heading", { name: "Altes Schloss" })).toBeInViewport();
  await expect(page).toHaveURL(/#castle$/);
});

test("the regional overview zooms into the selected village", async ({ page }) => {
  await page.goto("/#region");
  const village = page.locator('.village-pin[title="Bärenweiler"]');
  await expect(village).toBeInViewport();
  await village.click();
  await expect(page).toHaveURL(/view=/);
  await expect(
    page.locator(".settlement-name").filter({ hasText: "Bärenweiler" }).first(),
  ).toBeInViewport();
  await expect(page.getByRole("list", { name: "Szenen" })).toBeVisible();
});

test("settlement names yield to close views and respect the layer switch", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/?view=-474,-3301,3.5");
  const name = page.locator(".settlement-name span").filter({ hasText: "Stolzensee" });
  await expect(name).toBeInViewport();
  await page.getByRole("button", { name: "Vergrößern", exact: true }).click();
  await expectSameView(page, { x: -474, y: -3301, scale: 2 });
  await expect(page.locator(".settlement-name, .village-pin")).toHaveCount(0);
  await page.getByRole("button", { name: "Verkleinern", exact: true }).click();
  await expect(name).toBeInViewport();
  await page.getByRole("button", { name: "Ebenen" }).click();
  const names = page.getByRole("switch", { name: "Ortsnamen" });
  await names.click();
  await expect(name).toHaveCount(0);
  await names.click();
  await expect(name).toBeInViewport();
});
