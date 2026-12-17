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
import { loopPosition } from "../src/lib/looping-scene";
import { fitWorldPeriod, WORLD_LOOP_SECONDS } from "../src/lib/map-clock";
import { spritePoses } from "../src/lib/sprite-poses";

async function track(
  folder: string,
  routeId: string,
  manifest: Pick<typeof feneberg | typeof hotel, "routes" | "positionScale">,
) {
  const route = manifest.routes.find((item) => item.id === routeId);
  if (!route) throw new Error(`Missing route ${routeId}`);
  const file = readFileSync(new URL(`../public/map/${folder}/actors.bin`, import.meta.url));
  const poses = new DataView(await spritePoses(new Response(new Uint8Array(file))));
  const { length, phase, offset } = route;
  const period = fitWorldPeriod(route.period);
  const samplePeriod = "samplePeriod" in route ? route.samplePeriod : undefined;
  const timing = { period, phase, length, samplePeriod };
  // Every pedestrian route ends inside the shop or vehicle. An entirely
  // transparent pose is deduplicated onto the same frame throughout the book.
  const hidden = poses.getUint16((offset + length - 1) * 6 + 4, true);
  return {
    period,
    declaredPeriod: route.period,
    at(time: number) {
      const sample = loopPosition(timing, time);
      const frame = Math.floor(sample);
      const first = (offset + frame) * 6;
      const next = (offset + ((frame + 1) % length)) * 6;
      return [0, 2].map((axis) => {
        const a = poses.getInt16(first + axis, true);
        const b = poses.getInt16(next + axis, true);
        return (a + (b - a) * (sample - frame)) / manifest.positionScale;
      });
    },
    walkingAt(time: number) {
      const index = Math.round(loopPosition(timing, time)) % length;
      return poses.getUint16((offset + index) * 6 + 4, true) !== hidden;
    },
    breakpoints() {
      // Anchors interpolate at integer pose steps and visible artwork changes
      // at half steps. These boundaries make each swept interval linear.
      const result = [];
      const halfStep = (samplePeriod ?? period) / length / 2;
      for (let start = -phase * period; start < WORLD_LOOP_SECONDS; start += period) {
        for (let i = 0; i < length * 2; i++) {
          const time = start + i * halfStep;
          if (0 < time && time < WORLD_LOOP_SECONDS) result.push(time);
        }
      }
      return result;
    },
  };
}

type Track = Awaited<ReturnType<typeof track>>;

function sweptClearance(a: Track, b: Track, first: number, last: number) {
  function difference(time: number) {
    const [x, y] = a.at(time);
    const [otherX, otherY] = b.at(time);
    // Undo the atlas's ground projection on the level forecourt.
    return [(x - otherX) / 3.8, (y - otherY) / (3.8 * Math.sin((38 * Math.PI) / 180))];
  }
  const [x, y] = difference(first);
  const [endX, endY] = difference(last);
  const dx = endX - x;
  const dy = endY - y;
  const fraction = Math.max(0, Math.min(1, -(x * dx + y * dy) / (dx * dx + dy * dy || 1)));
  return Math.hypot(x + fraction * dx, y + fraction * dy);
}

test("the two EDEKA tours take turns in the same bay", async () => {
  const local = await track("besorgung-edeka", "besorgung-edeka-car", edekaTour);
  const returning = await track("besorgung-netto", "besorgung-netto-car", nettoTour);
  // Centre of the reserved EDEKA bay in native pixels.
  const [x, y] = [4953.5, 1190.25];
  const parked = (car: Track, t: number) => {
    const [u, v] = car.at(t);
    return Math.hypot(x - u, y - v) < 1;
  };
  let first = 0;
  let second = 0;
  for (let tick = 0; tick < WORLD_LOOP_SECONDS * 8; tick++) {
    const t = tick / 8;
    const atShop = parked(local, t);
    const onWayHome = parked(returning, t);
    if (atShop) first++;
    if (onWayHome) second++;
    if (atShop || onWayHome)
      expect(sweptClearance(local, returning, t, t + 1 / 8)).toBeGreaterThan(4.8);
  }
  expect(first / 8).toBeGreaterThan(3 * 60);
  expect(second / 8).toBeGreaterThan(60);
});

