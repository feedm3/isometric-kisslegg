import { expect, test } from "@playwright/test";

test("desktop atlas, place links, controls and attribution", async ({ page }) => {
  const failures: string[] = [];
  page.on("pageerror", (e) => failures.push(e.message));
  page.on("response", (r) => {
    if (r.status() >= 400) failures.push(r.url());
  });
  await page.goto("/");
  await expect(page.locator(".leaflet-tile-loaded").first()).toBeVisible();
  await expect(page.locator("canvas.vehicle").first()).toBeAttached();
  await page.getByRole("button", { name: "Neues Schloss Barockschloss" }).click();
  await expect(page).toHaveURL(/#palace$/);
  await expect(page.getByRole("heading", { name: "Neues Schloss" })).toBeVisible();
  await page.reload();
  await expect(page.getByRole("heading", { name: "Neues Schloss" })).toBeVisible();
  await page.getByRole("switch", { name: "Ortsnamen" }).click();
  await expect(page.locator(".atlas-label").first()).toBeVisible();
  await page.getByRole("switch", { name: "Sehenswürdigkeiten & Lokale" }).click();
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
  await expect(page.getByRole("heading", { name: "Orte entdecken" })).toBeVisible();
  expect(failures).toEqual([]);
});

test("keyboard markers open a focused detail and return to the guide entry", async ({ page }) => {
  await page.goto("/");
  const pin = page.locator('.atlas-pin[title="Altes Schloss"]');
  await pin.focus();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("heading", { name: "Altes Schloss" })).toBeFocused();
  await page.getByRole("button", { name: "Alle Orte" }).click();
  await expect(page.getByRole("button", { name: "Altes Schloss Schloss am See" })).toBeFocused();
  await page.emulateMedia({ reducedMotion: "reduce" });
  await expect(page.getByRole("switch", { name: "Leben auf der Karte" })).not.toBeChecked();
});

test("the regional overview opens the selected village and its restaurant", async ({ page }) => {
  await page.goto("/#region");
  const village = page.locator('.village-pin[title="Bärenweiler"]');
  await expect(village).toBeInViewport();
  await village.click();
  await expect(page.getByLabel("Ort", { exact: true })).toHaveValue("Bärenweiler");
  await page
    .getByRole("complementary")
    .getByRole("button", { name: /Café Heimat/ })
    .click();
  await expect(page.getByRole("heading", { name: "Café Heimat" })).toBeVisible();
  await expect(
    page.getByRole("link", { name: "Öffnungszeiten in der Kißlegg App" }),
  ).toHaveAttribute("href", "https://www.kisslegg.app/restaurants/cafe-heimat");
  await expect(page.locator('.food-pin[title="Café Heimat"]')).toBeInViewport();
});
