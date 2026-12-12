import { expect, test } from "@playwright/test";
import { mapActivities } from "../../src/lib/map-activities";
import { sceneBounds } from "../../src/lib/scene-bounds";

const activities = mapActivities(sceneBounds);
const brand = "Kißlegg – zur Kartenübersicht";

test("the fourth logo click opens the complete guide once and remembers it across visits", async ({
  page,
  context,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.install();
  await page.goto("/#parkfest");
  const logo = page.getByRole("button", { name: brand });
  const scenes = page.getByRole("list", { name: "Szenen", exact: true });
  await expect(scenes.getByRole("button")).toHaveCount(activities.filter((a) => !a.ambient).length);
  const original = await scenes.locator("button strong").allTextContents();
  await page.getByRole("button", { name: "Entdecken schließen" }).click();
  const celebration = page.getByRole("status").filter({ hasText: "Glückwunsch" });
  // Keep the tap sequence inside the same clock window even on a busy runner.
  await page.clock.pauseAt(new Date((await page.evaluate(() => Date.now())) + 1000));
  try {
    await logo.click();
    // The overview drops the scene hash but can save its camera in ?view.
    await expect(page).toHaveURL((url) => url.pathname === "/" && url.hash === "");
    await logo.dblclick();
    await expect(page.getByRole("complementary")).toBeHidden();
    await logo.click();
    await expect(celebration).toContainText(`alle ${activities.length} Szenen`);
  } finally {
    await page.clock.resume();
  }
  await expect(scenes.locator("button")).toHaveCount(activities.length);
  expect(
    (await scenes.locator("button strong").allTextContents()).slice(0, original.length),
  ).toEqual(original);
  await expect(scenes.getByText("Parkende Autos")).toBeHidden();
  await page.getByRole("button", { name: "Zu den Geheimtipps" }).click();
  const picks = page.getByRole("list", { name: "Geheimtipps" });
  await expect(picks.getByRole("button").first()).toBeInViewport({ ratio: 1 });
  await expect(picks.getByRole("button").first()).toContainText("Alle mal lächeln!");
  await expect(picks.getByRole("button")).toHaveCount(12);
  const search = page.getByRole("searchbox");
  await search.fill("erdbeereis");
  const ice = scenes.getByRole("button", { name: /Eine Nase voll Erdbeereis/ });
  await expect(scenes.getByRole("button")).toHaveCount(1);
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
  await expect(guide.locator("button")).toHaveCount(activities.length);
  await expect(returning.getByText(/Glückwunsch/)).toHaveCount(0);
  await returning.getByRole("searchbox").fill("Unterriedgarten");
  const local = guide
    .getByRole("list", { name: "Nachbarschaft" })
    .getByRole("button", { name: /Unterriedgarten/ })
    .first();
  await local.click();
  await expect(returning).toHaveURL(/#gartenmoment-/);
  await expect(local).toHaveAttribute("aria-current", "location");
  await returning.close();
});

test("separate visits to the overview do not count as a streak, and storage is optional", async ({
  page,
}) => {
  await page.addInitScript(() =>
    Object.defineProperty(window, "localStorage", {
      get() {
        throw new DOMException("Blocked", "SecurityError");
      },
    }),
  );
  await page.clock.install();
  await page.goto("/");
  const logo = page.getByRole("button", { name: brand });
  await logo.click({ clickCount: 3 });
  await page.clock.fastForward(3100);
  await logo.press("Enter");
  await expect(page.getByRole("searchbox")).toHaveCount(0);
  for (let i = 0; i < 3; i++) await logo.press("Enter");
  await expect(page.getByRole("searchbox")).toBeVisible();
  await page.clock.fastForward(5100);
  await expect(page.getByText(/Glückwunsch/)).toHaveCount(0);
  await expect(page.getByText("Opa blüht auf")).toBeAttached();
  await page.reload();
  await expect(logo).toBeEnabled();
  await expect(page.getByRole("searchbox")).toHaveCount(0);
});

test("wildlife locations open individually, survive links and remain searchable", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/");
  await page.getByRole("button", { name: brand }).click({ clickCount: 4 });
  const summary = page.locator(".scene-list summary");
  const animals = summary.filter({ hasText: "Wildtiere" });
  await animals.click();
  const list = page.getByRole("list", { name: "Wildtiere" });
  await expect(list.locator("summary")).toHaveCount(4);
  await list.getByText("Ein Fuchs spitzt die Ohren").click();
  const foxes = list.getByRole("button", { name: /Wallmusried/ });
  await expect(foxes).toHaveCount(3);
  const links = new Set();
  for (let i = 0; i < 3; i++) {
    await expect(foxes.nth(i)).toHaveText(`Wallmusried · ${i + 1}`);
    await foxes.nth(i).click();
    await expect(page).toHaveURL(/#fuchs-/);
    await expect(foxes.nth(i)).toHaveAttribute("aria-current", "location");
    links.add(page.url());
  }
  expect(links.size).toBe(3);
  await page.reload();
  await expect(foxes.last()).toBeVisible();
  await expect(foxes.last()).toHaveAttribute("aria-current", "location");
  const search = page.getByRole("searchbox");
  await search.fill("Parkende Autos");
  await expect(page.getByRole("button", { name: /Parkende Autos/ })).toBeVisible();
  await search.fill("Wallmusried");
  await expect(foxes).toHaveCount(3);
  await search.clear();
  await expect(foxes.last()).toHaveAttribute("aria-current", "location");
});
