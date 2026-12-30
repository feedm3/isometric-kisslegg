import { expect, test } from "@playwright/test";
import { version } from "../../package.json";
import atlas from "../../src/data/atlas.json";
import { homeView } from "../../src/lib/home-view";
import { readRoadAssets, witness } from "../road-assets";
import { expectSameView } from "./map-view";

test("desktop atlas, place links, controls and attribution", async ({ page }) => {
  // The opening streets can stay empty longer than the assertion timeout.
  const car = witness(readRoadAssets(), (lane) => lane.town, homeView.x, homeView.y);
  await page.clock.setFixedTime(new Date(Math.round(car.phase * 1000)));
  const failures: string[] = [];
  page.on("pageerror", (e) => failures.push(e.message));
  page.on("response", (r) => {
    if (r.status() >= 400) failures.push(r.url());
  });
  await page.goto("/");
  await expect(page.locator(".leaflet-tile-loaded").first()).toBeVisible();
  await expect(page.locator(`canvas.vehicle[data-vehicle="${car.id}"]`)).toBeInViewport();
  await expect(page.locator(".map-canvas")).not.toContainText("Neues Schloss");
  await page.goto("/#palace");
  await expect(page.getByRole("heading", { name: "Neues Schloss" })).toBeVisible();
  await expect(page.locator(".map-canvas [title='Neues Schloss']")).toHaveCount(0);
  await page.getByRole("button", { name: "Über die Karte" }).click();
  const dialog = page.getByRole("dialog");
  const app = dialog.getByRole("link", { name: /Zur Kißlegg-App/ });
  await expect(app).toBeInViewport({ ratio: 1 });
  await expect(app).toHaveAttribute("href", "https://www.kisslegg.app/");
  await expect(dialog.locator(".atlas-version")).toContainText(`Version ${version} ·`);
  await expect(dialog.getByRole("link", { name: "Fabian Dietenberger" })).toHaveAttribute(
    "href",
    "https://www.dietenberger.me/",
  );
  await expect(dialog.getByRole("link", { name: "Quellcode auf GitHub" })).toHaveAttribute(
    "href",
    "https://github.com/feedm3/isometric-kisslegg",
  );
  const sources = dialog.getByText("Kartennachweise");
  const credit = dialog.getByText("OpenStreetMap-Mitwirkende");
  await expect(credit).toBeHidden();
  await sources.press("Enter");
  await expect(credit).toBeVisible();
  await sources.click();
  await expect(credit).toBeHidden();
  await dialog.getByRole("button", { name: "Schließen", exact: true }).click();
  await expect(dialog).toBeHidden();
  await page.getByRole("button", { name: /Kartennachweise/ }).click();
  await expect(credit).toBeVisible();
  await page.keyboard.press("Escape");
  await page.getByRole("button", { name: "Kißlegg – zur Kartenübersicht" }).click();
  await expect(page.getByRole("list", { name: "Szenen", exact: true })).toBeVisible();
  expect(failures).toEqual([]);
});

