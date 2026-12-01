import { expect, test } from "@playwright/test";
import atlas from "../../src/data/atlas.json";

test("mallards load at the Schlosspark pond and swim only while motion is enabled", async ({
  page,
}, info) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  const assets: string[] = [];
  page.on("request", (request) => {
    if (request.url().includes("/map/ducks.")) assets.push(request.url());
  });
  await page.goto("/#region");
  await page.waitForLoadState("networkidle");
  expect(assets).toHaveLength(0);
  await page.goto("/#park");
  const birds = page.locator("canvas.pond-duck");
  await expect(birds).toHaveCount(5);
  const map = page.locator(".map-canvas");
  const box = await map.boundingBox();
  const town = await page.locator('img[src$="/map/overview.webp"]').boundingBox();
  if (!box || !town) throw Error("Map missing");
  // Centre on the photographed water, independently of the generated swim paths.
  const scale = town.width / atlas.width;
  const dx = box.x + box.width / 2 - (town.x + 1690 * scale);
  const dy = box.y + box.height / 2 - (town.y + 763 * scale);
  const x = box.x + box.width * 0.25,
    y = box.y + box.height / 2;
  await page.mouse.move(x, y);
  await page.mouse.down();
  await page.mouse.move(x + dx, y + dy, { steps: 12 });
  await page.waitForTimeout(100);
  await page.mouse.up();
  const zoom = page.getByRole("button", { name: "Vergrößern", exact: true });
  for (let i = 0; i < 4; i++) await zoom.click();
  // Zoom 5 keeps the complete flock in the frame.
  await expect(zoom).toBeEnabled();
  await page.waitForLoadState("networkidle");
  for (const duck of await birds.all()) {
    await expect(duck).toBeInViewport();
    expect(
      await duck.evaluate((n: HTMLCanvasElement) =>
        n
          .getContext("2d")
          ?.getImageData(0, 0, n.width, n.height)
          .data.some((v, i) => i % 4 === 3 && v === 255),
      ),
    ).toBe(true);
  }
  await map.screenshot({ path: info.outputPath("schlosspark-enten.png") });
  const position = () => birds.first().evaluate((node) => node.style.transform);
  const still = await position();
  await page.waitForTimeout(250);
  expect(await position()).toBe(still);
  await page.getByRole("switch", { name: "Leben auf der Karte" }).click();
  await expect.poll(position).not.toBe(still);
  await page.getByRole("button", { name: "Ganze Region zeigen" }).click();
  await expect(birds.first()).toBeHidden();
  const away = await position();
  await page.waitForTimeout(250);
  expect(await position()).toBe(away);
});
