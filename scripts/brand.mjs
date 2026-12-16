import { spawn } from "node:child_process";
import { once } from "node:events";
import { readFile, writeFile } from "node:fs/promises";
import { chromium } from "@playwright/test";

// Draw the raster icons from the emblem and photograph the fresh export for
// link previews. Run `pnpm build` first, then build again to publish the result.
const brand = "public/map/brand";
const emblem = await readFile(`${brand}/icon.svg`, "utf8");
const preview = spawn(process.execPath, ["scripts/preview.mjs"], {
  env: { ...process.env, ATLAS_PREVIEW_PORT: "0" },
  stdio: ["ignore", "pipe", "inherit"],
});
let browser;
try {
  const [message] = await once(preview.stdout, "data");
  const url = message.toString().trim().split(" ").at(-1);
  browser = await chromium.launch({ channel: process.env.PLAYWRIGHT_CHROME_CHANNEL || undefined });
  const icon = async (size, background) => {
    const page = await browser.newPage({ viewport: { width: size, height: size } });
    // Home-screen icons fill their square. The launcher rounds the corners.
    const art = background ? emblem.replace(/ rx="\d+"/, "") : emblem;
    await page.setContent(
      `<style>html, body { margin: 0; background: transparent } svg { display: block; width: ${size}px; height: ${size}px }</style>${art}`,
    );
    const png = await page.screenshot({ omitBackground: !background });
    await page.close();
    return png;
  };
  await writeFile(`${brand}/icon-192.png`, await icon(192, false));
  await writeFile(`${brand}/icon-512.png`, await icon(512, false));
  await writeFile(`${brand}/apple-touch-icon.png`, await icon(180, true));
  // Crawlers and feed readers ask for /favicon.ico whatever the document links.
  const small = await icon(48, false);
  const directory = Buffer.alloc(22);
  directory.writeUInt16LE(1, 2);
  directory.writeUInt16LE(1, 4);
  directory.writeUInt8(48, 6);
  directory.writeUInt8(48, 7);
  directory.writeUInt16LE(1, 10);
  directory.writeUInt16LE(32, 12);
  directory.writeUInt32LE(small.length, 14);
  directory.writeUInt32LE(22, 18);
  await writeFile("public/favicon.ico", Buffer.concat([directory, small]));

  // Keep the palace, market and church together even in a square centre crop.
  const page = await browser.newPage({
    viewport: { width: 1200, height: 630 },
    deviceScaleFactor: 2,
    reducedMotion: "reduce",
  });
  await page.clock.setFixedTime(new Date("2026-01-01T10:00:10Z"));
  await page.goto(`${url}/?view=1850,1235,2.75`);
  await page.addStyleTag({
    content: `
      .masthead, .guide, .map-frame > :not(.map-canvas),
      .leaflet-marker-pane, .leaflet-tooltip-pane { display: none !important; }
    `,
  });
  const map = page.locator(".map-canvas");
  await map.locator(".leaflet-tile-loaded").first().waitFor();
  await map.locator(".party-guest").first().waitFor({ state: "attached" });
  await page.waitForLoadState("networkidle");
  const large = await map.screenshot();
  await page.goto("about:blank");
  const jpeg = await page.evaluate(async (base64) => {
    const image = new Image();
    image.src = `data:image/png;base64,${base64}`;
    await image.decode();
    const canvas = document.createElement("canvas");
    canvas.width = 1200;
    canvas.height = 630;
    const context = canvas.getContext("2d");
    context.imageSmoothingQuality = "high";
    context.drawImage(image, 0, 0, 1200, 630);
    return canvas.toDataURL("image/jpeg", 0.9).split(",")[1];
  }, large.toString("base64"));
  await writeFile(`${brand}/share.jpg`, Buffer.from(jpeg, "base64"));
} finally {
  await browser?.close();
  preview.kill();
}
