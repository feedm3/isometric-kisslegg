import { readFile } from "node:fs/promises";
import { expect, test } from "@playwright/test";
import { version } from "../../package.json";
import atlas from "../../src/data/atlas.json";

test("scene ideas round-trip through the editor, native map coordinates and JSON", async ({
  page,
}) => {
  const [x, y] = atlas.points.palace;
  await page.goto(`/?editMode=true&view=${x},${y},4`);
  await expect(page.locator("header")).toContainText(`Version ${version}`);
  const download = page.getByRole("button", { name: /Alle exportieren/ });
  await expect(download).toBeDisabled();
  const map = page.locator(".map-canvas");
  const description = page.getByRole("textbox", { name: "Was passiert hier?" });
  const visibility = page.getByRole("checkbox", { name: "In der Seitenleiste zeigen" });
  const save = page.getByRole("button", { name: "Speichern", exact: true });
  const palace = page.locator('.atlas-pin[title="Neues Schloss"]');
  await expect(palace).toBeVisible();
  const center = await palace.evaluate((marker) => {
    const rect = marker.getBoundingClientRect();
    return { x: rect.x + rect.width / 2, y: rect.y + rect.height / 2 };
  });
  // A landmark underneath the cursor must not hijack the editor.
  await page.mouse.click(center.x, center.y);
  await expect(description).toBeFocused();
  await description.fill("   ");
  await expect(save).toBeDisabled();
  await description.fill("Eine Führung im Schlosshof");
  await expect(visibility).toBeChecked();
  await save.click();
  await expect(page.locator(".idea-pin")).toHaveCount(1);

  await page.mouse.click(center.x - 100, center.y + 85);
  await description.fill("Eichhörnchen\nversteckt eine Nuss");
  await visibility.uncheck();
  await page.mouse.click(center.x + 120, center.y - 80);
  await expect(visibility).not.toBeChecked();
  await save.click();
  await page.reload();
  await expect(page.locator(".idea-pin")).toHaveCount(2);
  await page.getByTitle("Szenenidee 1").click();
  await expect(description).toHaveValue("Eine Führung im Schlosshof");
  await description.fill("Eine Schlossführung");
  await save.click();
  await expect(download).toContainText("(2)");
  const pending = page.waitForEvent("download");
  await download.click();
  const file = await pending;
  expect(file.suggestedFilename()).toBe("kisslegg-szenenideen.json");
  const { scenes } = JSON.parse(await readFile(await file.path(), "utf8"));
  expect(scenes).toHaveLength(2);
  expect(scenes[0]).toMatchObject({
    description: "Eine Schlossführung",
    showInSidebar: true,
  });
  expect(scenes[1]).toMatchObject({
    description: "Eichhörnchen\nversteckt eine Nuss",
    showInSidebar: false,
  });
  // At zoom 4 one screen pixel spans half a native pixel. The pane can
  // have a fractional CSS width, while browser mouse events round positions.
  const [first, second] = scenes.map((scene: { point: number[] }) => scene.point);
  expect(Math.hypot(first[0] - x, first[1] - y)).toBeLessThan(0.5);
  expect(Math.hypot(second[0] - x - 60, second[1] - y + 40)).toBeLessThan(0.5);
  await page.goto(scenes[1].link);
  await expect(page.getByRole("list", { name: "Szenen", exact: true })).toBeVisible();
  await expect(page.locator(".idea-pin")).toHaveCount(0);
  await expect(palace).toBeVisible();
  const offset = await palace.evaluate((marker) => {
    const rect = marker.getBoundingClientRect();
    const pane = marker.closest(".map-canvas")?.getBoundingClientRect();
    if (!pane) throw Error("Map missing");
    return [
      rect.x + rect.width / 2 - pane.x - pane.width / 2,
      rect.y + rect.height / 2 - pane.y - pane.height / 2,
    ];
  });
  expect(Math.hypot(offset[0] + 120, offset[1] - 80)).toBeLessThan(2);
  await map.click({ position: { x: 120, y: 120 } });
  await expect(description).toHaveCount(0);
});

test("touch editing keeps the map available and supports cancel and delete", async ({
  browser,
}) => {
  const page = await browser.newPage({
    viewport: { width: 375, height: 740 },
    hasTouch: true,
    isMobile: true,
  });
  try {
    await page.goto("/?editMode=true&view=1086,-42,5");
    const list = page.getByRole("button", { name: "Ideen", exact: true });
    await expect(list).toBeVisible();
    await page.locator(".map-canvas").tap({ position: { x: 185, y: 454 } });
    const text = page.getByRole("textbox");
    await text.fill("Reh am Waldrand");
    await page.getByRole("button", { name: "Speichern", exact: true }).tap();
    await expect(list).toBeVisible();
    await expect(page.locator(".idea-pin")).toBeInViewport();
    await list.tap();
    await page.getByRole("button", { name: /Reh am Waldrand/ }).tap();
    await text.fill("Änderung verwerfen");
    await page.getByRole("button", { name: "Abbrechen" }).tap();
    await list.tap();
    await page.getByRole("button", { name: /Reh am Waldrand/ }).tap();
    page.once("dialog", (dialog) => dialog.accept());
    await page.getByRole("button", { name: "Idee löschen" }).tap();
    await page.reload();
    await list.tap();
    await expect(page.getByRole("button", { name: /Alle exportieren/ })).toBeDisabled();
    await expect(page.locator(".idea-pin")).toHaveCount(0);
  } finally {
    await page.close();
  }
});

test("dragging does not create an idea and keyboard placement works without storage", async ({
  page,
}) => {
  await page.addInitScript(() => {
    Object.defineProperty(window, "localStorage", {
      get() {
        throw new DOMException("Storage blocked", "SecurityError");
      },
    });
  });
  await page.goto("/?editMode=true");
  await expect(page.getByRole("alert").filter({ hasText: "Browserspeicher" })).toBeVisible();
  await page.mouse.move(350, 370);
  await page.mouse.down();
  await page.mouse.move(470, 450, { steps: 12 });
  await page.mouse.up();
  await expect(page).toHaveURL(/view=/);
  await expect(page.getByRole("textbox")).toHaveCount(0);
  await page.locator(".map-canvas").press("Enter");
  await page.getByRole("textbox").fill("Die Enten watscheln zum Teich.");
  await page.getByRole("button", { name: "Speichern", exact: true }).click();
  const pending = page.waitForEvent("download");
  await page.getByRole("button", { name: /Alle exportieren/ }).click();
  const data = JSON.parse(await readFile(await (await pending).path(), "utf8"));
  expect(data.scenes[0].description).toBe("Die Enten watscheln zum Teich.");
});
