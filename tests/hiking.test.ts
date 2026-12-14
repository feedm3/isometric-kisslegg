import { readFileSync } from "node:fs";
import { expect, test } from "vitest";
import hikers from "../src/data/hikers.json";
import hikes from "../src/data/hikes.json";
import { loopTrack } from "../src/lib/looping-scene";
import { driveCamera } from "../src/lib/resident-drives-camera";
import { spritePoses } from "../src/lib/sprite-poses";

for (const [id, manifest] of Object.entries(hikers)) {
  test(`${id} follows the first hiker through turns and the UTC seam`, async () => {
    const bytes = readFileSync(`public/map/${id}/actors.bin`);
    const data = new DataView(await spritePoses(new Response(new Uint8Array(bytes))));
    const { camera } = hikes[id as keyof typeof hikes];
    for (const route of manifest.routes) {
      const actor = loopTrack(data, manifest.positionScale, route);
      const distance = (a: number[], b: number[]) => Math.hypot(a[0] - b[0], a[1] - b[1]);
      expect(distance(actor.pointAt(719.99) ?? [], actor.pointAt(0.01) ?? [])).toBeLessThan(0.2);
      if (route !== manifest.routes[0]) continue;
      let error = 0;
      for (let t = 0; t <= 720; t += 0.1) {
        error = Math.max(error, distance(driveCamera(camera, t), actor.pointAt(t) ?? []));
      }
      expect(error).toBeLessThan(0.41);
    }
  });
}
