import { expect, test } from "vitest";
import { tileSource } from "../src/lib/map-tile-source";

test("the house east of Krumbach keeps its roof and windows at a single resolution", () => {
  // The roof spans native x = -7745 ... -7637 over the old survey cut at -7680.
  expect(tileSource({ x: -16, y: 5, z: 2 }).path).toBe("region/2/-16/5.webp");
  expect(tileSource({ x: -15, y: 5, z: 2 }).path).toBe("region/2/-15/5.webp");
  expect(tileSource({ x: -31, y: 10, z: 3 }).path).toBe("region/3/-31/10.webp");
  expect(tileSource({ x: -30, y: 10, z: 3 }).path).toBe("region/3/-30/10.webp");
  // A phone with WebGL disabled magnifies the same image at street zoom.
  expect(tileSource({ x: -239, y: 84, z: 6 })).toMatchObject({
    path: "region/3/-30/10.webp",
    x: 1,
    y: 4,
    scale: 8,
    geometry: true,
  });
});