test("a place link focuses the detail and keyboard navigation returns to scenes", async ({
  page,
}) => {
  await page.goto("/#lakeside");
  const [x, y] = atlas.points.lakeside;
  await expectSameView(page, { x, y, scale: 2 ** (3 - atlas.nativeZoom) });
  await expect(page.getByRole("heading", { name: "Schaupunkt am Zellersee" })).toBeFocused();
  await expect(page).toHaveURL(/#lakeside$/);
  await page.getByRole("button", { name: "Zu den Szenen" }).press("Enter");
  await expect(page.getByRole("heading", { name: "Szenen" })).toBeFocused();
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.getByRole("button", { name: "Optionen" }).click();
  await expect(page.getByRole("switch", { name: "Leben auf der Karte" })).not.toBeChecked();
});

test("a direct story link opens details without a map pin", async ({ page }) => {
  await page.goto("/#column");
  await expect(page.getByRole("heading", { name: "Mariensäule" })).toBeVisible();
  await expect(page.locator(".map-canvas [title='Mariensäule']")).toHaveCount(0);
  await page.getByRole("button", { name: "Zu den Szenen" }).click();
  await expect(page.getByRole("list", { name: "Szenen" })).toBeVisible();
});

test("the mobile guide lists scenes without a separate places section", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 640 });
  await page.goto("/");
  await page.getByRole("button", { name: "Entdecken", exact: true }).click();
  const guide = page.getByRole("complementary");
  await expect(guide.getByRole("list", { name: "Szenen" })).toBeVisible();
  await expect(guide.locator("summary").filter({ hasText: "Orte" })).toHaveCount(0);
  await guide.getByRole("button", { name: "Geheimtipps" }).click();
  await guide
    .getByRole("group", { name: "Thema" })
    .getByRole("button", { name: "Unterwegs" })
    .click();
  expect(await guide.evaluate((el) => el.scrollWidth <= el.clientWidth)).toBe(true);
  await expect(guide.getByRole("button", { name: /Pizza-Tour/ })).toBeVisible();
  await expect(guide.getByRole("list", { name: "Orte" })).toHaveCount(0);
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
  await page.getByRole("button", { name: "Optionen" }).click();
  const names = page.getByRole("switch", { name: "Ortsnamen" });
  await names.click();
  await expect(name).toHaveCount(0);
  await names.click();
  await expect(name).toBeInViewport();
});

test("fullscreen preserves the camera through zoom and restores the guide on Escape", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/?view=1086,-42,3.5");
  const options = page.getByRole("button", { name: "Optionen" });
  await options.click();
  await page.getByRole("button", { name: "Vollbild", exact: true }).press("Enter");
  await expect(page.getByRole("complementary")).toBeHidden();
  await expectSameView(page, { x: 1086, y: -42, scale: Math.SQRT2 });
  await page.mouse.dblclick(720, 450);
  await expectSameView(page, { x: 1086, y: -42, scale: 2 });
  await expect(options).toBeHidden();
  await page.getByRole("button", { name: "Vollbild beenden" }).focus();
  await page.keyboard.press("Escape");
  await expect(page.locator(".map-canvas")).toBeFocused();
  await expect(options).toBeVisible();
  await expect(page.getByRole("complementary")).toBeVisible();
  await expectSameView(page, { x: 1086, y: -42, scale: 2 });
});

test("the small phone dialog fits and the attribution shortcut opens at the sources", async ({
  page,
}) => {
  await page.setViewportSize({ width: 320, height: 640 });
  await page.goto("/");
  await page.getByRole("button", { name: /Kartennachweise/ }).click();
  const dialog = page.getByRole("dialog");
  await expect(dialog.getByText("Luftbilder und Vermessungsdaten")).toBeInViewport({ ratio: 1 });
  await page.keyboard.press("Escape");
  await page.getByRole("button", { name: "Über die Karte" }).click();
  await expect(dialog.getByText("Luftbilder und Vermessungsdaten")).toBeHidden();
  await expect(dialog.getByRole("link", { name: /GitHub/ })).toBeInViewport({ ratio: 1 });
  await expect(dialog.getByRole("link", { name: /Zur Kißlegg-App/ })).toBeInViewport({ ratio: 1 });
  await expect(dialog.getByRole("button", { name: "Schließen", exact: true })).toBeInViewport({
    ratio: 1,
  });
});

test("keyboard focus skips controls covered by the mobile guide", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  const open = page.getByRole("button", { name: "Entdecken", exact: true });
  const close = page.getByRole("button", { name: "Entdecken schließen" });
  await open.click();
  await expect(close).toBeFocused();
  await page.keyboard.press("Shift+Tab");
  await expect(page.getByRole("button", { name: "Über die Karte" })).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(close).toBeFocused();
  await page.mouse.move(180, 192);
  await page.mouse.down();
  await page.mouse.move(265, 224, { steps: 8 });
  await page.mouse.up();
  await expect(page).toHaveURL(/view=/);
  await expect(close).toBeVisible();
  await close.click();
  await expect(open).toBeFocused();
  await expect(page.getByRole("button", { name: /Kartennachweise/ })).toBeVisible();
});
