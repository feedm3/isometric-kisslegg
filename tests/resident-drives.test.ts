import { readFileSync } from "node:fs";
import { expect, test } from "vitest";
import drives from "../src/data/resident-drives.json";
import { WORLD_LOOP_SECONDS } from "../src/lib/map-clock";
import { driveCamera, driverPosition } from "../src/lib/resident-drives-camera";
import { spritePoses } from "../src/lib/sprite-poses";

for (const drive of drives) {
  test(`the follow camera and discovery bounds match the exported ${drive.id} actors`, async () => {
    const source = `../src/data/resident-drives/${drive.id}.json`;
    const manifest = JSON.parse(readFileSync(new URL(source, import.meta.url), "utf8")) as {
      positionScale: number;
      routes: {
        offset: number;
        phase: number;
        period: number;
        samplePeriod: number;
        length: number;
      }[];
    };
    const folder = `../public/map/resident-drive-${drive.id}/`;
    const data = (name: string) =>
      new Uint8Array(readFileSync(new URL(folder + name, import.meta.url)));
    const poses = new DataView(await spritePoses(new Response(data("actors.bin"))));
    const frames = new DataView(data("models/frames.bin").buffer);
    const [car, driver] = manifest.routes;
    let carError = 0;
    let walkingError = 0;
    let missingWalker = 0;
    let walkedAway = 0;
    function anchor(pose: number) {
      return [
        poses.getInt16(pose * 6, true) / manifest.positionScale,
        poses.getInt16(pose * 6 + 2, true) / manifest.positionScale,
      ];
    }
    expect(drive.period).toBe(
      {
        "kleine-feierabendrunde": 180,
        "grosse-landpartie": 360,
        "besuch-beim-gartenfest": 180,
        "einkauf-im-viertel": WORLD_LOOP_SECONDS,
      }[drive.id],
    );
    expect(car.period).toBe(drive.period);
    expect(car.samplePeriod).toBeLessThan(drive.period);
    expect(anchor(car.offset)).toEqual(anchor(car.offset + car.length - 1));
    for (let i = 0; i < WORLD_LOOP_SECONDS * 8; i++) {
      const elapsed = i / 8;
      const poseTime = (elapsed + car.phase * car.period) % car.period;
      const index = Math.min(
        car.length - 1,
        Math.round((poseTime / car.samplePeriod) * car.length),
      );
      const [x, y] = anchor(car.offset + index);
      const time = (elapsed + drive.phase) % drive.period;
      const camera = driveCamera(drive.camera, time);
      carError = Math.max(carError, Math.hypot(camera[0] - x, camera[1] - y));
      if (!driver || !drive.walking) continue;
      const pose = driver.offset + index;
      const frame = poses.getUint16(pose * 6 + 4, true);
      // A zero frame-to-model code is the fully occluded or indoors driver.
      if (frames.getInt16(frame * 2, true) === 0) continue;
      const onFoot = driverPosition(drive.walking, time);
      if (!onFoot) {
        missingWalker++;
        continue;
      }
      const foot = anchor(pose);
      walkingError = Math.max(walkingError, Math.hypot(foot[0] - onFoot[0], foot[1] - onFoot[1]));
      walkedAway = Math.max(walkedAway, Math.hypot(foot[0] - x, foot[1] - y));
    }
    expect(carError).toBeLessThan(0.4);
    expect(missingWalker).toBe(0);
    expect(walkingError).toBeLessThan(0.75);
    if (driver) expect(walkedAway).toBeGreaterThan(30);
  });
}
