import { devices, expect, test } from "@playwright/test";

test.use({ ...devices["Pixel 7"], reducedMotion: "reduce" });

// Ground anchors reviewed against DOP20, in native atlas pixels. Check the
// browser's alignment and an identifying prop on each high-detail figure.
// Prop colours are the painters' tones after the atlas light grade
// (`sun.tones` in scripts/map/sun.py).
const venues = [
  ["bahnsteig-wartezeit", "Mit Rollkoffer und Fahrkarte am Bahnsteig", 943, -84.5, 0x618f86],
  ["musikheim-probenpause", "Mit dem Instrumentenkoffer zur Probe", 7768.75, 3257.75, 0x495861],
  [
    "seniorenzentrum-lesepause",
    "Eine Zeitungspause im Garten des Seniorenzentrums",
    3031.75,
    2099,
    0xe1d2b5,
  ],
  ["ulrichspark-gartenrunde", "Eine Plauderpause am Ulrichspark", 2539.75, 968.5, 0x8f6152],
] as const;

test("travellers, musicians and care-home residents can be found on their surveyed grounds", async ({
  page,
}, testInfo) => {
  // Pin the ICE to its platform so its oversized canvas overlaps the traveller.
  await page.clock.setFixedTime(new Date(0));
  for (const [id, title, x, y, colour] of venues) {
    await page.goto(`/?view=${x},${y},6`);
    const actor = page.getByRole("button", { name: title, exact: true });
    await expect(actor).toBeInViewport();
    await expect(actor).toHaveAttribute("data-density", "12");
    const witness = await actor.evaluate((node: HTMLCanvasElement, propColour: number) => {
      const t = new DOMMatrix(node.style.transform);
      const rgba = node.getContext("2d")?.getImageData(0, 0, node.width, node.height).data;
      if (!rgba) throw Error("Missing high-detail canvas");
      let propPixels = 0;
      for (let i = 0; i < rgba.length; i += 4) {
        const rgb = (rgba[i] << 16) | (rgba[i + 1] << 8) | rgba[i + 2];
        if (rgba[i + 3] === 255 && rgb === propColour) propPixels++;
      }
      return { x: t.e + 5, y: t.f + 8, propPixels };
    }, colour);
    expect(Math.hypot(witness.x - x, witness.y - y)).toBeLessThan(2);
    expect(witness.propPixels).toBeGreaterThan(8);
    if (id === "bahnsteig-wartezeit") {
      // A locator tap insists the target owns the DOM hit box. On the map
      // the nearest painted pixel decides, even through a transparent coach.
      const box = await actor.boundingBox();
      if (!box) throw Error("Missing traveller");
      const point = { x: box.x + box.width / 2, y: box.y + box.height / 2 };
      await expect
        .poll(() =>
          page.evaluate(
            ({ x, y }) => document.elementFromPoint(x, y)?.getAttribute("data-route"),
            point,
          ),
        )
        .toBe("ice");
      await page.touchscreen.tap(point.x, point.y);
    } else await actor.tap();
    await expect(page).toHaveURL(new RegExp(`#${id}$`));
    await expect(page.locator(".discovery-caption")).toContainText(title);
    await page.waitForLoadState("networkidle");
    const screenshot = testInfo.outputPath(`${id}.png`);
    await page.screenshot({ path: screenshot });
    await testInfo.attach(id, { path: screenshot, contentType: "image/png" });
  }
});
