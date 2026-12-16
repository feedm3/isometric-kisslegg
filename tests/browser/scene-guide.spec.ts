import { expect, test } from "@playwright/test";
import { paintedFrame, sceneShots, shotTime } from "../../scripts/scene-shots.mjs";
import { mapActivities } from "../../src/lib/map-activities";
import { sceneBounds } from "../../src/lib/scene-bounds";
import { formerGuideEntries } from "../former-guide-entries";

const listed = mapActivities(sceneBounds).filter(({ ambient }) => !ambient);

for (const { id, title } of listed) {
  test(`#${id} opens on a painted actor and selects its guide row`, async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.clock.setFixedTime(shotTime);
    await page.goto(`/#${id}`);
    const scenes = page.getByRole("list", { name: "Szenen" });
    const row = scenes.getByRole("button").filter({ has: page.getByText(title, { exact: true }) });
    await expect(row).toHaveAttribute("aria-current", "location");
    await page.waitForFunction(paintedFrame, sceneShots[id]);
  });
}

for (const [id, title] of Object.entries(formerGuideEntries)) {
  test(`#${id} still opens on the map without a guide row`, async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.clock.setFixedTime(shotTime);
    await page.goto(`/#${id}`);
    await page.waitForFunction(paintedFrame, sceneShots[id]);
    await expect(page.locator(".discovery-caption strong")).toHaveText(title);
    await expect(page.getByRole("list", { name: "Szenen" }).getByText(title)).toHaveCount(0);
  });
}

test("scene rows frame their activity and keep the guide ready for the next pick", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(shotTime);
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Szenen", exact: true })).toBeVisible();
  const guide = page.getByRole("complementary");
  await expect(guide.getByRole("button", { name: /^(Szenen|Orte)$/ })).toHaveCount(0);
  await expect(guide.getByText("Altes Schloss", { exact: true })).toBeHidden();
  const scenes = page.getByRole("list", { name: "Szenen" });
  await expect(
    scenes.getByRole("button", {
      name: /Zu Fuß durchs Dorf|Autos an der Kreuzung|Verkehr in Zaisenhofen|Einkauf|Besorgung/,
    }),
  ).toHaveCount(0);
  await expect(
    guide.getByText("Schau beim Heranzoomen auch in die Gärten, auf die Wiesen und ans Wasser."),
  ).toBeVisible();
  await expect(scenes.getByText("Pizza-Tour", { exact: true })).toBeVisible();
  await expect(
    scenes.getByRole("list", { name: "Segelflug Wallmusried" }).getByRole("button"),
  ).toHaveCount(4);
  await expect(
    scenes.getByRole("list", { name: "Bahnhof Kißlegg" }).getByRole("button"),
  ).toHaveCount(3);
  await expect(scenes.getByRole("button")).toHaveCount(listed.length);
  // Per-scene tests above already cover painting. Switch between two different
  // renderers here to exercise row selection and guide continuity.
  for (const id of ["parkfest", "pizza-express"]) {
    const entry = listed.find((scene) => scene.id === id);
    if (!entry) throw Error(`Missing guide witness #${id}`);
    const { title } = entry;
    const row = scenes.getByRole("button").filter({ has: page.getByText(title, { exact: true }) });
    await row.scrollIntoViewIfNeeded();
    await expect
      .poll(() => row.locator("img").evaluate((img: HTMLImageElement) => img.naturalWidth))
      .toBeGreaterThan(0);
    await row.click();
    await expect(page).toHaveURL(`/#${id}`);
    await expect(row).toHaveAttribute("aria-current", "location");
    await page.waitForFunction(paintedFrame, sceneShots[id]);
  }
  await page.getByRole("button", { name: "Optionen" }).click();
  await expect(page.getByRole("switch", { name: "Leben auf der Karte" })).not.toBeChecked();
  await page.reload();
  await expect(scenes.locator('[aria-current="location"] strong')).toHaveText("Pizza-Tour");
});

