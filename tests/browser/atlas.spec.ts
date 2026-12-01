import { expect, test } from "@playwright/test";
import catalog from "../../data/places.json";
import atlas from "../../src/data/atlas.json";

const mappedVillages = ["Oberriedgarten", "Bärenweiler", "Kißlegg", "Zaisenhofen"];

test("desktop atlas, place links, controls and attribution", async ({ page }, info) => {
  const failures: string[] = [];
  page.on("pageerror", (e) => failures.push(e.message));
  page.on("response", (r) => {
    if (r.status() >= 400) failures.push(r.url());
  });
  await page.goto("/");
  await expect(page.locator(".leaflet-tile-loaded").first()).toBeVisible();
  await expect(page.locator("canvas.vehicle").first()).toBeAttached();
  await page.screenshot({ path: info.outputPath("desktop.png") });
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
  await page.getByRole("button", { name: "Vergrößern", exact: true }).click();
  await page.getByRole("button", { name: "Verkleinern", exact: true }).click();
  await expect.poll(() => failures).toEqual([]);
});

test("mobile guide, reduced motion and keyboard access", async ({ page }, info) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await expect(page.locator("canvas.vehicle").first()).toBeAttached();
  await page.screenshot({ path: info.outputPath("mobile.png") });
  await page.getByRole("button", { name: "Über die Karte" }).click();
  const dialog = page.getByRole("dialog", { name: "Über die Karte" });
  const email = dialog.getByRole("link", { name: "fabian@dietenberger.me" });
  await expect(email).toBeInViewport({ ratio: 1 });
  expect(await dialog.evaluate((el) => el.scrollWidth <= el.clientWidth)).toBe(true);
  await page.screenshot({ path: info.outputPath("mobile-info.png") });
  const draft = new URL((await email.getAttribute("href")) ?? "");
  expect(draft.protocol).toBe("mailto:");
  expect(draft.pathname).toBe("fabian@dietenberger.me");
  expect(draft.searchParams.get("subject")).toContain("Ortsatlas Kißlegg");
  await page.keyboard.press("Escape");
  await expect(dialog).toBeHidden();
  await page.getByRole("button", { name: "Orte entdecken" }).click();
  await expect(page.getByRole("switch", { name: "Leben auf der Karte" })).not.toBeChecked();
  await page.getByRole("button", { name: "Altes Schloss Schloss am See" }).click();
  await expect(page.getByRole("heading", { name: "Altes Schloss" })).toBeVisible();
  await page.getByRole("button", { name: "Ortsverzeichnis schließen" }).click();
  const map = page.getByRole("region", { name: "Ortskarte, mit Pfeiltasten verschieben" });
  await map.focus();
  const pane = page.locator(".leaflet-map-pane");
  const before = await pane.getAttribute("style");
  await page.keyboard.press("ArrowRight");
  await expect.poll(() => pane.getAttribute("style")).not.toBe(before);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
});

test("the three moving approaches take turns and clear Herrenstraße in Chromium", async ({
  page,
}, info) => {
  const epoch = new Date("2026-01-01T10:00:00Z");
  await page.clock.install({ time: epoch });
  await page.clock.pauseAt(new Date(epoch.getTime() + 1000));
  // Open the junction witness at its native zoom so all three approaches stay in view.
  const routeRequest = page.waitForRequest("**/map/traffic.bin");
  await page.goto("/#ochsen");
  await expect(page.locator(".vehicle").first()).toBeAttached();
  // Read actual drawn positions and recover the lane pose from the published binary.
  // Let the camera commit its frame while simulation time is under test control.
  await page.clock.runFor(17);
  const trace = await page.evaluate(
    async ({ traffic, junction, routeUrl }) => {
      const routeData = new DataView(await (await fetch(routeUrl)).arrayBuffer());
      const routeIds = [0, 1, 2];
      const map = document.querySelector(".map-canvas")?.getBoundingClientRect();
      if (!map) throw Error("Map missing");
      return routeIds.map((id) => {
        const car = document
          .querySelector(`canvas.vehicle[data-route="${id}"]`)
          ?.getBoundingClientRect();
        if (!car) throw Error(`Missing lane ${id}`);
        const x = car.x + car.width / 2 - map.x - map.width / 2 + junction[0];
        const y = car.y + car.height / 2 - map.y - map.height / 2 + junction[1];
        const route = traffic.routes[id];
        let best = Infinity,
          pose = 0;
        for (let i = 0; i < route.length; i++) {
          const at = (route.offset + i) * 6;
          const d = Math.hypot(
            routeData.getInt16(at, true) - x,
            routeData.getInt16(at + 2, true) - y,
          );
          if (d < best) {
            best = d;
            pose = i;
          }
        }
        return { pose, error: best };
      });
    },
    { traffic: atlas.traffic, junction: atlas.points.ochsen, routeUrl: (await routeRequest).url() },
  );
  trace.forEach(({ pose, error }, i) => {
    expect(error).toBeLessThan(3);
    expect(pose).toBeLessThan(atlas.traffic.routes[i].entry);
  });
  const samples: number[][] = [];
  for (let tick = 0; tick < 64; tick++) {
    await page.clock.runFor(250);
    samples.push(
      await page.locator("canvas.vehicle").evaluateAll((nodes) =>
        ["0", "1", "2"].map((lane) => {
          const car = nodes.find((node) => node.getAttribute("data-route") === lane);
          if (!car) throw Error(`Missing lane ${lane}`);
          const r = car.getBoundingClientRect();
          return Math.round(r.x + r.y);
        }),
      ),
    );
    if (tick === 18) await page.screenshot({ path: info.outputPath("junction.png") });
  }
  for (const lane of [0, 1, 2]) {
    // All three cars move away after contending, including the side street.
    expect(Math.abs(samples[63][lane] - samples[0][lane])).toBeGreaterThan(35);
    expect(new Set(samples.slice(-12).map((row) => row[lane])).size).toBeGreaterThan(6);
  }
  await page.getByRole("switch", { name: "Leben auf der Karte" }).click();
  const stopped = await page.locator(".vehicle").first().getAttribute("style");
  await page.clock.runFor(2000);
  expect(await page.locator(".vehicle").first().getAttribute("style")).toBe(stopped);
});

