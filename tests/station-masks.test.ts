import { readFileSync } from "node:fs";
import { gunzipSync } from "node:zlib";
import { expect, test } from "vitest";
import station from "../public/map/station/index.json";
import { restorePoseBytes } from "../src/lib/sprite-poses";
import { stationVariants } from "../src/lib/station";

test("shared columns keep the current heading and its separate clear pose", () => {
  // Two cuts in heading 0, a clear heading, the same cuts in heading 2
  // and a different cut after the reference. Start after a dummy pose byte.
  const data = Uint8Array.of(99, 2, 0, 0, 0, 1, 3, 2, 4, 0, 0, 1, 0, 2, 0, 0, 0, 1, 0, 3, 0, 7, 8);
  const variants = stationVariants(data.subarray(1), [2, 2, 2, 2]);
  function pixels({ mask, column, stride }: (typeof variants)[number]) {
    return mask && [mask[column], mask[column + stride]];
  }
  expect(variants.map(({ base }) => base)).toEqual([0, 0, 0, 1, 2, 2, 2, 3, 3]);
  expect(variants.map(pixels)).toEqual([
    undefined,
    [1, 2],
    [3, 4],
    undefined,
    undefined,
    [1, 2],
    [3, 4],
    undefined,
    [7, 8],
  ]);
  expect(variants[5].mask).toBe(variants[1].mask);
});

test("a reference must name an earlier matrix with matching rows and columns", () => {
  const first = [2, 0, 0, 0, 1, 3, 2, 4];
  const read = (next: number[], size = 2) =>
    stationVariants(Uint8Array.from([...first, ...next]), [2, size]);
  expect(() => read([2, 0, 2, 0])).toThrow(/reference/);
  expect(() => read([1, 0, 0, 0])).toThrow(/reference/);
  expect(() => read([1, 0, 0, 0], 4)).toThrow(/reference/);
  expect(() => read([2, 0, 0])).toThrow(/header/);
  expect(() => read([1, 0, 1, 0, 7])).toThrow(/Incomplete/);
  expect(() => read([2, 0, 0, 0, 7])).toThrow(/Unexpected/);
});

test("the exported poses retain every clipped coach and both bodo cab directions", () => {
  const pack = gunzipSync(readFileSync("public/map/station/trains.pack"));
  const end = 4 + pack.readUInt32LE(0);
  const poses = pack.subarray(4, end);
  restorePoseBytes(poses);
  const variants = stationVariants(pack.subarray(end), station.maskBytes);
  const seen = new Set<number>();
  const at = (pose: number) => {
    const id = poses.readUInt16LE(pose * 6 + 4);
    seen.add(id);
    return variants[id];
  };
  let shared = 0;
  for (const [i, service] of station.services.entries()) {
    const routes = station.routes.slice(i * 3, i * 3 + 3);
    for (let step = 0; step < routes[0].length; step++) {
      const cars = routes.map(({ offset }) => at(offset + step));
      if (cars.some((car) => !car || !station.models[car.base].startsWith(`${service.id}-`)))
        throw Error(`Wrong formation for ${service.id} at step ${step}`);
      // The two shuttle cabs have the same silhouette at each track point.
      // Their artwork faces opposite ways through the same foreground.
      const [rear, , front] = cars;
      if (service.id !== "bodo" || !(rear.mask || front.mask)) continue;
      if (
        rear.base === front.base ||
        rear.mask !== front.mask ||
        rear.column !== front.column ||
        rear.stride !== front.stride
      )
        throw Error(`Misaligned shuttle cuts at step ${step}`);
      shared++;
    }
  }
  expect(shared).toBeGreaterThan(0);
  expect(variants.filter((v, id) => v.mask && !seen.has(id))).toHaveLength(0);
});
