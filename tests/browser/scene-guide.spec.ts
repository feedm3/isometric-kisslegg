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
      name: /Zu Fuß durchs Dorf|Autos an der Kreuzung|Verkehr in Zaisenhofen/,
    }),
  ).toHaveCount(0);
  for (const [title, hash, actor] of [
    ["Segelflug am Windenstart", "segelflug", ".sailplane"],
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
  const open = page.getByRole("button", { name: "Orte entdecken" });
  await open.click();
  await expect(page.getByRole("button", { name: "Szenen", exact: true })).toHaveAttribute(
    "aria-pressed",
    "true",
  );
  const row = page.getByRole("list", { name: "Szenen" }).getByRole("button", { name: /^Arverio / });
  await row.click();
  await expect(page.getByRole("button", { name: "Arverio folgen" })).toHaveAttribute(
    "aria-pressed",
    "true",
  );
  await expect(page.locator('.rural-coach[data-route="arverio"]:visible').first()).toBeInViewport();
  await expect(page.getByRole("complementary")).toBeHidden();
  await open.click();
  await expect(row).toHaveAttribute("aria-current", "location");
});
