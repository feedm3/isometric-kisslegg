import airfield from "../data/gliders.json";
import { type Aircraft, aircraftCanvas, aircraftPainter, type Vector } from "./aircraft";
import { flightPose } from "./glider-flight";
import { bindActor } from "./map-actor";
import { fetchMapAsset, mapAsset } from "./map-asset";
import { groundOrder, type StreetScene, type View } from "./street-sprites";

type Flight = {
  attitudes: number[][];
  camera: Vector[];
  models: Aircraft[];
  grass: number[];
};
const size = 76;
function airframe(pane: HTMLElement, model: Aircraft, camera: Vector[], slot: number) {
  const { canvas, ctx } = aircraftCanvas(pane, "sailplane", size);
  canvas.dataset.model = model.name;
  bindActor(canvas, { id: airfield.fleet[slot].id, title: model.name });
  const shadow = aircraftCanvas(pane, "sailplane-shadow", size);
  const paintModel = aircraftPainter(canvas, ctx, model, camera, size);
  let lastPose = "";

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
