import { spawn } from "node:child_process";
import { once } from "node:events";
import { mkdir, writeFile } from "node:fs/promises";
import { chromium } from "@playwright/test";
import { paintedFrame, sceneShots, shotTime } from "./scene-shots.mjs";

// Keep the optional supermarket captures available for the ambient shopping tours.
const shots = { ...sceneShots };
for (const key of ["feneberg", "netto", "edeka", "aldi"]) {
  shots[`einkauf-${key}`] = {
    selector: `.shopping-actor[data-route="${key}-driver"]`,
    width: 190,
    captureTime: new Date(0), // The driver is walking from the bay to the shop.
  };
}

const preview = spawn(process.execPath, ["scripts/preview.mjs"], {
  env: { ...process.env, ATLAS_PREVIEW_PORT: "0" },
  stdio: ["ignore", "pipe", "inherit"],
});
let browser;
try {
  const [message] = await once(preview.stdout, "data");
  const url = message.toString().trim().split(" ").at(-1);
  browser = await chromium.launch({ channel: process.env.PLAYWRIGHT_CHROME_CHANNEL || undefined });
  await mkdir("public/map/guide", { recursive: true });
  for (const [id, shot] of Object.entries(shots)) {
    if (process.argv.length > 2 && !process.argv.slice(2).includes(id)) continue;
    const page = await browser.newPage({
      viewport: { width: 1400, height: 900 },
      deviceScaleFactor: 3,
      reducedMotion: "reduce",
    });
    await page.clock.setFixedTime(shot.captureTime ?? shotTime);
    await page.goto(`${url}/${shot.view || `#${id}`}`);
    await page.locator(shot.selector).first().waitFor({ state: "attached" });
    await page.waitForLoadState("networkidle");
    const frame = await page.waitForFunction(paintedFrame, shot);
    const clip = await frame.jsonValue();
    await page.waitForLoadState("networkidle");
    const png = await page.screenshot({
      clip,
      style: ".leaflet-marker-pane, .leaflet-tooltip-pane { visibility: hidden }",
    });
    const images = await page.evaluate(async (base64) => {
      const image = new Image();
      image.src = `data:image/png;base64,${base64}`;
      await image.decode();
      return [1, 2, 3].map((density) => {
        const canvas = document.createElement("canvas");
        canvas.width = 68 * density;
        canvas.height = 48 * density;
        const context = canvas.getContext("2d");
        context.imageSmoothingQuality = "high";
        context.drawImage(image, 0, 0, canvas.width, canvas.height);
        return canvas.toDataURL("image/webp", 0.88).split(",")[1];
      });
    }, png.toString("base64"));
    for (const [index, bytes] of images.entries()) {
      await writeFile(`public/map/guide/${id}-${index + 1}.webp`, Buffer.from(bytes, "base64"));
    }
    await page.close();
    console.log(`Captured ${id}`);
  }
} finally {
  await browser?.close();
  preview.kill();
}
