import { expect, test } from "@playwright/test";
import atlas from "../../src/data/atlas.json";

test("desktop atlas, place links, controls and attribution", async ({ page }) => {
  const failures: string[] = [];
  page.on("pageerror", (e) => failures.push(e.message));
  page.on("response", (r) => {
    if (r.status() >= 400) failures.push(r.url());
  });
  await page.goto("/");
  await expect(page.locator(".leaflet-tile-loaded").first()).toBeVisible();
  await expect(page.locator("canvas.vehicle").first()).toBeAttached();
  await page.locator('.atlas-pin[title="Neues Schloss"]').click();
  await expect(page).toHaveURL(/#palace$/);
  await expect(page.getByRole("heading", { name: "Neues Schloss" })).toBeVisible();
  await page.reload();
  await expect(page.getByRole("heading", { name: "Neues Schloss" })).toBeVisible();
  await page.getByRole("button", { name: "Ebenen" }).click();
  await page.getByRole("switch", { name: "Ortsnamen" }).click();
  await expect(page.locator(".atlas-label").first()).toBeVisible();
  await page.getByRole("switch", { name: "Sehenswürdigkeiten" }).click();
  await expect(page.locator(".atlas-label")).toHaveCount(0);
  await page.getByRole("button", { name: "Über die Karte" }).click();
  await expect(page.getByRole("dialog")).toContainText("OpenStreetMap");
  const dialog = page.getByRole("dialog");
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

test("keyboard markers open a focused detail and return to the scenes", async ({ page }) => {
  const [x, y] = atlas.points.lakeside;
  await page.goto(`/?view=${x},${y},3.75`);
  await expect(
    page.locator(".atlas-label", { hasText: "Schaupunkt am Zellersee" }),
  ).toBeInViewport();
  const pin = page.locator('.atlas-pin[title="Schaupunkt am Zellersee"]');
  await pin.focus();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("heading", { name: "Schaupunkt am Zellersee" })).toBeFocused();
  await expect(page).toHaveURL(/#lakeside$/);
  await page.getByRole("button", { name: "Zu den Szenen" }).click();
  await expect(page.getByRole("heading", { name: "Szenen" })).toBeFocused();
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.getByRole("button", { name: "Ebenen" }).click();
  await expect(page.getByRole("switch", { name: "Leben auf der Karte" })).not.toBeChecked();
});

test("an unlisted story shows its map pin only while its link is selected", async ({ page }) => {
  await page.goto("/#column");
  const marker = page.locator('.atlas-pin[title="Mariensäule"]');
  await expect(marker).toBeInViewport();
  await page.getByRole("button", { name: "Zu den Szenen" }).click();
  await expect(marker).toHaveCount(0);
  await expect(page.getByRole("list", { name: "Szenen" })).toBeVisible();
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
