import { devices, expect, test } from "@playwright/test";
import site from "../../src/data/achweg.json";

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
  await expect(party).toHaveAttribute("data-overhead", "true");
  await expect(page.getByRole("button", { name: "Ins Haus" })).toHaveCount(0);
  await expect(page.getByRole("dialog", { name: "Hausparty am Achweg" })).toHaveCount(0);
  const bytes = await party.evaluate((node: HTMLCanvasElement) => node.width * node.height * 4);
  expect(bytes).toBeLessThan(1024 * 1024);
  // Check visible colour changes specifically inside the room, not merely a
  // changing time attribute, flickering window glazes or moving map traffic.
  const pose = () =>
    party.evaluate(
      (node: HTMLCanvasElement, { overhead, bounds }) => {
        const density = node.width / (bounds[2] - bounds[0]);
        const along = overhead.map(([x, y]) => [
          (x - bounds[0]) * density,
          (y - bounds[1]) * density,
        ]);
        const left = Math.floor(Math.min(...along.map(([x]) => x)));
        const top = Math.floor(Math.min(...along.map(([, y]) => y)));
        const width = Math.ceil(Math.max(...along.map(([x]) => x))) - left;
        const height = Math.ceil(Math.max(...along.map(([, y]) => y))) - top;
        const ctx = node.getContext("2d");
        if (!ctx) throw Error("No 2D context");
        return Array.from(ctx.getImageData(left, top, width, height).data);
      },
      { overhead: site.overhead, bounds: site.partyBounds },
    );
  const first = await pose();
  await page.clock.setFixedTime(new Date(457_250));
  await expect(party).toHaveAttribute("data-phase", "457.25");
  const second = await pose();
  let active = 0;
  let changed = 0;
  for (let i = 0; i < first.length; i += 4) {
    if (first[i + 3] < 240 || second[i + 3] < 240) continue;
    active++;
    if (
      Math.abs(first[i] - second[i]) +
        Math.abs(first[i + 1] - second[i + 1]) +
        Math.abs(first[i + 2] - second[i + 2]) >
      55
    )
      changed++;
  }
  expect(active).toBeGreaterThan(10_000);
  expect(changed / active, "1.25 seconds should produce a distinct visible pose").toBeGreaterThan(
    0.055,
  );

  // The atlas's own motion switch also stops the party, without a local clock.
  await page.getByRole("button", { name: "Optionen" }).click();
  await page.getByRole("switch", { name: "Leben auf der Karte" }).click();
  await page.clock.setFixedTime(new Date(480_000));
  await expect(party).toHaveAttribute("data-phase", "457.25");
  expect(await pose()).toEqual(second);
  await page.getByRole("button", { name: "Verkleinern", exact: true }).click();
  await expect(party).toHaveAttribute("data-overhead", "false");
});
