import { spawn } from "node:child_process";
import { once } from "node:events";
import { mkdir, writeFile } from "node:fs/promises";
import { existsSync } from "node:fs";
import { chromium } from "@playwright/test";

// Frame a painted actor in each paused scene. Widths are in CSS pixels at the
// scene's own camera zoom, so a duck and a train can each fill a small thumbnail.
const shots = [
  ["betonwerk", '.works-actor[data-route="fahrmischer"]', 530, undefined, -112],
  ...["feneberg", "netto", "edeka", "aldi"].map((key) => [
    `einkauf-${key}`, `.shopping-actor[data-route="${key}-driver"]`, 190,
  ]),
  ["hotel-yoga", '.venue-actor[data-route^="yoga-"]', 200],
  ["klaeranlage", '.venue-actor[data-route="sample-bottle"]', 155],
  ["strandbad", '.venue-actor[data-route^="swimmer-"]', 130],
  ["schlosspark-spielplatz", '.venue-actor[data-route="swing"]', 165],
  ["pizza-express", '.venue-actor[data-route="punto"]', 148],
  ["einkaufsfahrt", '.venue-actor[data-route="tour-car"]', 165],
  ["parkfest", '.party-guest[data-route="guitar-3"]', 280],
  ["ice", ':nth-child(1 of .train-car[data-route="ice"])', 220],
  ["arverio", ':nth-child(1 of .rural-coach[data-route="arverio"])', 175],
  ["bodo", 'canvas[data-route="bodo"]', 165],
  ["schlosspark-enten", ".pond-duck", 65],
  ["grundschule", '.schoolyard-person[data-route^="climb-"]', 195],
  ["fahrradschule", '.cycling-lesson[data-route^="child-"]', 130],
  ["bikepark-runden", ".bike-rider", 105],
];

const airfieldFile = new URL("../src/data/gliders.json", import.meta.url);
if (existsSync(airfieldFile)) {
  const { default: airfield } = await import(airfieldFile.href, { with: { type: "json" } });
  shots.push(["segelflug", ".sailplane", 435, `?view=${airfield.point.join(",")},6`]);
  for (const { id, name } of airfield.fleet) {
    shots.push([id, `.sailplane[data-model="${name}"]`, 122]);
  }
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
  for (const [id, selector, width, view, offsetY = 0] of shots) {
    if (process.argv.length > 2 && !process.argv.slice(2).includes(id)) continue;
    const page = await browser.newPage({
      viewport: { width: 1400, height: 900 },
      deviceScaleFactor: 3,
      reducedMotion: "reduce",
    });
    await page.goto(`${url}/${view || `#${id}`}`);
    const actors = page.locator(selector);
    await actors.first().waitFor({ state: "attached" });
    await page.waitForLoadState("networkidle");
    const frame = await page.waitForFunction(
      ({ selector, width, offsetY }) => {
        const nodes = [...document.querySelectorAll(selector)];
        const map = document.querySelector(".map-canvas").getBoundingClientRect();
        const cx = map.left + map.width / 2;
        const cy = map.top + map.height / 2;
        const height = Math.round((width * 48) / 68);
        const candidates = nodes
          .filter((actor) => {
            if (!actor.checkVisibility({ opacityProperty: true, visibilityProperty: true }))
              return false;
            const rect = actor.getBoundingClientRect();
            if (
              rect.right < map.left ||
              rect.left > map.right ||
              rect.bottom < map.top ||
              rect.top > map.bottom
            )
              return false;
            const pixels = actor
              .getContext("2d")
              .getImageData(0, 0, actor.width, actor.height).data;
            return pixels.some((channel, index) => index % 4 === 3 && channel > 0);
          })
          .map((node) => {
            const rect = node.getBoundingClientRect();
            return { x: rect.x + rect.width / 2, y: rect.y + rect.height / 2 };
          });
        candidates.sort((a, b) => Math.hypot(a.x - cx, a.y - cy) - Math.hypot(b.x - cx, b.y - cy));
        if (!candidates.length) return null;
        const [actor] = candidates;
        return {
          x: Math.round(Math.max(map.left, Math.min(map.right - width, actor.x - width / 2))),
          y: Math.round(Math.max(map.top, Math.min(map.bottom - height, actor.y + offsetY - height / 2))),
          width,
          height,
        };
      },
      { selector, width, offsetY },
    );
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
