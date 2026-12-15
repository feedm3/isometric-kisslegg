import { setTimeout as wait } from "node:timers/promises";
import { devices, expect, test } from "@playwright/test";

test.use({
  ...devices["Pixel 7"],
  viewport: { width: 418, height: 803 },
  launchOptions: { args: ["--force-gpu-mem-available-mb=64"] },
});

test("regional terrain stays painted in the frames presented during repeated pinches", async ({
  page,
  context,
}, info) => {
  test.setTimeout(90_000);
  const began = Date.now();
  const cdp = await context.newCDPSession(page);
  await cdp.send("Emulation.setCPUThrottlingRate", { rate: 4 });
  await cdp.send("Network.enable");
  await cdp.send("Network.emulateNetworkConditions", {
    offline: false,
    latency: 150,
    downloadThroughput: 750000,
    uploadThroughput: 250000,
  });
  await page.goto("/?view=2450,3000,-2.75", { waitUntil: "domcontentloaded" });
  const overview = page.locator(".leaflet-overview-pane img").first();
  await overview.evaluate((image: HTMLImageElement) => image.decode());
  await page.locator(".leaflet-tile-loaded img").first().waitFor();
  await wait(500);
  const map = page.locator(".map-canvas");
  const box = await map.boundingBox();
  if (!box) throw Error("Missing map viewport");
  const background = await map.evaluate((node) =>
    getComputedStyle(node).backgroundColor.match(/\d+/g)?.map(Number),
  );
  if (!background || background.length < 3) throw Error("Missing map background color");
  const cx = box.x + box.width * 0.49;
  const cy = box.y + box.height * 0.43;
  const touch = (type: "touchStart" | "touchMove" | "touchEnd", radius = 0) =>
    cdp.send("Input.dispatchTouchEvent", {
      type,
      touchPoints: radius
        ? [-1, 1].map((s, i) => ({ x: cx + s * radius, y: cy + s * radius * 0.25, id: i + 1 }))
        : [],
    });
  const frames: string[] = [];
  cdp.on("Page.screencastFrame", ({ data, sessionId }) => {
    frames.push(data);
    void cdp.send("Page.screencastFrameAck", { sessionId }).catch(() => {});
  });
  // Capture presented frames. Reading DOM visibility or taking a screenshot
  // after touchend misses a compositor tile that was absent for a single frame.
  // Half the viewport size is ample for the 64 × 32 sample below. Full-size
  // frames came to 400 MB a run, and decoding them outlasted the test on a
  // two-core runner.
  await cdp.send("Page.startScreencast", {
    format: "png",
    maxWidth: 209,
    maxHeight: 402,
    everyNthFrame: 1,
  });
  await wait(180);
  const sequence = [
    [22, 130],
    [24, 96],
    [110, 56],
    [50, 83],
    [135, 22],
    [85, 32],
  ];
  const start = await overview.boundingBox();
  let largest = 0;
  for (const [from, to] of [...sequence, ...sequence]) {
    await touch("touchStart", from);
    for (let step = 1; step <= 9; step++) {
      await touch("touchMove", from * (to / from) ** (step / 9));
      await wait(15);
    }
    await touch("touchEnd");
    await wait(275);
    largest = Math.max(largest, (await overview.boundingBox())?.width ?? 0);
  }
  await wait(350);
  await cdp.send("Page.stopScreencast");
  const pinched = Date.now();
  expect(largest).toBeGreaterThan((start?.width ?? Infinity) * 3);
  expect(frames.length).toBeGreaterThan(12);

  // The central strip is over Kißlegg throughout this route. The sky outside
  // the illustrated footprint can legitimately be blue on the opening frame.
  // The throttled page would keep animating and compete with the reader for the processor.
  const version = await page.locator(".atlas-version").textContent();
  const viewport = page.viewportSize();
  if (!viewport) throw Error("Missing viewport size");
  await page.close();
  const reader = await context.newPage();
  let peak = 0;
  let worst = "";
  for (let index = 0; index < frames.length; index += 16) {
    const scores = await reader.evaluate(
      async ({ batch, box, background, viewport }) => {
        const canvas = document.createElement("canvas");
        canvas.width = 64;
        canvas.height = 32;
        const ctx = canvas.getContext("2d", { willReadFrequently: true });
        if (!ctx) throw Error("Missing capture decoder");
        const scores = [];
        for (const data of batch) {
          const image = new Image();
          image.src = `data:image/png;base64,${data}`;
          await image.decode();
          const sx = image.naturalWidth / viewport.width;
          const sy = image.naturalHeight / viewport.height;
          ctx.drawImage(
            image,
            (box.x + box.width * 0.2) * sx,
            (box.y + box.height * 0.42) * sy,
            box.width * 0.6 * sx,
            box.height * 0.2 * sy,
            0,
            0,
            64,
            32,
          );
          const pixels = ctx.getImageData(0, 0, 64, 32).data;
          let blank = 0;
          for (let i = 0; i < pixels.length; i += 4) {
            if (
              Math.abs(pixels[i] - background[0]) < 6 &&
              Math.abs(pixels[i + 1] - background[1]) < 6 &&
              Math.abs(pixels[i + 2] - background[2]) < 6
            )
              blank++;
          }
          scores.push(blank / (64 * 32));
        }
        return scores;
      },
      { batch: frames.slice(index, index + 16), box, background, viewport },
    );
    const maximum = Math.max(...scores);
    if (maximum > peak) {
      peak = maximum;
      worst = frames[index + scores.indexOf(maximum)];
    }
  }
  console.log("Pinch replay", version, {
    frames: frames.length,
    peak,
    pinchSeconds: (pinched - began) / 1000,
    readSeconds: (Date.now() - pinched) / 1000,
  });
  if (peak >= 0.1)
    await info.attach("missing-terrain", {
      body: Buffer.from(worst, "base64"),
      contentType: "image/png",
    });
  expect(peak, `Peak blank terrain across ${frames.length} presented frames`).toBeLessThan(0.1);
});
