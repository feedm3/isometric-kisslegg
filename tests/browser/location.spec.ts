import { expect, test } from "@playwright/test";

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
    ["Neues Schloss", 9.881945, 47.788673],
    ["Café Heimat", 9.867241, 47.775249],
  ] as const) {
    if (name === "Café Heimat")
      await page.getByRole("button", { name: "Einkehren", exact: true }).click();
    await context.setGeolocation({ longitude, latitude, accuracy: 8 });
    await button.click();
    await expect(page.getByRole("status")).toHaveText("Dein ungefährer Standort ist markiert.");
    const dot = page.locator(".current-location");
    await expect(dot).toHaveCount(1);
    await expect(dot).toBeInViewport();
    const position = await dot.boundingBox();
    const venue = await page.locator(`.atlas-pin[title="${name}"]`).boundingBox();
    if (!position || !venue) throw Error("Location or reference marker is missing");
    expect(
      Math.hypot(
        position.x + position.width / 2 - venue.x - venue.width / 2,
        position.y + position.height / 2 - venue.y - venue.height / 2,
      ),
    ).toBeLessThan(12);
  }
  expect(requests.filter((url) => url.includes("location-terrain.png"))).toHaveLength(1);
  const scene = page.locator(".leaflet-tile-container").first();
  const before = await scene.getAttribute("style");
  await context.setGeolocation({ latitude: 48.7758, longitude: 9.1829 });
  await button.click();
  await expect(page.getByRole("status")).toHaveText("Dein Standort liegt außerhalb dieser Karte.");
  await expect(page.locator(".current-location")).toHaveCount(0);
  expect(await scene.getAttribute("style")).toBe(before);
  expect(requests.some((url) => url.includes("47.775249") || url.includes("48.7758"))).toBe(false);
});

test("Oberreute in the cloudy corner of the atlas is outside the illustrated area", async ({
  page,
  context,
}) => {
  await context.grantPermissions(["geolocation"]);
  await context.setGeolocation({ longitude: 9.8661421, latitude: 47.8198495 });
  await page.goto("/#region");
  await page.getByRole("button", { name: "Mein Standort" }).click();
  await expect(page.getByRole("status")).toHaveText("Dein Standort liegt außerhalb dieser Karte.");
  await expect(page.locator(".village-pin")).toHaveCount(4);
  await expect(page).toHaveURL(/#region$/);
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