test("choosing a scene on a phone reveals the map and preserves the scene list", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.clock.setFixedTime(new Date("2026-01-01T10:01:20Z"));
  await page.goto("/");
  const open = page.getByRole("button", { name: "Entdecken", exact: true });
  await open.click();
  await expect(page.getByRole("heading", { name: "Szenen", exact: true })).toBeVisible();
  const row = page.getByRole("list", { name: "Szenen" }).getByRole("button", { name: /^Arverio / });
  await row.click();
  await expect(page.locator('.rural-coach[data-route="arverio"]:visible').first()).toBeInViewport();
  await expect(page.getByRole("complementary")).toBeHidden();
  await open.click();
  await expect(row).toHaveAttribute("aria-pressed", "true");
  await expect(row).toHaveAttribute("aria-current", "location");
});

test("dragging away from Parkfest keeps the map free of place pins at the same zoom", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/#parkfest");
  const scene = page.getByRole("button", { name: /Parkfest mit Livemusik.*Zum Ort/ });
  await expect(scene).toHaveAttribute("aria-current", "location");
  const overview = page.locator('img[src$="/map/region-overview.webp"]');
  const scale = (await overview.boundingBox())?.width;
  await page.mouse.move(260, 360);
  await page.mouse.down();
  await page.mouse.move(340, 385, { steps: 8 });
  await page.mouse.up();
  await expect(scene).not.toHaveAttribute("aria-current", "location");
  await expect(page.locator(".map-canvas")).not.toContainText("Neues Schloss");
  await page.getByRole("button", { name: "Optionen" }).click();
  await expect(page.getByRole("switch", { name: "Ortsnamen" })).toBeChecked();
  await expect(page.getByRole("switch", { name: "Sehenswürdigkeiten" })).toHaveCount(0);
  await expect(page).toHaveURL(/\?view=[^#]+$/);
  expect((await overview.boundingBox())?.width).toBe(scale);
});

test("the options panel opens above the map controls on a narrow phone", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 640 });
  await page.goto("/");
  const options = page.getByRole("button", { name: "Optionen" });
  const discover = page.getByRole("button", { name: "Entdecken", exact: true });
  const locate = page.getByRole("button", { name: "Mein Standort" });
  await expect(locate).toBeHidden();
  await expect(page.getByRole("button", { name: "Über die Karte" })).toBeInViewport({ ratio: 1 });
  const zoomBox = await page
    .getByRole("button", { name: "Verkleinern", exact: true })
    .boundingBox();
  const discoverBox = await discover.boundingBox();
  const optionsBox = await options.boundingBox();
  if (!zoomBox || !discoverBox || !optionsBox) throw Error("Missing map controls");
  expect(zoomBox.x + zoomBox.width).toBeLessThan(discoverBox.x);
  await options.click();
  const panel = page.getByRole("region", { name: "Optionen" });
  await expect(locate).toBeEnabled();
  await expect(panel.getByRole("switch")).toHaveCount(2);
  const panelBox = await panel.boundingBox();
  if (!panelBox) throw Error("Missing options panel");
  expect(panelBox.y + panelBox.height).toBeLessThanOrEqual(optionsBox.y);
  await page.keyboard.press("Escape");
  await discover.click();
  await expect(page.getByRole("heading", { name: "Szenen", exact: true })).toBeVisible();
});

test("the guide fetches distant previews only when approaching their rows", async ({ page }) => {
  const requests = new Set<string>();
  page.on("request", (req) => {
    if (req.url().includes("/map/guide/")) requests.add(req.url().split("/map/guide/")[1]);
  });
  await page.goto("/");
  const list = page.getByRole("list", { name: "Szenen" });
  await expect.poll(() => requests.size).toBeGreaterThan(0);
  await page.waitForLoadState("networkidle");
  expect(requests.size).toBeLessThan(listed.length * 0.7);
  expect([...requests].some((file) => file.startsWith("torflore-"))).toBe(false);
  await list.getByRole("button", { name: /Ein Maulwurf fährt mit/ }).scrollIntoViewIfNeeded();
  await expect.poll(() => [...requests].some((file) => file.startsWith("torflore-"))).toBe(true);
});
