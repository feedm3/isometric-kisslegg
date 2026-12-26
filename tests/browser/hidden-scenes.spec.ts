import { expect, test } from "@playwright/test";
import { mapActivities } from "../../src/lib/map-activities";
import { sceneBounds } from "../../src/lib/scene-bounds";
import { formerGuideEntries } from "../former-guide-entries";
import { expectSameView, renderedView } from "./map-view";

// Everyday scenes stay on the map and out of the guide.
const activities = mapActivities(sceneBounds).filter((a) => !a.minor);
const reveal = "Versteckte Szenen anzeigen";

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
  const toggle = page.getByRole("button", { name: reveal });
  await expect(toggle).toHaveAttribute("aria-expanded", "false");
  await toggle.press("Enter");
  const hide = page.getByRole("button", { name: "Wieder verstecken" });
  await expect(hide).toBeFocused();
  await expect(hide).toHaveAttribute("aria-expanded", "true");
  await expect(page).toHaveURL("/#parkfest");
  await expectSameView(page, before);
  await expect(scenes.locator(".scene-row")).toHaveCount(activities.length);
  expect(
    (await scenes.locator("button strong").allTextContents()).slice(0, original.length),
  ).toEqual(original);
  for (const title of ["Parkende Autos", ...Object.values(formerGuideEntries)]) {
    await expect(scenes.getByText(title, { exact: true })).toHaveCount(0);
  }
  await page.getByRole("button", { name: "Zu den Geheimtipps" }).click();
  const picks = page.getByRole("list", { name: "Geheimtipps" });
  await expect(picks.getByRole("button").first()).toBeInViewport({ ratio: 1 });
  await expect(picks.getByRole("button").first()).toContainText("Saurier im Wald");
  await expect(picks.getByRole("button")).toHaveCount(12);
  await expect(picks.getByRole("button", { name: /^Gold zwischen Silber/ })).toBeVisible();
  const search = page.getByRole("searchbox");
  await search.fill("erdbeereis");
  const ice = scenes.getByRole("button", { name: /Eine Nase voll Erdbeereis/ });
  await expect(scenes.getByRole("button")).toHaveCount(1);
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
  await returning.getByRole("searchbox").fill("Schleudergang");
  const local = guide
    .getByRole("list", { name: "Märchenhaftes Allgäu" })
    .getByRole("button", { name: /Unterriedgarten/ });
  await local.click();
  await expect(returning).toHaveURL(/#sockenkarussell$/);
  await expect(local).toHaveAttribute("aria-current", "location");
  await returning.getByRole("searchbox").fill("");
  await returning.getByRole("button", { name: "Wieder verstecken" }).click();
  await expect(returning.getByRole("searchbox")).toHaveCount(0);
  await expect(guide.getByText("Saurier im Wald")).toHaveCount(0);
  await expect(returning).toHaveURL(/#sockenkarussell$/);
  await returning.reload();
  await expect(returning.getByRole("button", { name: reveal })).toBeVisible();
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
  const toggle = page.getByRole("button", { name: reveal });
  await toggle.click();
  await expect(page.getByText("Opa blüht auf")).toBeAttached();
  await page.getByRole("button", { name: "Wieder verstecken" }).click();
  await expect(toggle).toBeVisible();
  await toggle.click();
  await page.reload();
  await expect(toggle).toBeVisible();
  await expect(page.getByRole("searchbox")).toHaveCount(0);
});

test("an everyday scene opens from its link and stays out of the expanded guide", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await page.getByRole("button", { name: reveal }).click();
  const search = page.getByRole("searchbox");
  for (const term of ["Feldhase", "Parkende Autos", "Lauf im Schlosspark"]) {
    await search.fill(term);
    await expect(page.getByText("Keine Treffer.")).toBeVisible();
  }
  await page.goto("/#spaziergang");
  await expect(page.locator(".discovery-caption strong, .activity-caption strong")).toHaveText(
    "Zu Fuß durchs Dorf",
  );
});
