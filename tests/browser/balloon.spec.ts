import { expect, test } from "@playwright/test";
import { expectSameView, renderedView } from "./map-view";
import { paintedSize } from "./model-scale";
import { toggleMotion } from "./neighbourhood-helpers";

test("the balloon passes the castle across the UTC seam and releases its artwork when out of sight", async ({
  page,
}) => {
  await page.clock.setFixedTime(719_990);
  await page.goto("/#ballonfahrt");
  const fabric = page.locator(".balloon-envelope");
  const basket = page.locator(".balloon-basket");
  const birds = page.locator(".balloon-duet");
  await expect(fabric).toBeInViewport();
  await expect(basket).toBeInViewport();
  await expect(page.locator(".balloon-shadow")).toBeInViewport();
  await expect(page.locator(".drive-follow small")).toHaveText("Neues Schloss");
  const before = await renderedView(page);
  const scale = 2 ** 1.25;
  expect((await paintedSize(fabric)).width / 3.8).toBeCloseTo(17, 0);
  await page.clock.setFixedTime(720_010);
  await expectSameView(page, { x: 2059.68, y: 1088.26, scale });
  await expectSameView(page, before);
  await page.clock.setFixedTime(753_720);
  await expectSameView(page, { x: 1217.59, y: 1759.63, scale });
  await expect(page.locator(".drive-follow small")).toHaveText("Zellersee");
  await page.getByRole("button", { name: "Verfolgung beenden" }).click();
  await page.clock.setFixedTime(1_158_700);
  for (const piece of [fabric, birds, basket]) {
    await expect(piece).toBeHidden();
    await expect(piece).toHaveJSProperty("width", 1);
  }
  await expect(page.locator(".balloon-shadow")).toBeHidden();
  await expectSameView(page, { x: 1217.59, y: 1759.63, scale });
});

test("switching twice keeps focus and closing cancels the follow before the next map frame", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.install({ time: new Date(-1000) });
  await page.clock.pauseAt(new Date(0));
  await page.goto("/#ballonfahrt");
  const near = page.getByRole("button", { name: "Zur Gans am Ballonkorb" });
  const wide = page.getByRole("button", { name: "Zurück zur Ballonfahrt" });
  await expect(near).toBeVisible();
  const before = await renderedView(page);
  await near.press("Enter");
  await expect(wide).toBeFocused();
  await wide.press("Enter");
  await expect(near).toBeFocused();
  // Leave the closer view queued so a failed cancel would change the zoom.
  await near.press("Enter");
  await expect(wide).toBeFocused();
  await page.getByRole("button", { name: "Verfolgung beenden" }).press("Enter");
  await page.clock.runFor(450);
  await expect(page.locator(".drive-follow,.actor-highlight")).toHaveCount(0);
  await expectSameView(page, before);
  await expect(page).toHaveURL((url) => !url.hash);
});

test("the two cameras share one paused performance and resume over the live countryside", async ({
  page,
}) => {
  await page.setViewportSize({ width: 320, height: 640 });
  await page.clock.setFixedTime(33_720);
  await page.goto("/#ballonfahrt");
  const near = page.getByRole("button", { name: "Zur Gans am Ballonkorb" });
  const wide = page.getByRole("button", { name: "Zurück zur Ballonfahrt" });
  await expect(near).toBeInViewport({ ratio: 1 });
  await toggleMotion(page);
  await page.clock.setFixedTime(438_700);
  await near.press("Enter");
  await expect(page).toHaveURL(/#gans-schoen-verliebt$/);
  await expect(wide).toBeFocused();
  await expectSameView(page, { x: 1230.59, y: 1793.63, scale: 8 });
  await expect(page.locator(".drive-follow small")).toHaveText("Steht dir ausgezeichnet!");
  await expect(page.getByRole("button", { name: "Verfolgung beenden" })).toBeInViewport({
    ratio: 1,
  });
  const birds = page.locator(".balloon-duet");
  const image = () => birds.evaluate((c: HTMLCanvasElement) => c.toDataURL());
  const held = await image();
  await wide.click();
  await expectSameView(page, { x: 1217.59, y: 1759.63, scale: 2 ** 1.25 });
  await near.click();
  await expectSameView(page, { x: 1230.59, y: 1793.63, scale: 8 });
  await expect.poll(image).toBe(held);
  await toggleMotion(page);
  await expectSameView(page, { x: 2180.12, y: 6048.42, scale: 8 });
  // Same beat in the story, opposite direction of flight.
  await expect.poll(image).not.toBe(held);
  await expect(page.locator(".balloon")).toHaveCount(1);
  const full = page.getByRole("button", { name: "Gänsegeschichte im Vollbild" });
  await full.click();
  await expect(page.locator(".drive-follow")).toBeHidden();
  await page.keyboard.press("Escape");
  await expect(full).toBeVisible();
  await expect(page).toHaveURL(/#gans-schoen-verliebt$/);
});
