import { expect, test } from "@playwright/test";

test("scene rows frame their activity and keep the guide ready for the next pick", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await expect(page.getByRole("button", { name: "Szenen", exact: true })).toHaveAttribute(
    "aria-pressed",
    "true",
  );
  const scenes = page.getByRole("list", { name: "Szenen" });
  await expect(
    scenes.getByRole("button", {
      name: /Zu Fuß durchs Dorf|Autos an der Kreuzung|Verkehr in Zaisenhofen|Einkauf|Besorgung/,
    }),
  ).toHaveCount(0);
  await expect(
    page.getByText("Mit etwas Glück entdeckst du beim Erkunden noch weitere kleine Szenen."),
  ).toBeVisible();
  await expect(scenes.getByText("Pizza Tour", { exact: true })).toBeVisible();
  await expect(scenes.getByText("Badetag", { exact: true })).toBeVisible();
  await expect(scenes.getByRole("button", { name: /Windenstart/ })).toHaveCount(0);
  await expect(
    scenes.getByRole("list", { name: "Segelflug Wallmusried" }).getByRole("button"),
  ).toHaveCount(3);
  await expect(
    scenes.getByRole("list", { name: "Bahnhof Kißlegg" }).getByRole("button"),
  ).toHaveCount(3);
  for (const [title, hash, actor] of [
    ["Betonwerk Rinninger", "betonwerk", ".works-actor"],
    ["Parkfest mit Livemusik", "parkfest", ".party-guest"],
    ["ICE", "ice", '.train-car[data-route="ice"]'],
    ["Arverio", "arverio", '.rural-coach[data-route="arverio"]'],
    ["bodo-Regionalzug", "bodo", '.train-car[data-route="bodo"], .rural-coach[data-route="bodo"]'],
    ["Enten auf dem Teich", "schlosspark-enten", ".pond-duck"],
    ["Große Pause", "grundschule", ".schoolyard-person"],
    ["Radfahrstunde", "fahrradschule", ".cycling-lesson"],
    ["Runden im Bikepark", "bikepark-runden", ".bike-rider"],
  ]) {
    const row = scenes.getByRole("button", { name: new RegExp(title) });
    await expect
      .poll(() => row.locator("img").evaluate((img: HTMLImageElement) => img.naturalWidth))
      .toBeGreaterThan(0);
    await row.click();
    await expect(page).toHaveURL(new RegExp(`#${hash}$`));
    await expect(row).toHaveAttribute("aria-current", "location");
    await expect
      .poll(() =>
        page.locator(actor).evaluateAll((actors) => {
          const map = document.querySelector(".map-canvas")?.getBoundingClientRect();
          return (
            map &&
            actors.some((node) => {
              const r = node.getBoundingClientRect();
              return (
                r.width > 0 &&
                r.height > 0 &&
                r.right > map.left &&
                r.left < map.right &&
                r.bottom > map.top &&
                r.top < map.bottom &&
                getComputedStyle(node).visibility === "visible" &&
                Number(getComputedStyle(node).opacity) > 0 &&
                node instanceof HTMLCanvasElement &&
                node
                  .getContext("2d")
                  ?.getImageData(0, 0, node.width, node.height)
                  .data.some((value, i) => i % 4 === 3 && value > 0)
              );
            })
          );
        }),
      )
      .toBe(true);
  }
  await page.getByRole("button", { name: "Ebenen" }).click();
  await expect(page.getByRole("switch", { name: "Leben auf der Karte" })).not.toBeChecked();
  await page.reload();
  await expect(scenes.getByRole("button", { name: /Runden im Bikepark/ })).toHaveAttribute(
    "aria-current",
    "location",
  );
  await page.getByRole("button", { name: "Orte", exact: true }).click();
  await expect(
    page
      .getByRole("complementary")
      .getByRole("button", { name: /Friedhof St. Anna|Kino Weiland|Mariensäule|Bikepark/ }),
  ).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Altes Schloss Schloss am See" })).toBeVisible();
});

test("choosing a scene on a phone reveals the map and preserves the scene list", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  const open = page.getByRole("button", { name: "Entdecken", exact: true });
  await open.click();
  await expect(page.getByRole("button", { name: "Szenen", exact: true })).toHaveAttribute(
    "aria-pressed",
    "true",
  );
  const row = page.getByRole("list", { name: "Szenen" }).getByRole("button", { name: /^Arverio / });
  await row.click();
  await expect(page.locator('.rural-coach[data-route="arverio"]:visible').first()).toBeInViewport();
  await expect(page.getByRole("complementary")).toBeHidden();
  await open.click();
  await expect(row).toHaveAttribute("aria-pressed", "true");
  await expect(row).toHaveAttribute("aria-current", "location");
});

test("dragging away from Parkfest restores the guide and landmarks at the same zoom", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/#parkfest");
  const scene = page.getByRole("button", { name: /Parkfest mit Livemusik.*Zum Ort/ });
  await expect(scene).toHaveAttribute("aria-current", "location");
  await expect(page.locator(".atlas-pin")).toHaveCount(0);
  const overview = page.locator('img[src$="/map/region-overview.webp"]');
  const scale = (await overview.boundingBox())?.width;
  await page.mouse.move(260, 360);
  await page.mouse.down();
  await page.mouse.move(340, 385, { steps: 8 });
  await page.mouse.up();
  await expect(scene).not.toHaveAttribute("aria-current", "location");
  await expect(page.locator(".atlas-pin").first()).toBeAttached();
  await page.getByRole("button", { name: "Ebenen" }).click();
  await expect(page.getByRole("switch", { name: "Ortsnamen" })).toBeChecked();
  await expect(page.getByRole("switch", { name: "Sehenswürdigkeiten" })).toBeChecked();
  await expect(page).toHaveURL(/\?view=[^#]+$/);
  expect((await overview.boundingBox())?.width).toBe(scale);
});

test("the layers panel opens above the map controls on a narrow phone", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 640 });
  await page.goto("/");
  const layers = page.getByRole("button", { name: "Ebenen" });
  const discover = page.getByRole("button", { name: "Entdecken", exact: true });
  const locate = page.getByRole("button", { name: "Mein Standort" });
  await expect(locate).toBeEnabled();
  const locationBox = await locate.boundingBox();
  const discoverBox = await discover.boundingBox();
  const layersBox = await layers.boundingBox();
  if (!locationBox || !discoverBox || !layersBox) throw Error("Missing map controls");
  expect(locationBox.x + locationBox.width).toBeLessThan(discoverBox.x);
  await layers.click();
  const panel = page.getByRole("region", { name: "Ebenen" });
  await expect(panel.getByRole("switch")).toHaveCount(3);
  const panelBox = await panel.boundingBox();
  if (!panelBox) throw Error("Missing layers panel");
  expect(panelBox.y + panelBox.height).toBeLessThanOrEqual(layersBox.y);
  await page.keyboard.press("Escape");
  await discover.click();
  await expect(page.getByRole("heading", { name: "Entdecken", exact: true })).toBeVisible();
});
