import { readFileSync } from "node:fs";
import { expect, test } from "vitest";
import drives from "../src/data/resident-drives.json";
import { residentJourney, venueJourney } from "../src/lib/journey";
import type { LoopManifest } from "../src/lib/looping-scene";
import { WORLD_LOOP_SECONDS } from "../src/lib/map-clock";
import { spritePoses } from "../src/lib/sprite-poses";

for (const name of [
  "pizza-express",
  "einkaufsfahrt",
  "besorgung-aldi",
  "besorgung-edeka",
  "besorgung-netto",
  "shopping-aldi",
  "shopping-edeka",
  "shopping-netto",
  "shopping-feneberg",
]) {
  test(`${name} follows the actual driver, keeps the entrance in view and returns with the car`, async () => {
    const path = name.startsWith("shopping-") ? name : `venues/${name}`;
    const manifest: LoopManifest = JSON.parse(readFileSync(`src/data/${path}.json`, "utf8"));
    const driver = manifest.routes.find((r) => r.id.endsWith("-driver"));
    const car = manifest.routes.find((r) => r.id.endsWith("-car") || r.id === "punto");
    if (!driver || !car) throw new Error("Missing driver pair");
    const poses = new DataView(
      await spritePoses(
        new Response(new Uint8Array(readFileSync(`public/map/${name}/actors.bin`))),
      ),
    );
    const frame = (i: number) => poses.getUint16(i * 6 + 4, true);
    const blank = frame(driver.offset + driver.length - 1);
    const selected = venueJourney(name, car.id);
    const onFoot = venueJourney(name, driver.id);
    if (!selected || !onFoot) throw new Error("Unselectable trip");
    for (const other of manifest.routes.filter(
      (r) => r.id.endsWith("-shopper") || r.id.endsWith("-recipient"),
    )) {
      expect(venueJourney(name, other.id)).toBeUndefined();
    }
    const statuses = new Set<string>();
    let shoppingSeconds = 0;
    let maxStep = 0;
    let footError = 0;
    let carError = 0;
    let last = selected.pointAt(WORLD_LOOP_SECONDS - 1 / 8);
    for (let i = 0; i < WORLD_LOOP_SECONDS * 8; i++) {
      const elapsed = i / 8;
      const { point, status } = selected.storyAt(elapsed);
      statuses.add(status);
      if (status === "Im Laden") shoppingSeconds += 1 / 8;
      maxStep = Math.max(maxStep, Math.hypot(point[0] - last[0], point[1] - last[1]));
      last = point;
      const t = (elapsed + driver.phase * driver.period) % driver.period;
      const pose = Math.min(driver.length - 1, Math.round(t * 8));
      const error = (index: number) =>
        Math.hypot(
          point[0] - poses.getInt16(index * 6, true) / manifest.positionScale,
          point[1] - poses.getInt16(index * 6 + 2, true) / manifest.positionScale,
        );
      if (frame(driver.offset + pose) !== blank)
        footError = Math.max(footError, error(driver.offset + pose));
      // Check moving car poses independently of the camera's stage metadata.
      // During the final half-second of braking the view eases to the driver's side.
      if (
        pose > 4 &&
        pose < car.length - 4 &&
        frame(driver.offset + pose - 4) === blank &&
        frame(driver.offset + pose + 4) === blank &&
        poses.getUint32((car.offset + pose - 1) * 6) !==
          poses.getUint32((car.offset + pose + 1) * 6)
      )
        carError = Math.max(carError, error(car.offset + pose));
    }
    expect(maxStep).toBeLessThan(7);
    expect(footError).toBeLessThan(0.5);
    expect(carError).toBeLessThan(0.5);
    if (name === "pizza-express") expect(statuses.has("Pizzaübergabe")).toBe(true);
    else expect(shoppingSeconds).toBeGreaterThanOrEqual(name.startsWith("shopping-") ? 19 : 20);
    expect(statuses.has("Zurück zum Auto")).toBe(true);
    expect(statuses.has("Rückfahrt")).toBe(true);
    expect(onFoot.storyAt(550).actor).toBe(`${name}/actors:${car.id}`);
  });
}

test("the pizza round reaches two Kißlegg doorsteps and stays active until the last half minute", () => {
  const trip = venueJourney("pizza-express");
  if (!trip) throw new Error("Missing pizza tour");
  const stops = [];
  let previous = "";
  let parked = 0;
  for (let second = 0; second < WORLD_LOOP_SECONDS; second++) {
    const { point, status } = trip.storyAt(second);
    if (status === "Pizzaübergabe" && status !== previous) stops.push(point);
    if (status === "Zurück an der Pizzeria") parked++;
    previous = status;
  }
  expect(stops).toHaveLength(2);
  // Projected frontages on Herrenstraße and Löhleweg, well north of Zaisenhofen.
  for (const [i, x, y] of [
    [0, 2505, 1112],
    [1, 2867, 1183],
  ]) {
    expect(Math.hypot(stops[i][0] - x, stops[i][1] - y)).toBeLessThan(5);
  }
  expect(parked).toBeLessThan(30);
  expect(trip.storyAt(690).status).toBe("Rückfahrt");
  const [x, y] = trip.pointAt(719.99);
  const [nx, ny] = trip.pointAt(0.01);
  expect(Math.hypot(nx - x, ny - y)).toBeLessThan(0.5);
});

test("the neighbourhood camera waits at the shop door and shows the guest at the garden party", () => {
  for (const drive of drives) {
    const walk = drive.walking;
    if (!walk) continue;
    const journey = residentJourney(drive);
    if (!("storyAt" in journey)) throw Error("Missing neighbourhood journey");
    const [duration, x, y] = walk.track[walk.track.length - 1];
    const start = walk.start - drive.phase;
    const visit = journey.storyAt(start + duration + walk.dwell / 2);
    expect(visit.point).toEqual([x, y]);
    expect(!!visit.actor).toBe(walk.outside);
    expect(journey.storyAt(start + duration * 1.5 + walk.dwell).status).toBe("Zurück zum Auto");
    expect(journey.storyAt(start + 2 * duration + walk.dwell + 2).actor).toBe(
      `resident-drive-${drive.id}/actors:${drive.id}`,
    );
  }
});
