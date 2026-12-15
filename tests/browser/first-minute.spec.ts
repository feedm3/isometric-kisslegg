import { expect, test } from "@playwright/test";
import encounters from "../../src/data/encounters.json";
import party from "../../src/data/party.json";
import station from "../../src/data/station.json";
import { arrival, arrivalLabel } from "../../src/lib/arrival";
import { homeView } from "../../src/lib/home-view";
import { openingRolls, openingScenes } from "../../src/lib/surprise";
import { trains } from "../../src/lib/train-routes";
import { expectSameView, renderedView } from "./map-view";

const epoch = Date.parse("2026-01-01T10:00:00Z");
const ice = trains.find(({ id }) => id === "ice");
if (!ice) throw Error("Missing the ICE");
const wait = arrival(ice.followPoint);
const followScale = Math.SQRT2;

test("a train link shortly before arrival waits where the ICE comes out of the mist", async ({
  page,
}) => {
  const opened = 228;
  const left = wait(opened);
  expect(left).toBeGreaterThan(20);
  expect(left).toBeLessThan(45);
  await page.clock.setFixedTime(epoch + opened * 1000);
  await page.goto("/#ice");
  const caption = page.locator(".drive-follow");
  await expect(caption.locator("strong")).toHaveText("ICE");
  await expect(caption.locator("span")).toHaveText(arrivalLabel(left));
  const pickup = ice.followPoint(opened + left + 0.1);
  if (!pickup) throw Error("The ICE does not arrive");
  await expectSameView(page, { x: pickup[0], y: pickup[1], scale: followScale });

  // The countdown follows the clock and ends when the camera takes over.
  await page.clock.setFixedTime(epoch + (opened + 10) * 1000);
  await expect(caption.locator("span")).toHaveText(arrivalLabel(left - 10));
  await expectSameView(page, { x: pickup[0], y: pickup[1], scale: followScale });
  const following = opened + left + 6;
  await page.clock.setFixedTime(epoch + following * 1000);
  await expect(caption.locator("span")).toHaveText("Wallmusried · Bahnhof Kißlegg");
  const train = ice.followPoint(following);
  if (!train) throw Error("The ICE left again");
  expect(Math.hypot(train[0] - pickup[0], train[1] - pickup[1])).toBeGreaterThan(40);
  await expectSameView(page, { x: train[0], y: train[1], scale: followScale });
});

test("a train link long before arrival counts down at the station", async ({ page }) => {
  const opened = 150;
  const left = wait(opened);
  expect(left).toBeGreaterThan(100);
  await page.clock.setFixedTime(epoch + opened * 1000);
  await page.goto("/#ice");
  await expect(page.locator(".drive-follow span")).toHaveText(arrivalLabel(left));
  await expect(page.locator(".drive-follow span")).toHaveText(/^Kommt in 1:\d\d$/);
  await expectSameView(page, { x: station.point[0], y: station.point[1], scale: followScale });
});

test("the first dice rolls visit crowd-pullers from the scene list", async ({ page }) => {
  await page.clock.setFixedTime(epoch + 40_000);
  await page.goto("/");
  const dice = page.getByRole("button", { name: "Überrasch mich" });
  const visited = new Set<string>();
  for (let roll = 0; roll < openingRolls; roll++) {
    const before = page.url();
    await dice.click();
    await expect(page).not.toHaveURL(before);
    const id = new URL(page.url()).hash.slice(1);
    expect(openingScenes).toContain(id);
    visited.add(id);
  }
  expect(visited.size).toBe(openingRolls);
});

test.describe("on a phone", () => {
  test.use({ viewport: { width: 390, height: 780 }, hasTouch: true, isMobile: true });

  test("the opening shows the palace, the market and a street with life on it", async ({
    page,
  }) => {
    // The quietest moments of the loop in this frame, and its start.
    for (const phase of [0, 480, 610]) {
      await page.clock.install({ time: epoch + phase * 1000 });
      await page.goto("/");
      await expect(page.locator(".leaflet-tile-loaded").first()).toBeVisible();
      const view = await renderedView(page);
      expect(Math.hypot(view.x - homeView.x, view.y - homeView.y)).toBeLessThan(1);
      const frame = await page.evaluate(() => {
        const map = document.querySelector(".map-canvas")?.getBoundingClientRect();
        const tools = document.querySelector(".map-tools")?.getBoundingClientRect();
        if (!map || !tools) throw Error("Map frame missing");
        return {
          left: map.left,
          right: map.right,
          top: map.top,
          bottom: tools.top,
          width: map.width,
          height: map.height,
        };
      });
      const market = encounters.find(({ id }) => id === "apfel-im-hut");
      const storks = encounters.find(({ id }) => id === "schlossstoerche");
      if (!market || !storks) throw Error("Missing landmarks");
      const [left, top, right, bottom] = party.bounds;
      const sights = {
        market: market.point,
        palace: storks.point,
        party: [(left + right) / 2, (top + bottom) / 2],
      };
      for (const [name, [x, y]] of Object.entries(sights)) {
        const screenX = frame.left + frame.width / 2 + (x - view.x) * view.scale;
        const screenY = frame.top + frame.height / 2 + (y - view.y) * view.scale;
        // Clear of the screen edges, the compass and the bottom controls.
        expect(screenX, name).toBeGreaterThan(frame.left + 16);
        expect(screenX, name).toBeLessThan(frame.right - 16);
        expect(screenY, name).toBeGreaterThan(frame.top + 16);
        expect(screenY, name).toBeLessThan(frame.bottom - 16);
      }
      // Within five seconds a walker or a vehicle visibly changes place.
      const moved = await page.evaluate(
        ({ top, bottom }) =>
          new Promise<string | null>((resolve) => {
            const started = performance.now();
            const seen = new Map<Element, number[]>();
            const sample = () => {
              for (const actor of document.querySelectorAll("canvas.walker, canvas.road-vehicle")) {
                const box = actor.getBoundingClientRect();
                const x = box.x + box.width / 2;
                const y = box.y + box.height / 2;
                if (x < 8 || x > innerWidth - 8 || y < top + 8 || y > bottom - 8) continue;
                const first = seen.get(actor);
                if (!first) seen.set(actor, [x, y]);
                else if (Math.hypot(x - first[0], y - first[1]) >= 6)
                  return resolve(actor.className);
              }
              if (performance.now() - started > 5000) resolve(null);
              else requestAnimationFrame(sample);
            };
            sample();
          }),
        frame,
      );
      expect(moved, `nothing moved from second ${phase}`).not.toBeNull();
    }
  });
});
