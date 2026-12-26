export type Vector = [number, number, number];
export type Aircraft = {
  name: string;
  vertices: Vector[];
  faces: [string, number[], (string | true)?][];
};
const radians = Math.PI / 180;

export function aircraftCanvas(pane: HTMLElement, className: string, size: number) {
  const canvas = document.createElement("canvas");
  canvas.className = className;
  canvas.setAttribute("aria-hidden", "true");
  canvas.width = canvas.height = 1;
  canvas.style.width = canvas.style.height = `${size}px`;
  canvas.hidden = true;
  pane.append(canvas);
  const ctx = canvas.getContext("2d");
  if (!ctx) throw new Error("Canvas unavailable");
  return { canvas, ctx };
}

export function aircraftPainter(
  canvas: HTMLCanvasElement,
  ctx: CanvasRenderingContext2D,
  model: Aircraft,
  camera: Vector[],
  size: number,
) {
  const points = model.vertices.map((): Vector => [0, 0, 0]);
  const faces = model.faces.map(([color, ids, label]) => ({ color, ids, label, depth: 0 }));

  return function paintModel(heading: number, pitch: number, bank: number, density: number) {
    // All vectors use the same camera as the terrain. Bank around the fuselage,
    // pitch around the wing, then rotate into the horizontal flight direction.
    const h = heading * radians,
      p = pitch * radians,
      b = bank * radians;
    const ch = Math.cos(h),
      sh = Math.sin(h),
      cp = Math.cos(p),
      sp = Math.sin(p);
    const cb = Math.cos(b),
      sb = Math.sin(b);
    for (let i = 0; i < points.length; i++) {
      const [forward, left, up] = model.vertices[i];
      const side = left * cb + up * sb,
        rise = up * cb - left * sb;
      const along = forward * cp - rise * sp,
        z = forward * sp + rise * cp;
      const east = ch * along - sh * side,
        north = sh * along + ch * side;
      for (let j = 0; j < 3; j++)
        points[i][j] = camera[0][j] * east + camera[1][j] * north + camera[2][j] * z;
    }
    for (const f of faces) {
      let sum = 0;
      for (const id of f.ids) sum += points[id][2];
      f.depth = sum / f.ids.length + (typeof f.label === "string" ? 0.85 : 0);
    }
    faces.sort((a, b) => a.depth - b.depth);
    const edge = size * density;
    if (canvas.width !== edge) canvas.width = canvas.height = edge;
    ctx.setTransform(density, 0, 0, density, edge / 2, edge / 2);
    ctx.clearRect(-size / 2, -size / 2, size, size);
    ctx.lineJoin = "round";
    for (const { color, ids, label } of faces) {
      const [x, y] = points[ids[0]];
      ctx.fillStyle = color;
      if (label) {
        const [u, v] = points[ids[1]],
          [s, t] = points[ids[2]];
        const winding = (u - x) * (t - y) - (v - y) * (s - x);
        if (typeof label === "string" ? winding <= 0 : winding >= 0) continue;
        if (typeof label === "string") {
          ctx.save();
          ctx.transform((u - x) / 100, (v - y) / 100, (s - x) / 22, (t - y) / 22, x, y);
          ctx.font = "bold 22px sans-serif";
          ctx.textBaseline = "top";
          ctx.fillText(label, 0, 0, 100);
          ctx.restore();
          continue;
        }
      }
      ctx.beginPath();
      ctx.moveTo(x, y);
      for (let i = 1; i < ids.length; i++) ctx.lineTo(points[ids[i]][0], points[ids[i]][1]);
      ctx.closePath();
      ctx.fill();
      // Seal subpixel seams between adjoining sides of the same painted surface.
      ctx.strokeStyle = color;
      ctx.lineWidth = 0.55 / density;
      ctx.stroke();
    }
  };
}
