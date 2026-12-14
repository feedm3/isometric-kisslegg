import { readFileSync } from "node:fs";
import { expect, test } from "vitest";
import runs from "../src/data/runs.json";
import { type LoopManifest, loopTrack } from "../src/lib/looping-scene";
import { mapActivities } from "../src/lib/map-activities";
import { WORLD_LOOP_SECONDS } from "../src/lib/map-clock";
import { sceneBounds } from "../src/lib/scene-bounds";
import { spritePoses } from "../src/lib/sprite-poses";

const activities = mapActivities(sceneBounds);
type Point = number[] | undefined | null;
function distance(a: Point, b: Point) {
  if (!a || !b) throw new Error("Missing runner or camera position");
  return Math.hypot(a[0] - b[0], a[1] - b[1]);
}

test.each(Object.keys(runs))(
  "%s follows the baked footsteps through turns and loop boundaries",
  async (id) => {
    const scene = activities.find((a) => a.id === id);
    const manifest: LoopManifest = JSON.parse(readFileSync(`src/data/venues/${id}.json`, "utf8"));
    const bytes = readFileSync(`public/map/${id}/actors.bin`);
    const data = new DataView(await spritePoses(new Response(new Uint8Array(bytes))));
    const tracks = manifest.routes.map((route) => loopTrack(data, manifest.positionScale, route));
    const lead = (time: number) => tracks[0].pointAt(time);
    let maxDrift = 0,
      maxJump = 0,
      separation = Infinity;
    for (let tick = 0; tick < WORLD_LOOP_SECONDS * 16; tick++) {
      const time = tick / 16;
      const point = lead(time);
      maxDrift = Math.max(maxDrift, distance(point, scene?.pointAt?.(time)));
      for (const track of tracks) {
        const here = track.pointAt(time);
        maxJump = Math.max(maxJump, distance(here, track.pointAt(time + 1 / 16)));
        if (track !== tracks[0]) separation = Math.min(separation, distance(here, point));
      }
    }
    expect(maxDrift).toBeLessThan(0.41);
    expect(maxJump).toBeLessThan(1);
    if (id === "sportplatzrunde") {
      expect(tracks).toHaveLength(2);
      expect(separation).toBeGreaterThan(4);
    }
    const seam = distance(lead(719.99), lead(0.01));
    expect(seam).toBeGreaterThan(0.05);
    expect(seam).toBeLessThan(0.3);
    expect(distance(scene?.pointAt?.(719.99), scene?.pointAt?.(0.01))).toBeLessThan(0.3);
  },
);
