import { readFile } from "node:fs/promises";
import { expect, test } from "@playwright/test";
import { version } from "../../package.json";
import atlas from "../../src/data/atlas.json";
import { readRoadAssets, witness } from "../road-assets";

test("scene ideas round-trip through the editor, native map coordinates and JSON", async ({
  page,
}) => {
  const [x, y] = atlas.points.palace;
  await page.goto(`/?editMode=true&view=${x},${y},4`);
  await expect(page.locator(".info-dialog .atlas-version")).toContainText(`Version ${version}`);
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
  await expect(download).toContainText("(1)");
  await expect(page.locator(".idea-pin")).toHaveCount(1);

  await page.mouse.click(center.x - 100, center.y + 85);
  await description.fill("Eichhörnchen\nversteckt eine Nuss");
  await visibility.uncheck();
  await page.mouse.click(center.x + 120, center.y - 80);
  await expect(visibility).not.toBeChecked();
  await save.click();
  await expect(download).toContainText("(2)");
  await page.reload();
  await expect(page.locator(".idea-pin")).toHaveCount(2);
  await page.getByTitle("Szenenidee 1").click();
  await expect(description).toHaveValue("Eine Führung im Schlosshof");
  await description.fill("Eine Schlossführung");
  await save.click();
  await expect(page.getByRole("button", { name: /Eine Schlossführung/ })).toBeVisible();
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
    await expect(list).toBeVisible();
    await expect(page.locator(".idea-pin")).toHaveCount(0);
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

test("exploring a live route does not move an unsaved idea, and placement releases the car", async ({
  page,
}) => {
  const car = witness(readRoadAssets(), (lane) => lane.name === "Wangener Straße", 8228, 5323);
  const time = new Date(Date.UTC(2026, 0, 1) + Math.round(car.phase * 1000));
  const view = `view=${car.x},${car.y},5`;

  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(time);
  await page.goto(`/?editMode=true&${view}`);
  const map = page.locator(".map-canvas");
  const carSprite = page.locator(`[data-vehicle="${car.id}"]`);
  await expect(carSprite).toBeInViewport();
  await map.click({ position: { x: 120, y: 178 } });
  const draft = page.getByRole("textbox");
  await draft.fill("Ein Hund wartet am Wegrand");
  const pin = page.locator(".idea-pin");
  const position = await pin.boundingBox();
  await page.getByRole("button", { name: "Erkunden", exact: true }).click();
  await page.waitForLoadState("networkidle");
  const extraPatches: string[] = [];
  page.on("request", (request) => {
    if (/\/road-life\/.*\.pack/.test(request.url())) extraPatches.push(request.url());
  });
  await carSprite.click();
  const ring = page.locator(".actor-highlight");
  await expect(ring).toBeAttached();
  const past = page.locator("path.route-past");
  const next = page.locator("path.route-future");
  await expect(past).toHaveAttribute("d", /L/);
  await expect(next).toHaveAttribute("d", /L/);
  expect(await next.getAttribute("d")).not.toBe(await past.getAttribute("d"));
  await expect(page.getByRole("button", { name: "Route anzeigen" })).toHaveAttribute(
    "aria-pressed",
    "true",
  );
  await page.getByRole("button", { name: "Route anzeigen" }).click();
  await expect(past).toHaveCount(0);
  await expect(next).toHaveCount(0);
  await expect(ring).toBeAttached();
  await page.getByRole("button", { name: "Route anzeigen" }).click();
  await expect(next).toHaveAttribute("d", /L/);
  expect(extraPatches.length).toBeGreaterThan(0);
  const slider = page.getByRole("slider", { name: "Zeit in der Schleife" });
  await slider.press("End");
  await expect(slider).toHaveValue("720");
  await expect(next).not.toHaveAttribute("d", /L/);
  const full = await past.evaluate((path) => (path as SVGPathElement).getTotalLength());
  expect(full).toBeGreaterThan(300);
  await slider.press("Home");
  await expect(past).not.toHaveAttribute("d", /L/);
  expect(await next.evaluate((path) => (path as SVGPathElement).getTotalLength())).toBeCloseTo(
    full,
  );
  await slider.fill("630");
  await expect(page.getByText("Außerhalb der Karte", { exact: true })).toBeVisible();
  await expect(ring).toHaveCount(0);
  await slider.fill("700");
  await expect(ring).toBeAttached();
  await slider.fill(String(Math.round(car.phase * 4) / 4));
  await page.getByRole("button", { name: "Folgen", exact: true }).click();
  await expect(carSprite).toBeInViewport();
  await expect(ring).toBeAttached();
  await page.getByRole("button", { name: "Ort setzen" }).click();
  await expect(draft).toHaveValue("Ein Hund wartet am Wegrand");
  await expect(pin).toHaveCount(1);
  const displacement = async () => {
    const current = await pin.boundingBox();
    if (!current || !position) throw Error("Missing draft marker");
    return Math.hypot(current.x - position.x, current.y - position.y);
  };
  // The follow camera can center on a fractional CSS pixel.
  expect(await displacement()).toBeLessThan(2);
  await expect(ring).toHaveCount(0);
  await expect(next).toHaveCount(0);
  await expect(page.locator(".drive-follow")).toHaveCount(0);
  await page.mouse.click(180, 236);
  await expect.poll(displacement).toBeGreaterThan(50);
});

test("ideas from two tabs survive overlapping drafts and export together", async ({
  page,
  context,
}) => {
  const other = await context.newPage();
  for (const [tab, description] of [
    [page, "Fischer am See"],
    [other, "Hund am Steg"],
  ] as const) {
    await tab.goto("/?editMode=true");
    await expect(tab.getByRole("heading", { name: "Szenenideen" })).toBeVisible();
    await tab.locator(".map-canvas").click({ position: { x: tab === page ? 300 : 425, y: 300 } });
    await tab.getByRole("textbox").fill(description);
  }
  await other.getByRole("checkbox").uncheck();
  await page.getByRole("button", { name: "Speichern", exact: true }).click();
  await expect(page.getByRole("button", { name: /Fischer am See/ })).toBeVisible();
  await other.getByRole("button", { name: "Speichern", exact: true }).click();
  await expect(other.getByRole("button", { name: /Hund am Steg/ })).toBeVisible();
  await other.reload();
  await expect(other.locator(".idea-pin")).toHaveCount(2);
  await expect(page.locator(".idea-pin")).toHaveCount(2);
  const pending = page.waitForEvent("download");
  await page.getByRole("button", { name: /Alle exportieren/ }).click();
  const data = JSON.parse(await readFile(await (await pending).path(), "utf8"));
  expect(data.scenes).toMatchObject([
    { description: "Fischer am See", showInSidebar: true },
    { description: "Hund am Steg", showInSidebar: false },
  ]);
});

test("a failed mobile save keeps the warning and export visible", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 760 });
  await page.addInitScript(() => {
    const setItem = Storage.prototype.setItem;
    Storage.prototype.setItem = function (key, value) {
      if (key.includes("scene-ideas")) throw new DOMException("Full", "QuotaExceededError");
      setItem.call(this, key, value);
    };
  });
  await page.goto("/?editMode=true");
  await expect(page.getByRole("button", { name: "Ideen", exact: true })).toBeVisible();
  await page.locator(".map-canvas").click({ position: { x: 150, y: 270 } });
  await page.getByRole("textbox").fill("Reh am Waldrand");
  await page.getByRole("button", { name: "Speichern", exact: true }).click();
  await expect(page.getByRole("alert").filter({ hasText: "Browserspeicher" })).toBeVisible();
  const pending = page.waitForEvent("download");
  await page.getByRole("button", { name: /Alle exportieren/ }).click();
  const data = JSON.parse(await readFile(await (await pending).path(), "utf8"));
  expect(data.scenes).toMatchObject([{ description: "Reh am Waldrand" }]);
});

