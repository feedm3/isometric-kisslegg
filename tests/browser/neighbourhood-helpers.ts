import type { Locator, Page } from "@playwright/test";

// All the games with a camera that should refit on selection and rotation.
export const framedEncounters = [
  "feuerwehr",
  "regenbogen",
  "karottenflitzer",
  "amtsschimmel",
  "loewenmaehne",
  "tubablasen",
  "trockenspringen",
  "ballregen",
  "la-ola",
] as const;

export const residents = "canvas.neighbourhood-resident";
export const car = (id: string) => `canvas.resident-drive[data-route="${id}"]`;

// At the start of the loop the driver's ground anchor is between the feet.
// Aim at the torso so the tap selects immediately, before the next frame.
export async function tapAldiDriver(driver: Locator) {
  const box = await driver.boundingBox();
  if (!box) throw Error("Missing ALDI driver");
  await driver.tap({ position: { x: box.width / 2, y: box.height * 0.3 } });
}

export async function painted(actors: Locator) {
  return actors.evaluateAll((nodes) => {
    const viewport = document.querySelector(".map-canvas")?.getBoundingClientRect();
    if (!viewport) throw Error("Missing map");
    return nodes.some((node) => {
      if (!(node instanceof HTMLCanvasElement) || !node.checkVisibility()) return false;
      const rect = node.getBoundingClientRect();
      if (
        rect.right <= viewport.left ||
        rect.left >= viewport.right ||
        rect.bottom <= viewport.top ||
        rect.top >= viewport.bottom
      )
        return false;
      const pixels = node.getContext("2d")?.getImageData(0, 0, node.width, node.height).data;
      return pixels?.some((value, i) => i % 4 === 3 && value >= 200);
    });
  });
}

export async function stopTime(page: Page) {
  const epoch = new Date("2026-12-03T08:00:00Z");
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.install({ time: epoch });
  await page.clock.pauseAt(new Date(+epoch + 1000));
}

export async function toggleMotion(page: Page) {
  await page.getByRole("button", { name: "Optionen", exact: true }).click();
  await page.getByRole("switch", { name: "Leben auf der Karte" }).click();
  await page.keyboard.press("Escape");
}