const visits = [
  ["feneberg", "einkaufsfahrt", "tour-car", feneberg, hotel],
  ["aldi", "besorgung-aldi", "besorgung-aldi-car", aldi, aldiTour],
  ["netto", "besorgung-netto", "besorgung-netto-car", netto, nettoTour],
  ["edeka", "besorgung-netto", "besorgung-netto-car", edeka, nettoTour],
  ["edeka", "besorgung-edeka", "besorgung-edeka-car", edeka, edekaTour],
] as const;
for (const [shop, folder, car, forecourt, trip] of visits) {
  test(`both customers clear the shared aisle at ${shop} on every ${folder} trip`, async () => {
    const guest = await track(folder, car, trip);
    const local = await track(`shopping-${shop}`, `${shop}-customer-car`, forecourt);
    expect(guest.period).toBe(guest.declaredPeriod);
    expect(local.period).toBe(local.declaredPeriod);
    const guestOnFoot = await track(folder, `${folder}-driver`, trip);
    const localOnFoot = await track(`shopping-${shop}`, `${shop}-driver`, forecourt);
    let carSeparation = Infinity;
    let pedestrianSeparation = Infinity;
    for (let t = 0; t < WORLD_LOOP_SECONDS; t += 1 / 8) {
      const end = t + 1 / 8;
      carSeparation = Math.min(carSeparation, sweptClearance(guest, local, t, end));
      if (guestOnFoot.walkingAt(t) || guestOnFoot.walkingAt(end)) {
        pedestrianSeparation = Math.min(
          pedestrianSeparation,
          sweptClearance(guestOnFoot, local, t, end),
        );
      }
      if (localOnFoot.walkingAt(t) || localOnFoot.walkingAt(end)) {
        pedestrianSeparation = Math.min(
          pedestrianSeparation,
          sweptClearance(localOnFoot, guest, t, end),
        );
      }
    }
    // The bounding circle contains the entire 4.4 × 1.84 m body at every heading.
    const carRadius = Math.hypot(2.2, 0.92);
    expect(carSeparation).toBeGreaterThan(2 * carRadius);
    expect(pedestrianSeparation).toBeGreaterThan(carRadius + 0.35);
  });

  test(`all three pedestrians have room to walk at ${shop} with ${folder} throughout the world loop`, async () => {
    const walking = await Promise.all([
      track(folder, `${folder}-driver`, trip),
      track(`shopping-${shop}`, `${shop}-driver`, forecourt),
      track(`shopping-${shop}`, `${shop}-shopper`, forecourt),
    ]);
    expect(walking[2].period).toBe(walking[2].declaredPeriod);
    const cars = await Promise.all([
      track(folder, car, trip),
      track(`shopping-${shop}`, `${shop}-customer-car`, forecourt),
    ]);
    const boundaries = [
      0,
      ...walking.flatMap((actor) => actor.breakpoints()),
      ...cars.flatMap((actor) => actor.breakpoints()),
      WORLD_LOOP_SECONDS,
    ];
    boundaries.sort((a, b) => a - b);
    const totalOnFoot = [0, 0, 0];
    const closest = [Infinity, Infinity, Infinity];
    let shopperToCar = Infinity;
    const pairs = [
      [0, 1],
      [0, 2],
      [1, 2],
    ];
    for (let i = 1; i < boundaries.length; i++) {
      const first = boundaries[i - 1];
      const last = boundaries[i];
      const duration = last - first;
      if (duration < 1e-8) continue;
      const visible = walking.map((actor) => actor.walkingAt(first + duration / 2));
      for (const [index, isVisible] of visible.entries()) {
        if (isVisible) totalOnFoot[index] += duration;
      }
      for (const [index, [a, b]] of pairs.entries()) {
        if (!visible[a] || !visible[b]) continue;
        closest[index] = Math.min(
          closest[index],
          sweptClearance(walking[a], walking[b], first + 1e-9, last - 1e-9),
        );
      }
      if (visible[2]) {
        for (const vehicle of cars) {
          shopperToCar = Math.min(
            shopperToCar,
            sweptClearance(walking[2], vehicle, first + 1e-9, last - 1e-9),
          );
        }
      }
    }
    for (const duration of totalOnFoot) expect(duration).toBeGreaterThan(5);
    for (const clearance of closest) expect(clearance).toBeGreaterThan(0.7);
    expect(shopperToCar).toBeGreaterThan(Math.hypot(2.2, 0.92) + 0.35);
  });
}
