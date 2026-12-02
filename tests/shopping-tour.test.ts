import { readFileSync } from "node:fs";
import { expect, test } from "vitest";
import aldi from "../src/data/shopping-aldi.json";
import edeka from "../src/data/shopping-edeka.json";
import feneberg from "../src/data/shopping-feneberg.json";
import netto from "../src/data/shopping-netto.json";
import aldiTour from "../src/data/venues/besorgung-aldi.json";
import edekaTour from "../src/data/venues/besorgung-edeka.json";
import nettoTour from "../src/data/venues/besorgung-netto.json";
import hotel from "../src/data/venues/einkaufsfahrt.json";
import { spritePoses } from "../src/lib/sprite-poses";

async function track(folder: string, routeId: string, manifest: typeof feneberg | typeof hotel) {
  const route = manifest.routes.find((item) => item.id === routeId);
  if (!route) throw new Error(`Missing route ${routeId}`);
  const file = readFileSync(new URL(`../public/map/${folder}/actors.bin`, import.meta.url));
  const poses = new DataView(await spritePoses(new Response(new Uint8Array(file))));
  const { period, length, phase, offset } = route;
  return {
    period,
    at(time: number) {
      const sample = ((time / period + phase) % 1) * length;
      const frame = Math.floor(sample);
      const first = (offset + frame) * 6;
      const next = (offset + ((frame + 1) % length)) * 6;
      return [0, 2].map((axis) => {
        const a = poses.getInt16(first + axis, true);
        const b = poses.getInt16(next + axis, true);
        return (a + (b - a) * (sample - frame)) / manifest.positionScale;
      });
    },
  };
}
const visits = [
  ["feneberg", "einkaufsfahrt", "tour-car", feneberg, hotel],
  ["aldi", "besorgung-aldi", "besorgung-aldi-car", aldi, aldiTour],
  ["netto", "besorgung-netto", "besorgung-netto-car", netto, nettoTour],
  ["edeka", "besorgung-edeka", "besorgung-edeka-car", edeka, edekaTour],
] as const;
for (const [shop, folder, car, forecourt, trip] of visits) {
  test(`both customers clear the shared aisle at ${shop} on every trip`, async () => {
    const guest = await track(folder, car, trip);
    const local = await track(`shopping-${shop}`, `${shop}-customer-car`, forecourt);
    expect(guest.period / local.period).toBeCloseTo(Math.round(guest.period / local.period), 8);
    const guestOnFoot = await track(folder, `${folder}-driver`, trip);
    const localOnFoot = await track(`shopping-${shop}`, `${shop}-driver`, forecourt);
    function metres([x, y]: number[], [otherX, otherY]: number[]) {
      // Undo the atlas's ground projection on the level forecourt.
      return Math.hypot((x - otherX) / 3.8, (y - otherY) / (3.8 * Math.sin((38 * Math.PI) / 180)));
    }
    let carSeparation = Infinity;
    let pedestrianSeparation = Infinity;
    for (let t = 0; t < guest.period; t += 1 / 24) {
      const guestCar = guest.at(t);
      const localCar = local.at(t);
      carSeparation = Math.min(carSeparation, metres(guestCar, localCar));
      pedestrianSeparation = Math.min(
        pedestrianSeparation,
        metres(guestOnFoot.at(t), localCar),
        metres(localOnFoot.at(t), guestCar),
      );
    }
    // The bounding circle contains the entire 4.4 × 1.84 m body at every heading.
    const carRadius = Math.hypot(2.2, 0.92);
    expect(carSeparation).toBeGreaterThan(2 * carRadius);
    expect(pedestrianSeparation).toBeGreaterThan(carRadius + 0.35);
  });
}
