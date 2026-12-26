import { expect, type Locator, test } from "@playwright/test";
import { paintedSize } from "./model-scale";
import { painted, toggleMotion } from "./neighbourhood-helpers";

function picture(actor: Locator) {
  return actor.evaluate((node: HTMLCanvasElement) => node.toDataURL());
}

// The school figures keep a padded hit box. Measure opaque paint relative
// to the same ground anchor across changes of crop and detail level.
function stance(actor: Locator) {
  return actor.evaluate((node: HTMLCanvasElement) => {
    const { width, height, style } = node;
    const px = (value: string) => Number.parseFloat(value) || 0;
    const density = width / (px(style.width) - px(style.paddingLeft) - px(style.paddingRight));
    const rgba = node.getContext("2d")?.getImageData(0, 0, width, height).data;
    if (!rgba) throw Error("Missing school figure");
    let left = width,
      right = 0,
      feet = 0;
    for (let i = 3; i < rgba.length; i += 4) {
      if (rgba[i] !== 255) continue;
      const pixel = (i - 3) / 4;
      left = Math.min(left, pixel % width);
      right = Math.max(right, pixel % width);
      feet = Math.floor(pixel / width);
    }
    return { width: (right - left + 1) / density, feet: px(style.paddingTop) + feet / density };
  });
}

test("the teacher points first, then the shadow catches the jump and a wave", async ({ page }) => {
  const sheets: string[] = [];
  page.on("request", (req) => {
    if (req.url().includes("/flyby")) sheets.push(req.url());
  });
  await page.clock.setFixedTime(673_000);
  await page.goto("/?view=3151,871,7");
  await page.waitForLoadState("networkidle");
  const teacher = page.locator('[data-route="teacher-9"]');
  const jumper = page.locator('[data-route="hop-6"]');
  const waving = page.locator('[data-route="hop-5"]');
  await expect(teacher).toBeInViewport();
  expect(sheets).toHaveLength(0);
  const resting = await stance(teacher);
  await page.clock.setFixedTime(677_000);
  await expect.poll(() => sheets.length).toBe(4);
  await page.waitForLoadState("networkidle");
  await page.clock.setFixedTime(679_900);
  await expect.poll(async () => (await stance(teacher)).width).toBeGreaterThan(resting.width + 1.4);
  const standing = await stance(jumper);
  await waving.focus();
  await page.clock.setFixedTime(681_480);
  await expect(page.locator(".sightseeing-shadow")).toBeInViewport();
  await expect.poll(async () => (await stance(jumper)).feet).toBeLessThan(standing.feet - 0.5);
  await expect.poll(async () => (await stance(waving)).width).toBeGreaterThan(3.2);
  await expect(waving).toBeFocused();
  const hand = await picture(waving);
  await toggleMotion(page);
  await page.clock.setFixedTime(719_990);
  await page.waitForTimeout(160);
  expect(await picture(waving)).toBe(hand);
  await toggleMotion(page);
  await expect.poll(() => picture(waving)).not.toBe(hand);
  await expect.poll(() => stance(teacher)).toEqual(resting);
  await page.clock.setFixedTime(720_010);
  await expect.poll(() => painted(waving)).toBe(true);
  expect(sheets).toHaveLength(4);
});

test("wide views keep base art and a child picked during a wave stays selected", async ({
  page,
}) => {
  const sheets: string[] = [];
  page.on("request", (req) => {
    if (req.url().includes("/flyby")) sheets.push(req.url());
  });
  await page.clock.setFixedTime(681_480);
  await page.goto("/?view=3151,871,2.5");
  const child = page.locator('[data-route="hop-5"]');
  await expect(child).toBeInViewport();
  await page.waitForLoadState("networkidle");
  expect(sheets).toHaveLength(0);
  await page.goto("/?view=3151,871,7");
  await expect.poll(async () => (await stance(child)).width).toBeGreaterThan(3.2);
  await child.press("Enter");
  const follow = page.locator(".drive-follow");
  await expect(follow).toContainText("Große Pause");
  await page.clock.setFixedTime(686_000);
  await expect.poll(async () => (await stance(child)).width).toBeLessThan(3);
  await expect(follow).toBeVisible();
  await expect(child).toBeInViewport();
  await expect(child).toBeFocused();
});

test("cold arrival at the nest shows the broad wings and keeps the selected bird on return", async ({
  page,
}) => {
  await page.clock.setFixedTime(697_000);
  await page.goto("/?view=1902.5,1023,8");
  const nest = page.locator('canvas[data-route="schlossstoerche"]');
  await expect.poll(async () => (await paintedSize(nest)).width).toBeGreaterThan(7.5);
  await expect(nest).toHaveAccessibleName("Klappern auf dem Schlossdach");
  await nest.focus();
  await page.clock.setFixedTime(700_000);
  await expect.poll(async () => (await paintedSize(nest)).width).toBeLessThan(6.5);
  await expect(nest).toBeFocused();
  await nest.press("Enter");
  await expect(page).toHaveURL(/#schlossstoerche$/);
});

test("a missing flyby never hides the ordinary actor or its detail", async ({ page }) => {
  let failed = false;
  await page.route("**/schlossstoerche/flyby.rgba.webp", (req) => {
    failed = true;
    return req.abort();
  });
  await page.clock.setFixedTime(697_000);
  await page.goto("/?view=1902.5,1023,8");
  const nest = page.locator('canvas[data-route="schlossstoerche"]');
  await page.waitForLoadState("networkidle");
  expect(failed).toBe(true);
  expect(await painted(nest)).toBe(true);
  const ordinary = await picture(nest);
  expect((await paintedSize(nest)).density).toBeCloseTo(12);
  await page.clock.setFixedTime(698_000);
  await expect.poll(() => picture(nest)).not.toBe(ordinary);
  await expect(page.locator(".scene-errors")).toBeEmpty();
});

test("the two neighbours before school use no reaction art until the flight approaches", async ({
  page,
}) => {
  const sheets: string[] = [];
  page.on("request", (req) => {
    if (/atlas-residents\/art\/\d+r-\d+\.rgba\.webp/.test(req.url())) sheets.push(req.url());
  });
  await page.clock.setFixedTime(660_000);
  await page.goto("/?view=3448,927,5");
  await page.waitForLoadState("networkidle");
  const sweeper = page.locator('canvas.atlas-resident[data-x="3513.75"]');
  const photographer = page.locator('canvas.atlas-resident[data-x="3383"]');
  await expect(sweeper).toBeInViewport();
  await expect(photographer).toBeInViewport();
  expect(sheets).toHaveLength(0);
  await page.clock.setFixedTime(671_000);
  await expect.poll(() => sheets.length).toBe(2);
  await expect(photographer).not.toHaveAttribute("data-cue");
  await page.clock.setFixedTime(677_400);
  await expect(sweeper).toHaveAttribute("data-cue", "lookup");
  await expect(photographer).toHaveAttribute("data-cue", "wave");
  await page.clock.setFixedTime(684_000);
  await expect(photographer).not.toHaveAttribute("data-cue");
  await expect(sweeper).not.toHaveAttribute("data-cue");
  expect(sheets).toHaveLength(2);
});
