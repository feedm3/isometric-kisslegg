import footprint from "../data/footprint.json" with { type: "json" };

const { outline, clearSky } = footprint;

// A village clearing can extend much closer to the edge than the usual
// cloud margin. The export only marks spans with zero decoded alpha.
export function needsClouds(left: number, top: number, right: number, bottom: number) {
  const first = Math.floor((top - clearSky.top) / clearSky.span);
  const end = Math.ceil((bottom - clearSky.top) / clearSky.span);
  if (first < 0 || end > clearSky.rows.length) return true;
  for (let row = first; row < end; row++) {
    // Both sides must fit in the same transparent interval on every row.
    const edges = clearSky.rows[row];
    let i = 0;
    while (i < edges.length && edges[i + 1] < right) i += 2;
    if (i === edges.length || left < edges[i]) return true;
  }
  return false;
}

// Conservative minimum clearance around a train before following it.
export const cloudMargin = 1536;

function convexCoverage(outline: number[][]) {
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

  function containsPoint(x: number, y: number) {
    return edges.every(({ nx, ny, offset }) => nx * x + ny * y >= offset);
  }

  function tileCoverage(left: number, top: number, right: number, bottom: number) {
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

  return { containsPoint, tileCoverage };
}

// Moving actors retain the survey boundary. Terrain continues under the
// translucent fringe so an outlying farm can be framed on every side.
export const { containsPoint, tileCoverage } = convexCoverage(outline);
export const { tileCoverage: terrainCoverage } = convexCoverage(footprint.terrain);

// The camera follows a concave contour. Find the nearest point on its
// segments only when a ray to the right crosses the boundary an even number of times.
export function limitToLand(x: number, y: number) {
  const ring = footprint.camera;
  let inside = false;
  let previous = ring[ring.length - 1];
  for (const point of ring) {
    const [a, b] = previous,
      [c, d] = point;
    if (b > y !== d > y && x < a + ((y - b) * (c - a)) / (d - b)) inside = !inside;
    previous = point;
  }
  if (inside) return { x, y };
  let best = Infinity,
    nearest = { x, y };
  for (const point of ring) {
    const [a, b] = previous;
    const dx = point[0] - a,
      dy = point[1] - b;
    const t = Math.max(0, Math.min(1, ((x - a) * dx + (y - b) * dy) / (dx * dx + dy * dy)));
    const u = a + t * dx,
      v = b + t * dy;
    const distance = (x - u) ** 2 + (y - v) ** 2;
    if (distance < best) {
      best = distance;
      nearest = { x: u, y: v };
    }
    previous = point;
  }
  return nearest;
}
