import walks from "../data/walks.json";
import { bindActor } from "./map-actor";
import { fitWorldPeriod } from "./map-clock";
import { detailCodes } from "./model-art";
import {
  copySheetFrame,
  loadSprites,
  type StreetScene,
  spritePoint,
  streetSprite,
} from "./street-sprites";

function stride(frame: number) {
  return frame < walks.firstCut ? frame : walks.cuts[frame - walks.firstCut];
}

export function walkerTrack(route: (typeof walks.routes)[number], index: number) {
  const preferredPace = [1.12, 1.36, 1.23, 1.42, 1.05][index % 5] / walks.step;
  const preferredTravel = (route.length - 1) / preferredPace;
  const rest = 1.4 + (index % 4) * 0.55;
  const leg = fitWorldPeriod(2 * (preferredTravel + rest)) / 2;
  const pace = (route.length - 1) / (leg - rest);
  const start =
    index % 2 ? leg + (route.length - 1 - route.startPose) / pace : route.startPose / pace;
  return (seconds: number) => {
    const time = (start + (route.phaseAdvance ?? 0) + seconds) % (2 * leg);
    const inward = time >= leg;
    const phase = inward ? time - leg : time;
    const position = Math.min(route.length - 1, phase * pace);
    const pose = Math.floor(position);
    const offset = inward ? route.returnOffset : route.offset;
    return {
      from: offset + pose,
      to: offset + Math.min(pose + 1, route.length - 1),
      mix: position - pose,
    };
  };
}

export async function walkers(
  pane: HTMLElement,
  signal: AbortSignal,
  refresh: () => void,
): Promise<StreetScene> {
  const base = await loadSprites(walks, "/map/walkers.bin", "/map/walkers.webp", signal);
  const modelCode = detailCodes("walker-models.bin", signal, refresh);
  const book = {
    ...base,
    // Both the preview and the close-up foreground test need the clipped
    // silhouette, including any visible part of the translucent shadow.
    paintFrame(ctx: CanvasRenderingContext2D, frame: number) {
      copySheetFrame(ctx, base, stride(frame));
      if (frame < walks.firstCut) return;
      ctx.globalCompositeOperation = "destination-out";
      copySheetFrame(ctx, base, frame);
      ctx.globalCompositeOperation = "source-over";
    },
    model(frame: number) {
      const code = modelCode(stride(frame));
      if (!code) return;
      const id = code - 1;
      const gait = Math.floor(id / 11);
      return {
        path: `walker-art/${Math.floor(gait / 16)}-${gait % 16}.rgba.webp`,
        column: id % 11,
        columns: 11,
        density: 24,
        clipped: frame >= walks.firstCut,
      };
    },
  };
  const people = walks.routes.map((route, index) => {
    const at = walkerTrack(route, index);
    const paint = streetSprite(book, pane, "walker", route.id, walks);
    bindActor(paint.canvas, {
      location: "Kißlegg",
      pointAt(seconds) {
        const { from, to, mix } = at(seconds);
        return spritePoint(book.data, walks.positionScale, from, to, mix);
      },
    });
    return { at, paint };
  });
  const paint: StreetScene = (seconds, view) => {
    for (const person of people) {
      const { from, to, mix } = person.at(seconds);
      person.paint(from, 1, view, to, mix);
    }
  };
  paint.hide = () => {
    modelCode.hide();
    for (const person of people) person.paint.hide();
  };
  return paint;
}
