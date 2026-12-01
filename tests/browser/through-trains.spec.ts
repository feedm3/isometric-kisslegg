import { devices, expect, type Page, test } from "@playwright/test";

test("the overview shows moving trains through departure, the map exit and re-entry", async ({
  page,
}) => {
  const started = new Date("2026-01-01T10:00:00Z");
  await page.clock.install({ time: started });
  await page.clock.pauseAt(new Date(+started + 1000));
  const artwork: string[] = [];
  page.on("request", (r) => {
    if (/\/map\/(vehicle-art|railway-art|rail-masks|station)\//.test(r.url()))
      artwork.push(r.url());
  });
  await page.goto("/#region");
  const marker = page.locator('.rail-symbol[data-route="ice"]');
  await expect(marker).toBeInViewport();
  const start = await marker.boundingBox();
  if (!start) throw Error("Missing overview symbol");
  expect(start.width).toBeGreaterThan(13);
  await page.clock.fastForward(140000);
  await expect.poll(async () => (await marker.boundingBox())?.x ?? 0).toBeGreaterThan(start.x + 35);
  await page.clock.fastForward(105000);
  await expect(marker).toBeHidden();
  await page.clock.fastForward(42000);
  await expect(marker).toBeInViewport();
  const next = await marker.boundingBox();
  expect(next?.y).toBeGreaterThan(start.y + 90);
  expect(artwork).toEqual([]);
});

test("following the ICE keeps the countryside consist in view and releases the camera on a drag", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  const started = new Date("2026-01-01T10:00:00Z");
  await page.clock.install({ time: started });
  await page.clock.pauseAt(new Date(+started + 1000));
  await page.goto("/#bahnhof");
  await expect(page.locator("canvas.train-car").first()).toBeVisible();
  const follow = page.getByRole("button", { name: "ICE folgen" });
  await follow.click();
  await expect(follow).toHaveAttribute("aria-pressed", "true");
  await page.getByRole("switch", { name: "Leben auf der Karte" }).click();
  await page.clock.fastForward(108000);
  await page.clock.runFor(450);
  const remote = page.locator('.rural-coach[data-route="ice"]');
  await expect(remote.first()).toBeInViewport();
  await expect(remote.last()).toBeInViewport();
  await expect
    .poll(() =>
      remote.evaluateAll((nodes) =>
        nodes.some((node) => {
          const canvas = node as HTMLCanvasElement;
          const pixels = canvas
            .getContext("2d")
            ?.getImageData(0, 0, canvas.width, canvas.height).data;
          if (!pixels) return false;
          let redStripe = false;
          let lightBody = false;
          for (let i = 0; i < pixels.length; i += 4) {
            if (pixels[i + 3] < 180) continue;
            const [r, g, b] = [pixels[i], pixels[i + 1], pixels[i + 2]];
            redStripe ||= r > g + 45 && r > b + 40;
            lightBody ||= Math.min(r, g, b) > 160 && Math.abs(r - b) < 40;
            if (redStripe && lightBody) return true;
          }
          return false;
        }),
      ),
    )
    .toBe(true);
  await expect(page).toHaveURL(/#bahnhof$/);
  await page.mouse.move(220, 380);
  await page.mouse.down();
  await page.mouse.move(360, 410, { steps: 10 });
  await page.mouse.up();
  await expect(follow).toHaveAttribute("aria-pressed", "false");
});

test.describe("touchscreen train following", () => {
  const { viewport, deviceScaleFactor, isMobile, hasTouch, userAgent } = devices["iPhone 13"];
  test.use({ viewport, deviceScaleFactor, isMobile, hasTouch, userAgent });
  async function playOnPhone(page: Page) {
    await page.getByRole("button", { name: "Orte entdecken" }).click();
    const life = page.getByRole("switch", { name: "Leben auf der Karte" });
    await life.click();
    await expect(life).toBeChecked();
    await page.getByRole("button", { name: "Ortsverzeichnis schließen" }).click();
  }
  test("following resumes when zooming removes the pin beneath the last finger", async ({
    page,
  }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    const start = new Date("2026-01-01T10:00:00Z");
    await page.clock.install({ time: start });
    await page.clock.pauseAt(new Date(+start + 1000));
    await page.goto("/#bahnhof");
    const follow = page.getByRole("button", { name: "ICE folgen" });
    await follow.click();
    const minus = page.getByRole("button", { name: "Verkleinern" });
    for (let i = 0; i < 7; i++) {
      await minus.dispatchEvent("click");
      await page.clock.runFor(64);
    }
    const pin = await page.locator(".village-pin").first().elementHandle();
    if (!pin) throw Error("Missing village pin");
    const backdrop = page.locator('img[src$="/map/overview.webp"]');
    const width = await backdrop.evaluate((el) => el.getBoundingClientRect().width);
    const gesture = await pin.evaluateHandle((pin) => {
      const map = pin.closest(".map-canvas");
      if (!map) throw Error("Pin outside map");
      const contact = (identifier: number, target: Element, x: number) =>
        new Touch({ identifier, target, clientX: x, clientY: 300 });
      const a = contact(1, pin, 130);
      const b = contact(2, map, 200);
      const moved = contact(2, map, 265);
      const send = (target: Element, type: string, touches: Touch[], changedTouches: Touch[]) =>
        target.dispatchEvent(
          new TouchEvent(type, { bubbles: true, cancelable: true, touches, changedTouches }),
        );
      send(pin, "touchstart", [a], [a]);
      send(map, "touchstart", [a, b], [b]);
      send(map, "touchmove", [a, moved], [moved]);
      return {
        liftSecond: () => send(map, "touchend", [a], [moved]),
        liftFirst: () => send(pin, "touchend", [], [a]),
      };
    });
    await page.clock.runFor(64);
    await gesture.evaluate((fingers) => fingers.liftSecond());
    await page.clock.runFor(400);
    expect(await backdrop.evaluate((el) => el.getBoundingClientRect().width)).toBeGreaterThan(
      width * 1.5,
    );
    expect(await pin.evaluate((el) => el.isConnected)).toBe(false);
    await gesture.evaluate((fingers) => fingers.liftFirst());
    await playOnPhone(page);
    const original = await backdrop.evaluate((el) => el.getBoundingClientRect().x);
    await page.clock.fastForward(110000);
    await page.clock.runFor(600);
    expect(
      Math.abs((await backdrop.evaluate((el) => el.getBoundingClientRect().x)) - original),
    ).toBeGreaterThan(30);
    await expect(follow).toHaveAttribute("aria-pressed", "true");
  });
  test("the camera tracks a fast rural ICE smoothly at maximum zoom", async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    const start = new Date("2026-01-01T10:00:00Z");
    await page.clock.install({ time: start });
    await page.clock.pauseAt(new Date(+start + 1000));
    await page.goto("/#bahnhof");
    await page.getByRole("button", { name: "ICE folgen" }).click();
    const plus = page.getByRole("button", { name: "Vergrößern" });
    for (let i = 0; i < 4; i++) {
      await plus.dispatchEvent("click");
      await page.clock.runFor(64);
    }
    await expect(plus).toBeDisabled();
    await playOnPhone(page);
    await page.clock.fastForward(195000);
    await page.clock.runFor(500);
    const backdrop = page.locator('img[src$="/map/overview.webp"]');
    const steps: number[] = [];
    let previous = await backdrop.boundingBox();
    for (let i = 0; i < 20; i++) {
      await page.clock.runFor(48);
      const next = await backdrop.boundingBox();
      if (!previous || !next) throw Error("Missing projected overview");
      steps.push(Math.hypot(next.x - previous.x, next.y - previous.y));
      previous = next;
    }
    expect(steps.reduce((sum, step) => sum + step, 0)).toBeGreaterThan(viewport.width / 2);
    expect(steps.filter((step) => step > 0).length).toBeGreaterThan(12);
    expect(Math.max(...steps)).toBeLessThan(viewport.width / 8);
  });
  test("a held pinch controls the zoom while the ICE is moving", async ({ page }) => {
    const start = new Date("2026-01-01T10:00:00Z");
    await page.clock.install({ time: start });
    await page.clock.pauseAt(new Date(+start + 1000));
    await page.goto("/#bahnhof");
    const follow = page.getByRole("button", { name: "ICE folgen" });
    await follow.click();
    await page.clock.fastForward(32000);
    await page.clock.runFor(400);
    const cdp = await page.context().newCDPSession(page);
    const backdrop = page.locator('img[src$="/map/overview.webp"]');
    const width = () => backdrop.evaluate((el) => el.getBoundingClientRect().width);
    const before = await width();
    const points = (distance: number) => [
      { x: 160 - distance, y: 330 },
      { x: 160 + distance, y: 330 },
    ];
    await cdp.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: points(44) });
    try {
      await cdp.send("Input.dispatchTouchEvent", { type: "touchMove", touchPoints: points(58) });
      await page.clock.runFor(32);
      await cdp.send("Input.dispatchTouchEvent", { type: "touchMove", touchPoints: points(65) });
      await page.clock.runFor(32);
      const held = await width();
      expect(held).toBeGreaterThan(before * 1.35);
      await page.clock.runFor(1050);
      expect(Math.abs((await width()) - held)).toBeLessThan(2);
    } finally {
      await cdp.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });
    }
    await page.clock.runFor(500);
    await expect(follow).toHaveAttribute("aria-pressed", "true");
    expect(await width()).toBeGreaterThan(before * 1.3);
  });
});