for (const [asset, message, surviving, place] of [
  ["traffic.bin", "Die Autos konnten nicht geladen werden.", ".walker", "ochsen"],
  ["walkers.png", "Die Fußgänger konnten nicht geladen werden.", ".vehicle", "ochsen"],
  ["ducks.bin", "Die Enten im Schlosspark konnten nicht geladen werden.", ".party-guest", "park"],
]) {
  test(`street life and guide stay usable when ${asset} is unavailable`, async ({ page }) => {
    await page.route(`**/map/${asset}`, (route) =>
      route.fulfill({ status: 503, body: "Unavailable" }),
    );
    await page.goto(`/#${place}`);
    await expect(page.getByText(message)).toBeVisible();
    await expect(page.getByRole("switch", { name: "Leben auf der Karte" })).toBeEnabled();
    await expect(page.locator(`${surviving}:not([hidden])`).first()).toBeVisible();
    await expect(page.locator(".leaflet-tile-loaded").first()).toBeVisible();
    await page.getByRole("button", { name: "Kißlegg – zur Kartenübersicht" }).click();
    await page.getByRole("button", { name: "Altes Schloss Schloss am See" }).click();
    await expect(page.getByRole("heading", { name: "Altes Schloss" })).toBeVisible();
  });
}

test("food stays on its own layer and every local discovery opens on the map", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator(".atlas-pin")).toHaveCount(7);
  await page.getByRole("button", { name: "Einkehren", exact: true }).click();
  await expect(page.locator(".food-pin")).toHaveCount(23);
  await expect(page.locator(".atlas-label")).toHaveCount(0);
  await page.getByRole("button", { name: "Dolomiti Eiscafé Eisdiele" }).click();
  await expect(
    page.getByRole("link", { name: "Öffnungszeiten in der Kißlegg App" }),
  ).toHaveAttribute("href", "https://www.kisslegg.app/restaurants/dolomiti");
  await page.reload();
  await expect(page.getByRole("heading", { name: "Dolomiti Eiscafé" })).toBeVisible();
  await expect(page.locator(".food-pin")).toHaveCount(23);
  await page.getByRole("button", { name: "Kißlegg – zur Kartenübersicht" }).click();
  for (const name of ["Kino Weiland", "Mariensäule", "Schaupunkt am Zellersee"]) {
    const row = page.getByRole("button", { name: new RegExp(name) });
    await row.click();
    await expect(page.getByRole("heading", { name })).toBeVisible();
    await page.getByRole("button", { name: "Alle Orte" }).click();
    await expect(row).toBeFocused();
  }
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

test("traffic is visible after two fingers pan without changing the zoom", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  const session = await page.context().newCDPSession(page);
  await session.send("Emulation.setTouchEmulationEnabled", { enabled: true, maxTouchPoints: 2 });
  await page.goto("/#church");
  await expect(page.locator("canvas.vehicle").first()).toBeAttached();
  await page.getByRole("button", { name: "Ortsverzeichnis schließen" }).click();
  const points = (dy: number) => [
    { x: 110, y: 260 + dy, id: 1 },
    { x: 240, y: 260 + dy, id: 2 },
  ];
  await session.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: points(0) });
  for (const dy of [5, 15, 28, 40]) {
    await session.send("Input.dispatchTouchEvent", { type: "touchMove", touchPoints: points(dy) });
    await page.evaluate(() => new Promise(requestAnimationFrame));
  }
  await session.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });
  await expect(page.locator(".leaflet-traffic-pane")).toHaveCSS("visibility", "visible");
});

