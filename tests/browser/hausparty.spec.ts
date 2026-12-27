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

test("Achweg parties in the map without opening a scene or allocating offscreen", async ({
  page,
}) => {
  await page.clock.setFixedTime(new Date(456_000));
  const loaded: string[] = [];
  page.on("request", (request) => {
    if (request.url().includes("/map/achweg/")) loaded.push(request.url());
  });
  await page.goto("/?view=1046,-89,6");
  await expect(page.locator(".leaflet-tile-loaded").first()).toBeVisible();
  expect(loaded).toEqual([]);

  // A plain map URL, without a scene hash or any click.
  await page.goto("/?view=2206,1563,5.25");
  const art = page.locator('img[src$="/map/achweg/roofs.svg"]');
  await expect(art).toBeInViewport();
  expect(loaded[0]).toContain("/_atlas/");
  const party = page.locator("canvas.achweg-party");
  await expect(party).toBeVisible();
  await expect(party).toHaveAttribute("data-phase", "456.00");
  await expect(page.getByRole("button", { name: "Ins Haus" })).toHaveCount(0);
  await expect(page.getByRole("dialog", { name: "Hausparty am Achweg" })).toHaveCount(0);
  const bytes = await party.evaluate((node: HTMLCanvasElement) => node.width * node.height * 4);
  expect(bytes).toBeLessThan(1024 * 1024);
  const pose = () => party.evaluate((node: HTMLCanvasElement) => node.toDataURL());
  const first = await pose();
  await page.clock.setFixedTime(new Date(462_000));
  await expect(party).toHaveAttribute("data-phase", "462.00");
  expect(await pose()).not.toBe(first);

  // The atlas's own motion switch also stops the party, without a local clock.
  await page.getByRole("button", { name: "Optionen" }).click();
  await page.getByRole("switch", { name: "Leben auf der Karte" }).click();
  await page.clock.setFixedTime(new Date(480_000));
  await expect(party).toHaveAttribute("data-phase", "462.00");
});
