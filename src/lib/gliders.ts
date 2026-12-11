import airfield from "../data/gliders.json";
import { flightPose } from "./glider-flight";
import { bindActor } from "./map-actor";
import { fetchMapAsset, mapAsset } from "./map-asset";
import { groundOrder, type StreetScene, type View } from "./street-sprites";

type Vector = [number, number, number];
type Model = { name: string; vertices: Vector[]; faces: [string, number[], (string | true)?][] };
type Flight = {
  attitudes: number[][];
  camera: Vector[];
  models: Model[];
  grass: number[];
};
const size = 76;
const radians = Math.PI / 180;

function sprite(pane: HTMLElement, className: string) {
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

function airframe(pane: HTMLElement, model: Model, camera: Vector[], slot: number) {
  const { canvas, ctx } = sprite(pane, "sailplane");
  canvas.dataset.model = model.name;
  bindActor(canvas, { id: airfield.fleet[slot].id, title: model.name });
  const shadow = sprite(pane, "sailplane-shadow");
  const points = model.vertices.map((): Vector => [0, 0, 0]);
  const faces = model.faces.map(([color, ids, label]) => ({ color, ids, label, depth: 0 }));
  let lastPose = "";

  function paintModel(heading: number, pitch: number, bank: number, density: number) {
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
  }

  function hide() {
    canvas.hidden = shadow.canvas.hidden = true;
    if (canvas.width !== 1) canvas.width = canvas.height = 1;
    lastPose = "";
  }

  function draw(pose: ReturnType<typeof flightPose>, view: View) {
    const { x, y, groundY } = pose;
    const lift = groundY - y;
    const nearGround = lift < 120;
    const shadowX = x + lift * 0.28;
    const shadowY = groundY + lift * 0.1;
    const inView = (cx: number, cy: number) =>
      cx + size / 2 >= view.left &&
      cx - size / 2 <= view.right &&
      cy + size / 2 >= view.top &&
      cy - size / 2 <= view.bottom;
    const planeVisible = inView(x, y);
    const shadowVisible = nearGround && inView(shadowX, shadowY);
    if (!planeVisible && !shadowVisible) {
      hide();
      return;
    }
    const density = Math.max(1, Math.min(16, Math.ceil(view.density ?? 1)));
    const heading = Math.round(pose.heading),
      pitch = Math.round(pose.pitch),
      bank = Math.round(pose.bank);
    const key = `${heading},${pitch},${bank},${density}`;
    if (key !== lastPose || (shadowVisible && shadow.canvas.hidden)) {
      paintModel(heading, pitch, bank, density);
      // The ground silhouette is small and soft, even on a Retina display.
      if (shadowVisible) {
        const s = shadow.ctx;
        shadow.canvas.width = shadow.canvas.height = size;
        s.drawImage(canvas, 0, 0, size, size);
        s.globalCompositeOperation = "source-in";
        s.fillStyle = "#393d32";
        s.fillRect(0, 0, size, size);
      }
      lastPose = key;
    }
    canvas.hidden = !planeVisible;
    canvas.style.transform = `translate3d(${x - size / 2}px,${y - size / 2}px,0)`;
    canvas.style.zIndex = groundOrder(groundY + Math.max(1, lift));
    shadow.canvas.hidden = !shadowVisible;
    if (shadowVisible) {
      shadow.canvas.style.opacity = String(0.34 * (1 - lift / 120));
      shadow.canvas.style.transform = `translate3d(${shadowX - size / 2}px,${shadowY - size / 2}px,0)`;
      shadow.canvas.style.zIndex = groundOrder(groundY);
    }
  }
  return { draw, hide };
}

export async function gliders(pane: HTMLElement, signal: AbortSignal): Promise<StreetScene> {
  const response = await fetchMapAsset("gliders/flight.bin", { signal });
  if (!response.ok || !response.body) throw new Error("Missing glider circuit");
  const flight: Flight = await new Response(
    response.body.pipeThrough(new DecompressionStream("gzip")),
  ).json();
  signal.throwIfAborted();
  const [left, top, width, height] = flight.grass;
  const turf = document.createElement("img");
  turf.alt = "";
  turf.className = "airfield-grass";
  turf.style.left = `${left}px`;
  turf.style.top = `${top}px`;
  turf.style.width = `${width}px`;
  turf.style.height = `${height}px`;
  pane.append(turf);
  const actors = flight.models.map((model, slot) => airframe(pane, model, flight.camera, slot));
  return Object.assign(
    (elapsed: number, view: View) => {
      turf.hidden =
        left + width < view.left ||
        left > view.right ||
        top + height < view.top ||
        top > view.bottom;
      if (!turf.hidden && !turf.hasAttribute("src")) turf.src = mapAsset("gliders/grass.svg");
      for (const [i, actor] of actors.entries())
        actor.draw(flightPose(flight.attitudes, elapsed, i), view);
    },
    {
      hide: () => {
        for (const actor of actors) actor.hide();
      },
    },
  );
}