test("the overview connects the four mapped villages to their restaurants", async ({
  page,
}, info) => {
  const missing: string[] = [];
  page.on("response", (response) => {
    if (response.status() >= 400) missing.push(response.url());
  });
  await page.goto("/");
  for (const village of mappedVillages) {
    await page.getByRole("button", { name: "Ganze Region zeigen" }).click();
    await expect(page.locator(".village-pin")).toHaveCount(4);
    const pin = page.locator(`.village-pin[title="${village}"]`);
    await expect(pin).toBeInViewport();
    if (village === mappedVillages[0]) {
      await page.waitForLoadState("networkidle");
      await page.screenshot({ path: info.outputPath("region.png") });
    }
    await pin.click();
    await expect(page.getByLabel("Ort", { exact: true })).toHaveValue(village);
    const restaurants = catalog.filter((p) => p.group === "food" && p.village === village);
    const rows = page.locator("[data-place]");
    await expect(rows).toHaveCount(restaurants.length);
    for (const place of restaurants) {
      await page.locator(`[data-place="${place.id}"]`).click();
      await expect(page.getByRole("heading", { level: 1 })).toHaveText(place.name);
      await expect(page.locator(`.food-pin[title="${place.name}"]`)).toBeInViewport();
      await expect(
        page.getByRole("link", { name: "Öffnungszeiten in der Kißlegg App" }),
      ).toHaveAttribute("href", place.url);
      if (village !== "Kißlegg") {
        await expect(
          page.locator('.leaflet-tile-loaded img[src*="/map/region/3/"]').first(),
        ).toBeAttached();
      }
      if (village === "Oberriedgarten" || village === "Bärenweiler") {
        await page.waitForLoadState("networkidle");
        await page.screenshot({ path: info.outputPath(`${village}.png`) });
      }
      await page.getByRole("button", { name: "Alle Lokale" }).click();
    }
  }
  expect(missing).toEqual([]);
});

test("mobile regional overview keeps the outer villages reachable", async ({ page }, info) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByRole("button", { name: "Ganze Region zeigen" }).click();
  for (const name of mappedVillages) {
    await expect(page.locator(`.village-pin[title="${name}"]`)).toBeInViewport();
  }
  await page.waitForLoadState("networkidle");
  for (const width of [320, 390]) {
    await page.setViewportSize({ width, height: 844 });
    // Read the painted boxes after the responsive camera has settled.
    await expect
      .poll(() =>
        page.locator(".village-pin").evaluateAll((pins) => {
          const centres = pins.map((pin) => {
            const rect = pin.getBoundingClientRect();
            return [rect.x + rect.width / 2, rect.y + rect.height / 2];
          });
          return pins.every((pin, i) => {
            const box = pin.querySelector("span")?.getBoundingClientRect();
            if (!box?.width || box.left < 0 || box.right > innerWidth) return false;
            const distances = centres.map(([x, y]) =>
              Math.hypot(
                Math.max(box.left - x, x - box.right, 0),
                Math.max(box.top - y, y - box.bottom, 0),
              ),
            );
            return distances[i] <= 9 && distances.every((d, j) => j === i || d >= distances[i] + 4);
          });
        }),
      )
      .toBe(true);
  }
  await page.screenshot({ path: info.outputPath("mobile-region.png") });
  await page.locator('.village-pin[title="Oberriedgarten"]').focus();
  await page.keyboard.press("Space");
  await expect(page.locator(".map-canvas")).toBeFocused();
  await page.getByRole("button", { name: "Orte entdecken", exact: true }).click();
  await expect(page.getByLabel("Ort", { exact: true })).toHaveValue("Oberriedgarten");
});

test("the entire region still fits after a desktop window shrinks or a phone rotates", async ({
  page,
}) => {
  const fetched: string[] = [];
  page.on("request", (r) => fetched.push(r.url()));
  await page.goto("/#region");
  await expect(page.locator(".village-pin")).toHaveCount(4);
  expect(
    fetched.some(
      (url) =>
        /\/(?:traffic\.bin|cars\.png|walkers\.(bin|png))$/.test(url) ||
        url.endsWith("/overview.webp") ||
        /\/map\/[123]\//.test(url),
    ),
  ).toBe(false);
  for (const [width, height] of [
    [1440, 900],
    [390, 844],
    [844, 390],
    [320, 620],
  ]) {
    await page.setViewportSize({ width, height });
    await page.getByRole("button", { name: "Ganze Region zeigen" }).click();
    for (const name of mappedVillages) {
      await expect(page.locator(`.village-pin[title="${name}"]`)).toBeInViewport();
    }
  }
});
