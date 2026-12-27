import { spawn } from "node:child_process";
import { once } from "node:events";
import { mkdir, writeFile } from "node:fs/promises";
import { chromium } from "@playwright/test";
import { paintedFrame, sceneShots, shotTime } from "./scene-shots.mjs";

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
  for (const [id, shot] of Object.entries(sceneShots)) {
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
    let png;
    if (id === "hausparty-am-achweg") {
      await page.getByRole("button", { name: "Ins Haus" }).click();
      const cutaway = page.locator(".hausparty-canvas[data-phase]");
      await cutaway.waitFor();
      const box = await cutaway.boundingBox();
      if (!box) throw Error("Missing Achweg cutaway");
      const width = (box.height * 68) / 48;
      png = await page.screenshot({
        clip: { x: box.x + (box.width - width) / 2, y: box.y, width, height: box.height },
      });
    } else {
      png = await page.screenshot({
        clip,
        style: ".leaflet-marker-pane, .leaflet-tooltip-pane { visibility: hidden }",
      });
    }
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
