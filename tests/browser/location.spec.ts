import { expect, test } from "@playwright/test";
import footprint from "../../src/data/footprint.json";
import { points } from "../../src/lib/places";

test("location is opt-in and aligns with surveyed buildings in town and in Bärenweiler", async ({
  page,
  context,
}) => {
  const requests: string[] = [];
  page.on("request", (r) => requests.push(r.url()));
  await context.grantPermissions(["geolocation"]);
  await page.goto("/#region");
  const button = page.getByRole("button", { name: "Mein Standort" });
  await expect(button).toBeEnabled();
  expect(requests.some((url) => url.includes("location-terrain"))).toBe(false);
  for (const [name, longitude, latitude] of [
    ["palace", 9.881945, 47.788673],
    ["cafe-heimat", 9.867241, 47.775249],
  ] as const) {
    await context.setGeolocation({ longitude, latitude, accuracy: 8 });
    await button.click();
    await expect(page.getByRole("status")).toHaveText("Dein ungefährer Standort ist markiert.");
    const dot = page.locator(".current-location");
    await expect(dot).toHaveCount(1);
    await expect(dot).toBeInViewport();
    const position = await dot.boundingBox();
    const art = await page.locator('img[src$="/map/region-overview.webp"]').boundingBox();
    if (!position || !art) throw Error("Location or regional overview is missing");
    const [west, north, east] = footprint.bounds;
    const scale = art.width / (east - west);
    const [x, y] = points[name];
    expect(
      Math.hypot(
        position.x + position.width / 2 - (art.x + (x - west) * scale),
        position.y + position.height / 2 - (art.y + (y - north) * scale),
      ),
    ).toBeLessThan(12);
  }
  expect(requests.filter((url) => url.includes("location-terrain.webp"))).toHaveLength(1);
  const scene = page.locator(".leaflet-tile-container").first();
  const before = await scene.getAttribute("style");
  await context.setGeolocation({ latitude: 48.7758, longitude: 9.1829 });
  await button.click();
  await expect(page.getByRole("status")).toHaveText("Dein Standort liegt außerhalb dieser Karte.");
  await expect(page.locator(".current-location")).toHaveCount(0);
  expect(await scene.getAttribute("style")).toBe(before);
  expect(requests.some((url) => url.includes("47.775249") || url.includes("48.7758"))).toBe(false);
});

test("denied location gives a short hint and leaves the map usable", async ({
  page,
  context,
  baseURL,
}) => {
  const session = await context.newCDPSession(page);
  await session.send("Browser.setPermission", {
    permission: { name: "geolocation" },
    setting: "denied",
    origin: baseURL,
  });
  await page.goto("/#region");
  const button = page.getByRole("button", { name: "Mein Standort" });
  await button.click();
  await expect(page.getByRole("status")).toHaveText("Standortzugriff wurde nicht erlaubt.");
  await expect(button).toBeEnabled();
  await expect(page.locator(".village-pin")).toHaveCount(4);
});
