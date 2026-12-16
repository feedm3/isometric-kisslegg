import { expect, test } from "@playwright/test";
import neighbourhood from "../../src/data/neighbourhood.json";
import drives from "../../src/data/resident-drives.json";
import { WORLD_LOOP_SECONDS } from "../../src/lib/map-clock";
import { car, painted, residents, stopTime, toggleMotion } from "./neighbourhood-helpers";

test("discovered artwork and cars can be opened and dismissed from the keyboard", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  // Exercise the close-up loader on browsers without AbortSignal.any.
  await page.addInitScript(() => Reflect.deleteProperty(AbortSignal, "any"));
  const party = neighbourhood.find((group) => group.id === "gartenfest");
  if (!party) throw Error("Missing garden party");
  await page.goto(`/?view=${party.point.join(",")},6`);
  const guests = page.getByRole("button", { name: party.title, exact: true }).first();
  await expect.poll(() => painted(guests)).toBe(true);
  await page.waitForLoadState("networkidle");
  await guests.focus();
  await page.keyboard.press("Enter");
  await expect(page.locator(".discovery-caption")).toContainText(party.title);
  const dismiss = page.getByRole("button", { name: "Szenentitel schließen" });
  await dismiss.focus();
  await page.keyboard.press("Space");
  await expect(page.locator(".map-canvas")).toBeFocused();
  await expect(page).toHaveURL(/\?view=[^#]+$/);

  const drive = drives[0];
  const parked = Date.parse("2026-01-01T10:00:00Z") + (WORLD_LOOP_SECONDS - drive.phase - 1) * 1000;
  await page.clock.setFixedTime(parked);
  await page.goto(`/?view=${drive.point.join(",")},5`);
  const vehicle = page.getByRole("button", { name: `${drive.title} folgen` });
  await expect.poll(() => painted(vehicle)).toBe(true);
  await vehicle.focus();
  await page.keyboard.press("Space");
  await expect(page.locator(".drive-follow")).toContainText(drive.title);
  await expect(page).toHaveURL(new RegExp(`#${drive.id}$`));
});

test("all hidden garden discoveries have painted artwork, and a distant opening fetches none", async ({
  page,
}) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  const requests: string[] = [];
  page.on("request", (request) => requests.push(new URL(request.url()).pathname));
  await page.goto("/#segelflug");
  await expect(page.locator(".sailplane").first()).toBeAttached();
  await page.waitForLoadState("networkidle");
  expect(requests.filter((path) => /\/map\/(neighbourhood|resident-drive)/.test(path))).toEqual([]);
  const discoveries = neighbourhood.filter((group) => group.discovery);
  expect(discoveries.length).toBeGreaterThanOrEqual(10);
  const sceneList = page.getByRole("list", { name: "Szenen" });
  await expect(sceneList).toBeVisible();
  for (const { id, title } of discoveries) {
    await expect(sceneList.getByText(title, { exact: true })).toHaveCount(0);
    await page.evaluate((id) => {
      location.hash = id;
    }, id);
    const group = page.locator(`${residents}[data-route^="${id}-"]`);
    await expect.poll(() => painted(group), { message: id }).toBe(true);
  }
  expect(requests.some((path) => /\/_atlas\/[a-f0-9]+\/map\/neighbourhood/.test(path))).toBe(true);
  expect(requests.filter((path) => /\/map\/neighbourhood\/[^/]+\/actors\.bin$/.test(path))).toEqual(
    [],
  );
  await page.evaluate(() => {
    location.hash = "segelflug";
  });
  await expect(page.locator(".sailplane:visible").first()).toBeInViewport();
  await expect(page.locator(`${residents}:visible`)).toHaveCount(0);
});