test("a stale edit cannot replace another tab's revision", async ({ page, context }) => {
  await page.goto("/?editMode=true");
  await expect(page.getByRole("heading", { name: "Szenenideen" })).toBeVisible();
  await page.locator(".map-canvas").press("Enter");
  await page.getByRole("textbox").fill("Im Park");
  const save = page.getByRole("button", { name: "Speichern", exact: true });
  await save.click();
  await page.getByRole("button", { name: /Im Park/ }).click();
  await page.getByRole("textbox").fill("Im Park jonglieren zwei Kinder");
  const other = await context.newPage();
  await other.goto("/?editMode=true");
  await other.getByRole("button", { name: /Im Park/ }).click();
  await other.getByRole("textbox").fill("Im Park übt ein Chor");
  await other.getByRole("button", { name: "Speichern", exact: true }).click();
  await expect(other.getByRole("button", { name: /übt ein Chor/ })).toBeVisible();
  await save.click();
  await expect(page.getByRole("alert").filter({ hasText: "anderen Tab" })).toBeVisible();
  await expect(page.getByRole("textbox")).toHaveValue("Im Park jonglieren zwei Kinder");
  await page.getByRole("button", { name: "Als neue Idee speichern" }).click();
  await expect(other.getByRole("button", { name: /jonglieren/ })).toBeVisible();
  await other.reload();
  await expect(other.getByRole("button", { name: /übt ein Chor/ })).toBeVisible();
  await expect(other.getByRole("button", { name: /jonglieren/ })).toBeVisible();
});

