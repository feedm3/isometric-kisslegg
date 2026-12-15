import { readFileSync } from "node:fs";
import { gunzipSync } from "node:zlib";
import { fitWorldPeriod } from "../src/lib/map-clock";
import { restorePoseBytes } from "../src/lib/sprite-poses";

type Manifest = {
  positionScale: number;
  routes: {
    id: string;
    offset: number;
    length: number;
    period: number;
    phase: number;
    samplePeriod?: number;
  }[];
};

// The published poses of one actor in a looping scene, such as "pizza-express/actors".
export function loopRoute(manifest: Manifest, name: string, id: string) {
  const route = manifest.routes.find((item) => item.id === id);
  if (!route) throw new Error(`Missing route ${id}`);
  const bytes = new Uint8Array(gunzipSync(readFileSync(`public/map/${name}.bin`)));
  restorePoseBytes(bytes);
  const data = new DataView(bytes.buffer);
  const period = fitWorldPeriod(route.period);
  return {
    length: route.length,
    pose(i: number) {
      const at = (route.offset + i) * 6;
      return {
        x: data.getInt16(at, true) / manifest.positionScale,
        y: data.getInt16(at + 2, true) / manifest.positionScale,
        frame: data.getUint16(at + 4, true),
      };
    },
    // Seconds of the world loop at which the actor reaches this pose.
    elapsed(i: number) {
      const fraction = (i * (route.samplePeriod ?? period)) / (route.length * period);
      return ((((fraction - route.phase) % 1) + 1) % 1) * period;
    },
  };
}

// Signed model codes of the base frames: negative where scenery clips the model.
export function frameCodes(folder: string) {
  const file = readFileSync(`public/map/${folder}/frames.bin`);
  return new Int16Array(file.buffer.slice(file.byteOffset, file.byteOffset + file.byteLength));
}
