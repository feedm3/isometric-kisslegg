import footprint from "../data/footprint.json" with { type: "json" };

const { outline, clearSky } = footprint;

// A village clearing can extend much closer to the edge than the usual
// cloud margin. The export only marks spans with zero decoded alpha.
export function needsClouds(left: number, top: number, right: number, bottom: number) {
  const first = Math.floor((top - clearSky.top) / clearSky.span);
  const last = Math.floor((bottom - clearSky.top) / clearSky.span);
  if (first < 0 || last >= clearSky.rows.length) return true;
  for (let row = first; row <= last; row++) {
    const [west, east] = clearSky.rows[row];
    if (left < west || right > east) return true;
  }
  return false;
}

// Native pixels covered by the longest painted wisps at the land edge.
export const cloudMargin = 1536;

const xs = outline.map(([x]) => x);
const ys = outline.map(([, y]) => y);
const west = Math.min(...xs);
const east = Math.max(...xs);
const north = Math.min(...ys);
const south = Math.max(...ys);

// Each clockwise edge of the convex outline has an inward-facing normal in screen space.
const edges = outline.map(([x, y], i) => {
  const [nextX, nextY] = outline[(i + 1) % outline.length];
  const nx = y - nextY;
  const ny = nextX - x;
  return { nx, ny, offset: nx * x + ny * y };
});

export function containsPoint(x: number, y: number) {
  return edges.every(({ nx, ny, offset }) => nx * x + ny * y >= offset);
}

export function tileCoverage(left: number, top: number, right: number, bottom: number) {
  if (right <= west || left >= east || bottom <= north || top >= south) return "outside";
  let inside = true;
  for (const { nx, ny, offset } of edges) {
    // Test both extremes along each edge normal. A low-zoom tile can span
    // the whole footprint even when all four tile corners are in the sky.
    const far = nx * (nx > 0 ? right : left) + ny * (ny > 0 ? bottom : top);
    if (far <= offset) return "outside";
    const near = nx * (nx > 0 ? left : right) + ny * (ny > 0 ? top : bottom);
    if (near < offset) inside = false;
  }
  return inside ? "inside" : "edge";
}
