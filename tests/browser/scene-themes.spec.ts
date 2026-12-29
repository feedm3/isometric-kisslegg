import { expect, test } from "@playwright/test";
import { expectSameView, renderedView } from "./map-view";

test("the first landscape turn reveals the guide and preserves its theme back on a phone", async ({
  page,
}) => {
  const portrait = { width: 390, height: 844 };
  await page.setViewportSize(portrait);
  const previews: string[] = [];
  page.on("request", (request) => {
    if (request.url().includes("/map/guide/")) previews.push(request.url());
  });
  await page.goto("/#parkfest");
  await expect(page.getByRole("button", { name: "Überrasch mich" })).toBeEnabled();
  await expect(page.locator("#place-guide .scene-row")).toHaveCount(0);
  expect(previews).toHaveLength(0);
  await page.setViewportSize({ width: portrait.height, height: portrait.width });
  const guide = page.getByRole("complementary");
  const nature = guide.getByRole("button", { name: "Natur", exact: true });
  await nature.click();
  const storks = guide.getByText("Klappern auf dem Schlossdach");
  await expect(storks).toBeVisible();
  await page.setViewportSize(portrait);
  await page.getByRole("button", { name: "Entdecken", exact: true }).click();
  await expect(nature).toHaveAttribute("aria-pressed", "true");
  await expect(storks).toBeVisible();
  await expect.poll(() => previews.some((url) => url.includes("schlossstoerche-"))).toBe(true);
});

test("the guide opens with local stories and switches themes in place without spoiling secrets", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/#parkfest");
  const rail = page.getByRole("list", { name: "Bahnhof Kißlegg" });
  const guide = page.getByRole("complementary");
  const themes = guide.getByRole("group", { name: "Thema" });
  const travel = themes.getByRole("button", { name: "Unterwegs" });
  const nature = themes.getByRole("button", { name: "Natur" });
  const party = guide.getByText("Parkfest mit Livemusik");
  const houseParty = guide.getByText("Hausparty am Achweg", { exact: true });
  await expect(party).toBeAttached();
  await expect(houseParty).not.toBeAttached();
  await expect(guide.getByRole("searchbox")).toHaveCount(0);
  await expect(themes.getByRole("button")).toHaveText(["Alle", "Dorfleben", "Natur", "Unterwegs"]);
  const titles = guide.locator(".scene-list .scene-row strong");
  expect((await titles.allTextContents()).slice(0, 4)).toEqual([
    "Biberproblem gelöst!",
    "Ballonfahrt",
    "Parkfest mit Livemusik",
    "Klappern auf dem Schlossdach",
  ]);
  const start = await renderedView(page);
  await travel.press("Enter");
  await expect(travel).toBeFocused();
  await expect(travel).toHaveAttribute("aria-pressed", "true");
  await expect(rail.getByRole("button")).toHaveCount(3);
  await expect(
    guide.getByRole("list", { name: "Segelflug Wallmusried" }).getByRole("button"),
  ).toHaveCount(4);
  expect((await titles.allTextContents()).slice(0, 3)).toEqual([
    "Ballonfahrt",
    "Pizza-Tour",
    "Rundflug im Doppeldecker",
  ]);
  await expect(party).not.toBeAttached();
  await nature.click();
  await expect(rail).not.toBeAttached();
  await expect(houseParty).not.toBeAttached();
  await expect(guide.getByText("Klappern auf dem Schlossdach")).toBeVisible();
  await expect(guide.getByText("Saurier im Wald")).not.toBeAttached();
  await themes.getByRole("button", { name: "Dorfleben" }).click();
  await expect(guide.getByText("Eine Nase voll Erdbeereis")).toBeVisible();
  await expect(houseParty).not.toBeAttached();
  await expect(nature).toHaveAttribute("aria-pressed", "false");
  await expect(guide.getByText("Alle mal lächeln!")).not.toBeAttached();
  await nature.click();
  const tips = guide.getByRole("button", { name: "Geheimtipps" });
  await tips.press("Enter");
  await expect(tips).toBeFocused();
  await expect(guide.getByText("Wer trägt da das Papierschiff?")).toBeVisible();
  await expect(guide.getByText("Saurier im Wald")).toBeVisible();
  await expect(guide.getByText("Graugänse im Formationsflug")).toBeVisible();
  await expect(guide.getByText("Liebesbrief per Maulwurfspost")).toBeVisible();
  await expect(guide.getByText("Wenn der Zug vorbeifährt")).toBeVisible();
  await expect(guide.getByText("Alle mal lächeln!")).not.toBeAttached();
  await expect(party).not.toBeAttached();
  await tips.click();
  await nature.click();
  await expect(themes.getByRole("button", { name: "Alle" })).toHaveAttribute(
    "aria-pressed",
    "true",
  );
  await expect(page).toHaveURL("/#parkfest");
  await expectSameView(page, start);
});