for (const drive of drives) {
  test(`${drive.id} follows the full itinerary through parking stops and visits`, async ({
    page,
  }) => {
    await stopTime(page);
    await page.goto(`/#${drive.id}`);
    const selected = page.locator(car(drive.id));
    const status = page.locator(".drive-follow");
    await expect(status).toHaveText(drive.title);
    await expect
      .poll(async () => {
        await page.clock.runFor(64);
        return painted(selected);
      })
      .toBe(true);
    await expect(selected).toBeInViewport();
    const position = () => selected.evaluate((el: HTMLCanvasElement) => el.style.transform);
    const worldPoint = () =>
      selected.evaluate((el: HTMLCanvasElement) => {
        const t = new DOMMatrix(el.style.transform);
        return [t.e, t.f];
      });
    const origin = await worldPoint();
    await toggleMotion(page);
    // Visit every parking interval, plus moving points on opposite sides of the circuit.
    const after = (local: number) => (local - drive.phase + drive.period) % drive.period;
    const [first, home] = drive.stops;
    const visits = [
      { after: after(home ? first.start / 2 : first.start * 0.25) },
      { after: after(home ? (first.end + home.start) / 2 : first.start * 0.75) },
      ...drive.stops
        .filter((stop) => stop.end - stop.start > 1)
        .map((stop) => ({
          after: after((stop.start + stop.end) / 2),
          stop,
        })),
      { after: drive.period + 0.12 },
    ].sort((a, b) => a.after - b.after);
    let elapsed = 0;
    const visited = new Set<string>();
    for (const visit of visits) {
      const ms = Math.round(visit.after * 1000);
      if (ms > elapsed) {
        await page.clock.fastForward(ms - elapsed);
        elapsed = ms;
      }
      await page.clock.runFor(64);
      elapsed += 64;
      await expect(selected).toBeInViewport();
      await expect(status).toHaveText(drive.title);
      // The clock opens one second into the world cycle. During a visit the
      // driver (or the shop entrance) is in the centre and the car stays put.
      const walk = drive.walking;
      const door = walk?.track.at(-1);
      const local = (1 + elapsed / 1000 + drive.phase) % drive.period;
      const visiting =
        walk && door && local >= walk.start + door[0] && local < walk.start + door[0] + walk.dwell;
      const parkedAt = drive.stops[0].point;
      const shift = visiting ? [door[1] - parkedAt[0], door[2] - parkedAt[1]] : [0, 0];
      const centreError = await selected.evaluate((el, [dx, dy]) => {
        const a = el.getBoundingClientRect();
        const b = document.querySelector(".map-canvas")?.getBoundingClientRect();
        if (!b) throw Error("Missing viewport");
        const scale = a.width / Number.parseFloat(el.style.width);
        return Math.hypot(
          (a.left + a.right - b.left - b.right) / 2 + dx * scale,
          (a.top + a.bottom - b.top - b.bottom) / 2 + dy * scale,
        );
      }, shift);
      expect(centreError).toBeLessThan(12);
      visited.add(await position());
      if ("stop" in visit && visit.stop) {
        const parked = await position();
        await page.clock.runFor(160);
        elapsed += 160;
        expect(await position()).toBe(parked);
        await expect.poll(() => painted(selected)).toBe(true);
      }
    }
    expect(visited.size).toBeGreaterThanOrEqual(2);
    const returned = await worldPoint();
    expect(Math.hypot(returned[0] - origin[0], returned[1] - origin[1])).toBeLessThan(12);
    await page.getByRole("button", { name: "Verfolgung beenden" }).click();
    await expect(status).toHaveCount(0);
    await expect(page).toHaveURL(/\?view=[^#]+$/);
  });
}

test("the garden party recovers in place after its first sheet fails to load", async ({ page }) => {
  await stopTime(page);
  let attempts = 0;
  await page.route("**/map/neighbourhood/gartenfest/actors.rgba.webp", (route) => {
    attempts++;
    return attempts === 1 ? route.fulfill({ status: 503, body: "" }) : route.continue();
  });
  await page.goto("/#gartenfest");
  const error = page.getByText(
    "Die Szene „Gartenfest mit Wimpelkette“ konnte nicht geladen werden.",
  );
  await expect(error).toBeVisible();
  await page.clock.fastForward(31_000);
  await expect
    .poll(() => painted(page.locator(`${residents}[data-route^="gartenfest-"]`)))
    .toBe(true);
  await expect(error).toHaveCount(0);
  expect(attempts).toBe(2);
});

test("a followed car recovers from a temporary download failure while the map is paused", async ({
  page,
}) => {
  await stopTime(page);
  const drive = drives[0];
  let attempts = 0;
  await page.route(`**/map/resident-drive-${drive.id}/actors.bin`, (route) => {
    attempts++;
    return attempts === 1 ? route.fulfill({ status: 503, body: "" }) : route.continue();
  });
  await page.goto(`/#${drive.id}`);
  const error = page.getByText(`Die Fahrt „${drive.title}“ konnte nicht geladen werden.`);
  await expect(error).toBeVisible();
  await page.clock.fastForward(31_000);
  await expect.poll(() => painted(page.locator(car(drive.id)))).toBe(true);
  await expect(error).toHaveCount(0);
  await expect(page.locator(".drive-follow")).toContainText(drive.title);
  expect(attempts).toBe(2);
});

test("the long tour arrives at an already open rural view without a premature route download", async ({
  page,
}) => {
  await stopTime(page);
  const drive = drives.find((d) => d.id === "grosse-landpartie");
  if (!drive) throw Error("Missing long tour");
  const far = drive.camera.reduce((previous, point) => {
    const distance = (sample: number[]) =>
      Math.hypot(sample[1] - drive.point[0], sample[2] - drive.point[1]);
    return distance(point) > distance(previous) ? point : previous;
  });
  const requests: string[] = [];
  const group = `/map/resident-drive-${drive.id}/`;
  page.on("request", (r) => requests.push(r.url()));
  await page.goto(`/?view=${far[1]},${far[2]},5`);
  await page.waitForLoadState("networkidle");
  await page.clock.runFor(1000);
  expect(requests.some((r) => r.includes(group))).toBe(false);
  await toggleMotion(page);
  await page.clock.fastForward((far[0] - drive.phase) * 1000);
  const selected = page.locator(car(drive.id));
  await expect
    .poll(async () => {
      await page.clock.runFor(64);
      return painted(selected);
    })
    .toBe(true);
  expect(requests.some((r) => r.includes(group))).toBe(true);
  await expect(page.locator(".drive-follow")).toHaveCount(0);
});
