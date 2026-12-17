import { expect, test } from "@playwright/test";
import { painted } from "./neighbourhood-helpers";

test("the safari stays at the chosen stop across the clock seam and shares only the scene", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date(719_990));
  await page.setViewportSize({ width: 568, height: 320 });
  await page.goto("/#tiersafari");
  const start = page.getByRole("button", { name: "Tiersafari starten" });
  const safari = page.getByRole("region", { name: "Tiersafari" });
  await expect(safari.getByRole("heading")).toBeFocused();
  await expect(page).toHaveURL("/#schlossstoerche");
  const nest = page.locator('canvas[data-map-activity="schlossstoerche"]');
  await expect.poll(() => painted(nest)).toBe(true);
  await expect
    .poll(async () => {
      const question = await safari.boundingBox();
      const bird = await nest.boundingBox();
      return question && bird && bird.y >= question.y + question.height;
    })
    .toBe(true);
  const answer = safari.getByRole("button", { name: "Zwei" });
  await answer.click();
  await expect(safari).toContainText("Richtig!");
  await page.goto("/#tiersafari");
  await expect(answer).toBeVisible();
  await answer.click();
  const frame = () => nest.evaluate((canvas: HTMLCanvasElement) => canvas.toDataURL());
  const paused = await frame();
  await page.clock.setFixedTime(new Date(720_010));
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await page.clock.setFixedTime(new Date(721_500));
  await expect.poll(frame).not.toBe(paused);
  await expect(safari.getByRole("button", { name: "Weiter" })).toBeVisible();
  await expect(page).toHaveURL("/#schlossstoerche");

  await page.setViewportSize({ width: 1200, height: 800 });
  await page.reload();
  await expect.poll(() => painted(nest)).toBe(true);
  await expect(safari).toBeHidden();
  await start.click();
  await expect(safari).toBeVisible();
  await page.locator(".map-canvas").press("ArrowLeft");
  await expect(safari).toBeHidden();
  await start.click();
  await expect(safari).toBeVisible();
  await page.getByRole("button", { name: "Überrasch mich" }).click();
  await expect(safari).toBeHidden();
  await expect(page).not.toHaveURL("/#schlossstoerche");
});

test("the laptop question leaves the long necks visible when both animals face north", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1366, height: 650 });
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date(30_000));
  await page.goto("/#tiersafari");
  const safari = page.getByRole("region", { name: "Tiersafari" });
  for (const choice of ["Zwei", "Orange", "Seerosen", "Blätter"]) {
    await safari.getByRole("button", { name: choice }).click();
    await safari.getByRole("button", { name: "Weiter" }).click();
  }
  await expect(page).toHaveURL("/#wald-dinos");
  const giants = page.locator('canvas[data-route^="sauropod-"]');
  await expect(giants).toHaveCount(2);
  for (const animal of await giants.all()) {
    await expect.poll(() => painted(animal)).toBe(true);
    const box = await animal.boundingBox();
    const card = await safari.boundingBox();
    if (!box || !card) throw Error("Missing safari view");
    expect(box.y).toBeGreaterThan(card.y + card.height);
  }
});

test.describe("on a narrow phone", () => {
  test.use({ viewport: { width: 320, height: 640 }, hasTouch: true, isMobile: true });

  test("a missing scene and a new release still let the player leave the quiz", async ({
    page,
  }) => {
    await page.route("**/atlas-release.json", (route) =>
      route.fulfill({ json: { release: "027c9bc8-4097-4879-b3f3-76e39897c45b" } }),
    );
    await page.route("**/map/encounters/schlossstoerche/*", (route) =>
      route.fulfill({ status: 404, body: "" }),
    );
    await page.goto("/#tiersafari");
    await expect(page.getByText(/Schlossdach.*konnte nicht geladen werden/)).toBeVisible();
    await expect(page.getByRole("button", { name: "Karte neu laden" })).toBeVisible();
    await page.getByRole("button", { name: "Tiersafari beenden" }).tap();
    await expect(page.getByRole("region", { name: "Tiersafari" })).toBeHidden();
  });

  test("all five animals appear on a paused map and a wrong answer counts once", async ({
    page,
  }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.clock.setFixedTime(new Date(1500));
    await page.goto("/");
    await page.getByRole("button", { name: "Entdecken", exact: true }).tap();
    await page.getByRole("button", { name: "Tiersafari starten" }).tap();
    await expect(page.getByRole("complementary")).toBeHidden();
    const safari = page.getByRole("region", { name: "Tiersafari" });
    for (const [id, answer] of [
      ["schlossstoerche", "Drei"],
      ["skatepark", "Orange"],
      ["frosch-mit-vorsprung", "Seerosen"],
      ["zwei-biber-ein-ast", "Blätter"],
      ["wald-dinos", "Hals"],
    ]) {
      await expect(page).toHaveURL(`/#${id}`);
      const animals = page.locator(`canvas[data-map-activity="${id}"]`);
      await expect.poll(() => painted(animals)).toBe(true);
      await expect(safari).toBeInViewport({ ratio: 1 });
      await safari.getByRole("button", { name: answer }).tap();
      await safari.getByRole("button", { name: id === "wald-dinos" ? "Ergebnis" : "Weiter" }).tap();
    }
    await expect(safari).toContainText("4 von 5 richtig");
    await safari.getByRole("button", { name: "Nochmal spielen" }).tap();
    await expect(page).toHaveURL("/#schlossstoerche");
    await expect(safari.getByRole("button", { name: "Zwei" })).toBeEnabled();
    await safari.getByRole("button", { name: "Tiersafari beenden" }).tap();
    await expect(safari).toBeHidden();
  });
});
