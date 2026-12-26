import type { Coords } from "leaflet";
import atlas from "../data/atlas.json" with { type: "json" };
import closeZoom from "../data/detail-zoom.json" with { type: "json" };
import townInspection from "../data/inspection.json" with { type: "json" };
import regionalInspection from "../data/inspection-region.json" with { type: "json" };
import region from "../data/region.json" with { type: "json" };

// Higher camera levels magnify this grid, including regional geometry.
export const maximumTileZoom = 6;

// Extra backing pixels under the next tile, outside the sampled survey.
export const surveyGutter = 2;

type Runs = Record<string, number[][]>;
function covered(manifest: { span: number; rows: Runs }, x: number, y: number) {
  const col = Math.floor(x / manifest.span);
  return manifest.rows[Math.floor(y / manifest.span)]?.some(([l, r]) => col >= l && col < r);
}

type Tile = { path: string; scale: number; x: number; y: number; geometry?: boolean };
export function tileSource({ x, y, z }: Pick<Coords, "x" | "y" | "z">): Tile {
  const span = 256 * 2 ** (atlas.nativeZoom - z);
  const left = x * span,
    top = y * span;
  const core =
    z >= 1 && left >= 0 && top >= 0 && left + span <= atlas.width && top + span <= atlas.height;
  function tile(path: string, scale: number, geometry = false) {
    const col = Math.floor(x / scale),
      row = Math.floor(y / scale);
    return {
      path: `${path}/${col}/${row}.webp`,
      scale,
      x: x - col * scale,
      y: y - row * scale,
      geometry,
    };
  }
  if (z >= 4) {
    if (covered(regionalInspection, left, top))
      return tile(`inspection-region/${z}`, z === 6 ? 2 : 1);
    const [west, north, east, south] = closeZoom.bounds;
    if (left >= west && top >= north && left + span <= east && top + span <= south) {
      if (z === 6 && covered(townInspection, left, top)) return tile("inspection", 2);
      const level = Math.min(z, 5);
      return tile(`${level}`, 2 ** (z - level));
    }
  }
  const baseZoom = Math.min(z, atlas.nativeZoom);
  const parentSpan = 256 * 2 ** (atlas.nativeZoom - baseZoom);
  const parentLeft = Math.floor(left / parentSpan) * parentSpan,
    parentTop = Math.floor(top / parentSpan) * parentSpan;
  const detailed =
    core ||
    baseZoom <= 1 ||
    region.detailBounds.some(
      ([l, t, r, b]) => parentLeft >= l && parentTop >= t && parentLeft < r && parentTop < b,
    );
  const level = detailed ? baseZoom : 1;
  return tile(`${core ? "" : "region/"}${level}`, 2 ** (z - level), z >= 4 && !core);
}