test("the editor replays a shopping trip, including the walk, the stop and the return", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/?editMode=true#einkauf-im-viertel");
  const timeline = page.getByRole("region", { name: "Streckenverlauf" });
  const slider = timeline.getByRole("slider");
  await slider.fill("100");
  await expect(timeline).toContainText("Zu Fuß zum Laden");
  await slider.fill("180");
  await expect(timeline).toContainText("Einkauf in der Herrenstraße");
  await expect(timeline).toContainText("Halt 00:16");
  await expect(page.locator(".route-stop").first()).toBeAttached();
  await expect(page.locator(".route-arrow").first()).toBeAttached();
  await slider.fill("240");
  await expect(timeline).toContainText("Zurück zum Auto");
  await slider.fill("360");
  await expect(timeline).toContainText("Auf dem Heimweg");
  await slider.fill("500");
  await expect(timeline).toContainText("Wieder daheim");
  await timeline.getByRole("combobox").selectOption("12");
  await timeline.getByRole("button", { name: "Strecke abspielen" }).click();
  await expect.poll(async () => Number(await slider.inputValue())).toBeGreaterThan(505);
  await timeline.getByRole("button", { name: "Wiedergabe pausieren" }).click();
  await timeline.getByRole("button", { name: "Folgen", exact: true }).click();
  await timeline.getByRole("button", { name: "Gesamte Strecke" }).click();
  await expect(timeline.getByRole("button", { name: "Folgen", exact: true })).toHaveAttribute(
    "aria-pressed",
    "false",
  );
  await timeline.getByRole("button", { name: "Verfolgung beenden" }).click();
  await expect(timeline).toHaveCount(0);
  await expect(page.locator(".route-stop,.route-arrow,.actor-highlight")).toHaveCount(0);
});

test("a direct car selection keeps the parking position while its driver shops", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/?editMode=true#einkauf-im-viertel");
  const slider = page.getByRole("slider");
  await slider.fill("500");
  await page.getByRole("button", { name: "Folgen", exact: true }).click();
  const car = page.locator('canvas[data-route="einkauf-im-viertel"]');
  await car.click();
  await expect(page.getByRole("button", { name: "Folgen", exact: true })).toHaveAttribute(
    "aria-pressed",
    "false",
  );
  await expect(slider).toHaveValue("500");
  await slider.fill("100");
  const ring = page.locator(".actor-highlight");
  const parked = await ring.boundingBox();
  expect(parked).not.toBeNull();
  await slider.fill("180");
  await expect(page.locator(".route-heading")).toContainText("Einkauf in der Herrenstraße");
  await expect(page.locator(".route-heading")).toContainText("Halt 03:47");
  expect(await ring.boundingBox()).toEqual(parked);
});

test("a missing road pack never leaves a partial route and the selection can be retried", async ({
  page,
}) => {
  const car = witness(readRoadAssets(), (lane) => lane.name === "Wangener Straße", 8228, 5323);
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date(Date.UTC(2026, 0, 1) + Math.round(car.phase * 1000)));
  await page.goto(`/?editMode=true&view=${car.x},${car.y},5`);
  await page.getByRole("button", { name: "Erkunden", exact: true }).click();
  const sprite = page.locator(`[data-vehicle="${car.id}"]`);
  await expect(sprite).toBeInViewport();
  await page.waitForLoadState("networkidle");
  await page.route("**/road-life/*.pack", (route) => route.abort(), { times: 1 });
  await sprite.click();
  await expect(page.locator(".route-heading")).toContainText("Strecke konnte nicht geladen werden");
  await expect(page.locator(".route-past,.route-future")).toHaveCount(0);
  await sprite.click();
  await expect(page.locator(".route-future")).toHaveAttribute("d", /L/);
});
