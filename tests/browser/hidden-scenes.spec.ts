import { expect, test } from "@playwright/test";
import { mapActivities } from "../../src/lib/map-activities";
import { sceneBounds } from "../../src/lib/scene-bounds";
import { formerGuideEntries } from "../former-guide-entries";
import { expectSameView, renderedView } from "./map-view";

// Everyday scenes stay on the map and out of the guide.
const activities = mapActivities(sceneBounds).filter((a) => !a.minor);
const tips = { name: "Geheimtipps", exact: true };

test("the guide explains the choice and opens tips without scrolling", async ({ page }) => {
  await page.goto("/");
  const guide = page.getByRole("complementary");
  const toggle = guide.getByRole("button", tips);
  const hint = guide.getByText("Finde versteckte Szenen selbst oder decke sie hier auf.");
  await toggle.scrollIntoViewIfNeeded();
  await expect(hint).toBeInViewport({ ratio: 1 });
  await expect(toggle).toHaveAccessibleDescription(await hint.innerText());
  const top = await toggle.evaluate((el) => el.getBoundingClientRect().top);
  expect(await hint.evaluate((el) => el.getBoundingClientRect().bottom)).toBeLessThanOrEqual(top);
  const position = await guide.evaluate((el) => el.scrollTop);
  expect(position).toBeGreaterThan(0);
  await toggle.click();
  await expect(toggle).toHaveAttribute("aria-expanded", "true");
  await expect(guide.getByText("Saurier im Wald")).toBeAttached();
  expect(await guide.evaluate((el) => el.scrollTop)).toBe(position);
  expect(await toggle.evaluate((el) => el.getBoundingClientRect().top)).toBe(top);
});

test("the sidebar reveals more scenes without moving the map and remembers both choices", async ({
  page,
  context,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/#parkfest");
  const scenes = page.getByRole("list", { name: "Szenen", exact: true });
  await expect(scenes.locator(".scene-row")).toHaveCount(
    activities.filter((a) => !a.ambient).length,
  );
  await expect(scenes.getByText("Saurier im Wald")).toHaveCount(0);
  const original = await scenes.locator("button strong").allTextContents();
  const before = await renderedView(page);
  const toggle = scenes.getByRole("button", tips);
  await expect(scenes.getByRole("button").last()).toHaveAccessibleName("Geheimtipps");
  await expect(toggle).toHaveAttribute("aria-expanded", "false");
  await toggle.press("Enter");
  await expect(toggle).toBeFocused();
  await expect(toggle).toHaveAttribute("aria-expanded", "true");
  await expect(page).toHaveURL("/#parkfest");
  await expectSameView(page, before);
  await expect(scenes.locator(".scene-row")).toHaveCount(activities.length);
  expect(
    (await scenes.locator("button strong").allTextContents()).slice(0, original.length),
  ).toEqual(original);
  for (const title of ["Parkende Autos", ...Object.values(formerGuideEntries)]) {
    await expect(scenes.getByText(title, { exact: true })).toHaveCount(0);
  }
  await expect(scenes.getByText(/Versteckte Szenen|Wieder verstecken/)).toHaveCount(0);
  const nature = scenes.getByRole("list", { name: "Natur" });
  await expect(nature.getByText("Saurier im Wald")).toBeVisible();
  await expect(nature.getByText("Gold zwischen Silber")).toBeVisible();
  await expect(nature.getByText("Wenn der Zug vorbeifährt")).toBeVisible();
  await expect(
    scenes.getByRole("list", { name: "Dorfleben" }).getByText("Die Badeente fährt Riesenrad"),
  ).toBeVisible();
  await expect(
    scenes.getByRole("list", { name: "Unterwegs" }).getByText("Schranken am Bahnübergang"),
  ).toBeVisible();
  await page.getByRole("button", { name: "Dorfleben", exact: true }).click();
  const ice = scenes.getByRole("button", { name: /Eine Nase voll Erdbeereis/ });
  await ice.scrollIntoViewIfNeeded();
  await expect(ice).toContainText("Eisdiele Dolomiti");
  await expect
    .poll(() => ice.locator("img").evaluate((img: HTMLImageElement) => img.naturalWidth))
    .toBeGreaterThan(0);
  await ice.click();
  await expect(page).toHaveURL("/#eisnase");
  await expect(page.locator('canvas[data-map-activity="eisnase"]')).toBeInViewport();
  await expect(ice).toHaveAttribute("aria-current", "location");
  const returning = await context.newPage();
  await returning.goto("/");
  const guide = returning.getByRole("list", { name: "Szenen", exact: true });
  await expect(guide.locator(".scene-row")).toHaveCount(activities.length);
  const local = guide
    .getByRole("list", { name: "Natur" })
    .getByRole("button", { name: /Schleudergang.*Unterriedgarten/ });
  await local.click();
  await expect(returning).toHaveURL(/#sockenkarussell$/);
  await expect(local).toHaveAttribute("aria-current", "location");
  const collapse = guide.getByRole("button", tips);
  await collapse.press("Space");
  await expect(collapse).toBeFocused();
  await expect(collapse).toHaveAttribute("aria-expanded", "false");
  await expect(guide.getByText("Eine Maus im Schleudergang")).not.toBeAttached();
  await expect(guide.getByText("Saurier im Wald")).toHaveCount(0);
  await expect(returning).toHaveURL(/#sockenkarussell$/);
  await returning.reload();
  await expect(collapse).toHaveAttribute("aria-expanded", "false");
  await expect(guide.getByText("Saurier im Wald")).toHaveCount(0);
  await returning.close();
});

test("the guide works for the current visit when storage is blocked", async ({ page }) => {
  await page.addInitScript(() =>
    Object.defineProperty(window, "localStorage", {
      get() {
        throw new DOMException("Blocked", "SecurityError");
      },
    }),
  );
  await page.goto("/");
  const toggle = page.getByRole("button", tips);
  await toggle.click();
  await expect(page.getByText("Opa blüht auf")).toBeAttached();
  await toggle.click();
  await expect(toggle).toHaveAttribute("aria-expanded", "false");
  await toggle.click();
  await page.reload();
  await expect(toggle).toBeVisible();
  await expect(page.getByRole("group", { name: "Thema" })).toBeVisible();
  await expect(toggle).toHaveAttribute("aria-expanded", "false");
  await expect(page.getByText("Opa blüht auf")).not.toBeAttached();
});

test("an everyday scene opens from its link and stays out of the expanded guide", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await page.getByRole("button", tips).click();
  const guide = page.getByRole("complementary");
  await expect(guide.getByText("Saurier im Wald")).toBeAttached();
  for (const title of ["Feldhase", "Parkende Autos", "Lauf im Schlosspark"]) {
    await expect(guide.getByText(title)).not.toBeAttached();
  }
  await page.goto("/#spaziergang");
  await expect(page.locator(".discovery-caption strong, .activity-caption strong")).toHaveText(
    "Zu Fuß durchs Dorf",
  );
});
