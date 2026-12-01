import { expect, test } from "@playwright/test";

test("settlement names and places can be hidden independently, including after a camera change", async ({
  page,
}) => {
  await page.goto("/#region");
  const names = page.getByRole("switch", { name: "Ortsnamen" });
  const places = page.getByRole("switch", { name: "Sehenswürdigkeiten & Lokale" });
  await expect(page.locator(".village-pin")).toHaveCount(7);
  await places.click();
  await expect(page.locator(".atlas-pin")).toHaveCount(0);
  for (let i = 0; i < 2; i++)
    await page.getByRole("button", { name: "Vergrößern", exact: true }).click();
  await expect(
    page.locator(".settlement-name").getByText("Rempertshofen", { exact: true }),
  ).toBeInViewport();
  await names.click();
  await expect(page.locator(".village-pin,.settlement-name")).toHaveCount(0);
  await places.click();
  await page.getByRole("button", { name: "Kißlegg – zur Kartenübersicht" }).click();
  await expect(page.locator('.atlas-pin[title="Neues Schloss"]')).toBeInViewport();
  await expect(page.locator(".village-pin,.settlement-name")).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Zur Kreuzung Herrenstraße" })).toHaveCount(0);
});

test("zoom keeps painted scenery visible while replacement tiles are delayed", async ({
  page,
}, info) => {
  await page.goto("/#palace");
  await page.waitForLoadState("networkidle");
  const map = page.locator(".map-canvas");
  const box = await map.boundingBox();
  if (!box) throw Error("Missing viewport");
  const clip = {
    x: Math.floor(box.x + 80),
    y: Math.floor(box.y + 80),
    width: Math.floor(box.width - 160),
    height: Math.floor(box.height - 185),
  };
  let release: () => void = () => {};
  const gate = new Promise<void>((resolve) => {
    release = resolve;
  });
  let waiting = 0;
  await page.route(/\/map\/(?:region\/)?-?\d+\//, async (route) => {
    waiting++;
    await gate;
    await route.continue().catch(() => {});
  });
  try {
    for (let i = 0; i < 2; i++)
      await page.getByRole("button", { name: "Verkleinern", exact: true }).click();
    await expect.poll(() => waiting).toBeGreaterThan(0);
    const shot = await page.screenshot({ clip, path: info.outputPath("zoom-pending.png") });
    const empty = await page.evaluate(async (data) => {
      const bitmap = await createImageBitmap(
        await (await fetch(`data:image/png;base64,${data}`)).blob(),
      );
      const canvas = document.createElement("canvas");
      canvas.width = bitmap.width;
      canvas.height = bitmap.height;
      const ctx = canvas.getContext("2d");
      if (!ctx) throw Error("No 2D context");
      ctx.drawImage(bitmap, 0, 0);
      const pixels = ctx.getImageData(0, 0, canvas.width, canvas.height).data;
      let blank = 0;
      for (let i = 0; i < pixels.length; i += 4)
        if (pixels[i] === 232 && pixels[i + 1] === 236 && pixels[i + 2] === 223) blank++;
      return blank / (canvas.width * canvas.height);
    }, shot.toString("base64"));
    console.log("Unpainted map area during zoom", empty);
    expect(empty).toBeLessThan(0.015);
  } finally {
    release();
  }
});
