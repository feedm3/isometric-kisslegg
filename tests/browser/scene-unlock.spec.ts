import { expect, test } from "@playwright/test";
import { mapActivities } from "../../src/lib/map-activities";
import { sceneBounds } from "../../src/lib/scene-bounds";

const activities = mapActivities(sceneBounds);
const brand = "Kißlegg – zur Kartenübersicht";

test("the fourth logo click opens the complete guide once and remembers it across visits", async ({
  page,
  context,
}) => {
  await page.goto("/#parkfest");
  const logo = page.getByRole("button", { name: brand });
  const scenes = page.getByRole("list", { name: "Szenen", exact: true });
  await expect(scenes.getByRole("button")).toHaveCount(activities.filter((a) => !a.ambient).length);
  await page.getByRole("button", { name: "Entdecken schließen" }).click();
  await logo.click();
  await expect(page).toHaveURL("/");
  await logo.dblclick();
  await expect(page.getByRole("complementary")).toBeHidden();
  await logo.click();
  const celebration = page.getByRole("status").filter({ hasText: "Glückwunsch" });
  await expect(celebration).toContainText(`alle ${activities.length} Szenen`);
  await expect(celebration.locator("i").first()).toHaveCSS("animation-name", "confetti-fall");
  await expect(scenes.getByRole("button")).toHaveCount(activities.length);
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
  await expect(guide.getByRole("button")).toHaveCount(activities.length);
  await expect(returning.getByText(/Glückwunsch/)).toHaveCount(0);
  await returning.getByRole("searchbox").fill("Unterriedgarten");
  const local = guide.getByRole("button", { name: /Unterriedgarten/ }).first();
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
