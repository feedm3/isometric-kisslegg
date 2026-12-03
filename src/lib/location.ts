import footprint from "../data/footprint.json";
import calibration from "../data/location.json";
import { mapAsset, mapImage } from "./map-asset";
import { containsPoint } from "./map-footprint";

function interpolate(
  u: number,
  v: number,
  width: number,
  height: number,
  sample: (x: number, y: number) => number,
) {
  const x = u * (width - 1),
    y = v * (height - 1);
  const left = Math.min(Math.floor(x), width - 2),
    top = Math.min(Math.floor(y), height - 2);
  const dx = x - left,
    dy = y - top;
  return (
    (1 - dy) * ((1 - dx) * sample(left, top) + dx * sample(left + 1, top)) +
    dy * ((1 - dx) * sample(left, top + 1) + dx * sample(left + 1, top + 1))
  );
}

let terrain: Promise<ImageData> | undefined;
async function readTerrain() {
  const image = mapImage();
  image.src = mapAsset("location-terrain.webp");
  await image.decode();
  const canvas = document.createElement("canvas");
  canvas.width = image.naturalWidth;
  canvas.height = image.naturalHeight;
  const context = canvas.getContext("2d");
  if (!context) throw Error("Location terrain unavailable");
  context.drawImage(image, 0, 0);
  return context.getImageData(0, 0, canvas.width, canvas.height);
}

/** Match a GPS reading to the same ground surface and orthographic view as the tiles. */
export async function locationPixel(longitude: number, latitude: number): Promise<number[] | null> {
  const { west, east, north, south, camera, verticalScale, heightOffset, heightStep } = calibration;
  const u = (longitude - west) / (east - west),
    v = (north - latitude) / (north - south);
  if (!Number.isFinite(u) || !Number.isFinite(v) || u < 0 || u > 1 || v < 0 || v > 1) return null;
  const coordinate = (axis: number) =>
    interpolate(u, v, camera[0].length, camera.length, (x, y) => camera[y][x][axis]);
  const x = coordinate(0);
  const [left, , right] = footprint.bounds;
  if (x < left || x >= right) return null;
  terrain ??= readTerrain().catch((error) => {
    terrain = undefined;
    throw error;
  });
  const image = await terrain;
  const height = interpolate(u, v, image.width, image.height, (ix, iy) => {
    const value = image.data[4 * (iy * image.width + ix)];
    return value === 255 ? Number.NaN : heightOffset + heightStep * value;
  });
  const y = coordinate(1) - height * verticalScale;
  return Number.isFinite(y) && containsPoint(x, y) ? [x, y] : null;
}