test("the end of each theme shows exactly its tips from Alle with one control", async ({
  page,
}) => {
  await page.goto("/");
  const guide = page.getByRole("complementary");
  const tips = guide.getByRole("button", { name: "Geheimtipps", exact: true });
  await tips.click();
  const group = guide.getByRole("group", { name: "Thema" });
  const entries = ["Dorfleben", "Natur", "Unterwegs"];
  await expect(
    guide.getByRole("list", { name: "Dorfleben" }).getByText("Hausparty am Achweg"),
  ).toBeVisible();
  const lists = await Promise.all(
    entries.map(async (name) => {
      const list = guide.getByRole("list", { name, exact: true });
      await expect(list.getByRole("button").first()).toBeVisible();
      return { name, titles: await list.locator("strong").allTextContents() };
    }),
  );
  for (const { name, titles } of lists) {
    await group.getByRole("button", { name, exact: true }).click();
    await expect(tips).toHaveAttribute("aria-expanded", "true");
    await expect(guide.getByRole("heading", { name, exact: true })).toHaveCount(0);
    await expect(guide.getByRole("list", { name, exact: true }).locator("strong")).toHaveText(
      titles,
    );
    for (const other of entries.filter((entry) => entry !== name)) {
      await expect(guide.getByRole("list", { name: other, exact: true })).toHaveCount(0);
    }
  }
  await expect(guide.getByText("Schranken am Bahnübergang")).toBeVisible();
  await expect(guide.getByText("Vier Pfoten über dem Boden")).not.toBeAttached();
  await expect(guide.getByText("Die Badeente fährt Riesenrad")).not.toBeAttached();
});

test("a new map selection can leave a theme without leaving its guide row behind", async ({
  page,
}) => {
  await page.goto("/#grundschule");
  const drawer = page.getByRole("complementary");
  await drawer.getByRole("button", { name: "Dorfleben", exact: true }).click();
  const selected = drawer.locator('[aria-current="location"]');
  await expect(selected).toContainText("Große Pause");
  await page.evaluate(() => {
    location.hash = "schlossstoerche";
  });
  await expect(selected).toContainText("Klappern auf dem Schlossdach");
  await expect(drawer.getByRole("button", { name: "Alle", exact: true })).toHaveAttribute(
    "aria-pressed",
    "true",
  );
});

test("a train selected outside the theme scrolls into view when the camera catches up", async ({
  page,
}) => {
  await page.clock.install({ time: new Date(-1000) });
  await page.clock.pauseAt(new Date(0));
  await page.goto("/#parkfest");
  const guide = page.getByRole("complementary");
  await guide.getByRole("button", { name: "Dorfleben", exact: true }).click();
  await page.goto("/#ice");
  await expect(guide.getByRole("button", { name: "Alle", exact: true })).toHaveAttribute(
    "aria-pressed",
    "true",
  );
  // The guide has switched, but the camera starts on the next map frame.
  await page.clock.runFor(64);
  const selected = guide.locator('[aria-current="location"]');
  await expect(selected).toContainText("ICE");
  await expect(selected).toBeInViewport({ ratio: 1 });
});

test("links to tips respect the visitor's choice while changing themes", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/#parkfest");
  const guide = page.getByRole("complementary");
  const village = guide.getByRole("button", { name: "Dorfleben", exact: true });
  const tips = guide.getByRole("button", { name: "Geheimtipps", exact: true });
  await village.click();
  await page.goto("/#wald-dinos");
  await expect(page.locator(".discovery-caption strong, .activity-caption strong")).toHaveText(
    "Saurier im Wald",
  );
  await expect(village).toHaveAttribute("aria-pressed", "true");
  await expect(tips).toHaveAttribute("aria-expanded", "false");
  await expect(guide.getByText("Saurier im Wald")).not.toBeAttached();
  await tips.click();
  await page.goto("/#maulwurfspost");
  const selected = guide.locator('[aria-current="location"]');
  await expect(selected).toContainText("Liebesbrief per Maulwurfspost");
  await expect(selected).toBeInViewport({ ratio: 1 });
  await expect(guide.getByRole("button", { name: "Alle", exact: true })).toHaveAttribute(
    "aria-pressed",
    "true",
  );
  await expect(tips).toHaveAttribute("aria-expanded", "true");
});

test("picking the same actor again reveals its row, and place details keep a chosen theme", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/#maulwurfspost");
  const guide = page.getByRole("complementary");
  const village = guide.getByRole("button", { name: "Dorfleben", exact: true });
  await village.click();
  await guide.getByRole("button", { name: "Geheimtipps" }).click();
  await expect(village).toHaveAttribute("aria-pressed", "true");
  const actor = page.locator('canvas[data-map-activity="maulwurfspost"]:visible').first();
  await actor.press("Enter");
  const row = guide.locator('[aria-current="location"]');
  await expect(row).toContainText("Liebesbrief per Maulwurfspost");
  await expect(row).toBeInViewport({ ratio: 1 });
  await expect(actor).toBeFocused();
  await village.click();
  await page.goto("/#palace");
  await guide.getByRole("button", { name: "Zu den Szenen" }).click();
  await expect(village).toHaveAttribute("aria-pressed", "true");
  await expect(guide.getByText("Die Badeente fährt Riesenrad")).toBeAttached();
});

test("a cross-theme pick waits for the phone sheet to reopen before scrolling to its row", async ({
  page,
}) => {
  await page.setViewportSize({ width: 360, height: 740 });
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/#parkfest");
  const guide = page.getByRole("complementary");
  const show = page.getByRole("button", { name: "Entdecken", exact: true });
  await show.click();
  await guide.getByRole("button", { name: "Unterwegs", exact: true }).click();
  await guide.getByRole("button", { name: "Geheimtipps" }).click();
  await page.goto("/#maulwurfspost");
  await expect(guide).toBeHidden();
  await show.click();
  const selected = guide.locator('[aria-current="location"]');
  await expect(selected).toContainText("Liebesbrief per Maulwurfspost");
  await expect(selected).toBeInViewport({ ratio: 1 });
  await expect(guide.getByRole("button", { name: "Entdecken schließen" })).toBeFocused();
});
