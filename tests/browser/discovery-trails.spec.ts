import { expect, type Page, test } from "@playwright/test";
import { paintedFrame, sceneShots } from "../../scripts/scene-shots.mjs";
import { expectSameView, renderedView } from "./map-view";

async function start(page: Page) {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date("2026-01-01T10:00:00Z"));
  await page.goto("/");
  await expect(page.getByRole("button", { name: "Überrasch mich" })).toBeEnabled();
}

test("all four walks visit painted scenes at the visitor's pace and work by keyboard", async ({
  page,
}) => {
  const external = new Set<string>();
  page.on("request", (r) => {
    if (r.url().startsWith("http") && !r.url().startsWith("http://127.0.0.1:"))
      external.add(r.url());
  });
  await start(page);
  await page.getByRole("button", { name: "Streifzüge", exact: true }).press("Enter");
  const picker = page.getByRole("dialog", { name: "Streifzüge" });
  const card = page.locator(".trail-card");
  for (const [name, stops] of [
    [
      "Drei Seen",
      [
        "platsch-am-obersee",
        "knapp-am-haken-vorbei",
        "silberschwarm",
        "frosch-mit-vorsprung",
        "seegespenst",
      ],
    ],
    [
      "Rund ums Schloss",
      ["schlossstoerche", "apfel-im-hut", "eisnase", "baerenexpress", "parkfest"],
    ],
    ["Über die Weiden", ["hatschi", "strohhutdieb", "bienenbart", "rasenmaeher"]],
    ["Wie im Märchen", ["flugschwein", "dackelflug", "froschkoenig", "wald-dinos"]],
  ] as const) {
    await picker.getByRole("button", { name: new RegExp(`^${name}`) }).press("Enter");
    await expect(picker).toBeHidden();
    for (const [i, id] of stops.entries()) {
      await expect(page).toHaveURL(`/#${id}`);
      await expect(card).toContainText(`${i + 1} von ${stops.length}`);
      await page.waitForFunction(paintedFrame, sceneShots[id]);
      const go = card.getByRole("button", {
        name: i === stops.length - 1 ? "Alle Streifzüge" : "Nächste Station",
      });
      await expect(go).toBeFocused();
      await page.keyboard.press("ArrowRight");
    }
    await expect(picker).toBeVisible();
  }
  await page.keyboard.press("Escape");
  await expect(picker).toBeHidden();
  await expect(page.locator(".scene-errors")).toBeEmpty();
  expect([...external]).toEqual([]);
});

test("a detour keeps the current stop, the menu resumes, and shared links stay ordinary", async ({
  page,
}) => {
  await start(page);
  await page.getByRole("button", { name: "Streifzüge" }).click();
  const picker = page.getByRole("dialog", { name: "Streifzüge" });
  const card = page.locator(".trail-card");
  const water = picker.getByRole("button", { name: /^Drei Seen/ });
  await water.click();
  const next = card.getByRole("button", { name: "Nächste Station" });
  await next.click();
  await expect(page).toHaveURL(/#knapp-am-haken-vorbei$/);
  await page.waitForFunction(paintedFrame, sceneShots["knapp-am-haken-vorbei"]);
  const anchored = await renderedView(page);
  await page.locator('canvas[data-route="knapp-am-haken-vorbei"]').first().press("Enter");
  await expect(card).toContainText("2 von 5");
  await page.mouse.move(280, 380);
  await page.mouse.down();
  await page.mouse.move(400, 420, { steps: 6 });
  await page.mouse.up();
  await card.getByRole("button", { name: "Zur Szene" }).press("Enter");
  await expectSameView(page, anchored);
  await expect(next).toBeFocused();
  await page.keyboard.press("ArrowRight");
  await card.getByRole("button", { name: "Vorige Station" }).click();
  await expect(card).toContainText("2 von 5");
  await card.getByRole("button", { name: "Streifzug beenden" }).click();
  await expect(card).toBeHidden();
  await page.getByRole("button", { name: "Streifzüge" }).click();
  await expect(water).toContainText("Weiter bei Station 2");
  await water.click();
  await expect(page).toHaveURL(/#knapp-am-haken-vorbei$/);
  await page.reload();
  await expect(page.locator(".discovery-caption")).toContainText("Knapp am Haken vorbei");
  await expect(card).toHaveCount(0);
});

test("the small phone sheet opens a walk and leaves the artwork and controls in view", async ({
  page,
}) => {
  await page.setViewportSize({ width: 320, height: 640 });
  await start(page);
  await page.getByRole("button", { name: "Entdecken", exact: true }).click();
  await page.getByRole("button", { name: "Streifzüge" }).click();
  const picker = page.getByRole("dialog", { name: "Streifzüge" });
  await expect(picker.getByRole("button", { name: /Wie im Märchen/ })).toBeInViewport({ ratio: 1 });
  await picker.getByRole("button", { name: /Rund ums Schloss/ }).click();
  await expect(page.getByRole("complementary")).toBeHidden();
  const card = page.locator(".trail-card");
  await expect(card).toBeInViewport({ ratio: 1 });
  await page.waitForFunction(paintedFrame, sceneShots.schlossstoerche);
  // The detailed painting can replace the preview between two browser calls.
  const clearance = await card.evaluate((overlay, selector) => {
    const nest = [...document.querySelectorAll(selector)].find((node) =>
      node.checkVisibility({ opacityProperty: true, visibilityProperty: true }),
    );
    if (!nest) throw Error("Missing storks");
    const rect = nest.getBoundingClientRect();
    return rect.top + rect.height / 2 - overlay.getBoundingClientRect().bottom;
  }, sceneShots.schlossstoerche.selector);
  expect(clearance).toBeGreaterThan(40);
  await page.getByRole("button", { name: "Entdecken", exact: true }).click();
  await page.getByRole("button", { name: "Streifzüge", exact: true }).press("Enter");
  await picker.getByRole("button", { name: /^Drei Seen/ }).press("Enter");
  await expect(card.getByRole("button", { name: "Nächste Station" })).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(card).toBeHidden();
  await expect(page.locator(".map-canvas")).toBeFocused();
});

test("returning to the first stop keeps the keyboard on the walk and respects browser shortcuts", async ({
  page,
}) => {
  await start(page);
  await page.getByRole("button", { name: "Streifzüge" }).press("Enter");
  await page.getByRole("button", { name: /^Drei Seen/ }).press("Enter");
  const card = page.locator(".trail-card");
  const next = card.getByRole("button", { name: "Nächste Station" });
  await next.press("Enter");
  await card.getByRole("button", { name: "Vorige Station" }).press("Enter");
  await expect(next).toBeFocused();
  await expect(page).toHaveURL(/#platsch-am-obersee$/);
  // Dispatch a synthetic Alt+Right so the browser itself won't navigate away.
  const handled = await next.evaluate(
    (el) =>
      !el.dispatchEvent(
        new KeyboardEvent("keydown", {
          bubbles: true,
          cancelable: true,
          key: "ArrowRight",
          altKey: true,
        }),
      ),
  );
  expect(handled).toBe(false);
  await page.keyboard.press("ArrowRight");
  await expect(page).toHaveURL(/#knapp-am-haken-vorbei$/);
});
