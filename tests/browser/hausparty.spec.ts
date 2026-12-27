import { devices, expect, test } from "@playwright/test";

const { viewport, deviceScaleFactor, isMobile, hasTouch, userAgent } = devices["iPhone 13"];
test.use({
  browserName: "webkit",
  channel: "",
  viewport,
  deviceScaleFactor,
  isMobile,
  hasTouch,
  userAgent,
});

test("Achweg roof art loads locally and the cutaway follows the shared clock", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.setFixedTime(new Date(456_000));
  const roofs: string[] = [];
  page.on("request", (request) => {
    if (request.url().includes("/map/achweg/")) roofs.push(request.url());
  });
  await page.goto("/?view=1046,-89,6");
  await expect(page.locator(".leaflet-tile-loaded").first()).toBeVisible();
  expect(roofs).toEqual([]);

  await page.goto("/#hausparty-am-achweg");
  const art = page.locator('img[src$="/map/achweg/roofs.svg"]');
  await expect(art).toBeInViewport();
  expect(roofs[0]).toContain("/_atlas/");
  const entrance = page.getByRole("button", { name: "Ins Haus" });
  await expect(entrance).toBeVisible();
  await entrance.click();
  const dialog = page.getByRole("dialog", { name: "Hausparty am Achweg" });
  await expect(dialog).toBeVisible();
  await expect(dialog.getByText("Konfettifinale")).toBeVisible();
  const illustration = dialog.getByRole("img", { name: /Schnittmodell/ });
  await expect(illustration).toBeInViewport({ ratio: 0.99 });
  await expect(illustration).toHaveAttribute("data-phase", "456.00");
  const canvas = await illustration.elementHandle();
  expect(await illustration.evaluate((node: HTMLCanvasElement) => node.width * node.height)).toBe(
    960 * 640,
  );
  await expect(dialog.getByRole("button", { name: "Hausparty schließen" })).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(dialog).toHaveCount(0);
  expect(await canvas?.evaluate((node) => (node as HTMLCanvasElement).width)).toBe(0);
  await expect(page).toHaveURL(/#hausparty-am-achweg$/);

  await page.getByRole("button", { name: "Szenentitel schließen" }).click();
  await expect(page.getByRole("button", { name: "Ins Haus" })).toHaveCount(0);
  await page.getByRole("button", { name: "Hausparty am Achweg entdecken" }).tap();
  await expect(page.getByRole("button", { name: "Ins Haus" })).toBeVisible();
});
