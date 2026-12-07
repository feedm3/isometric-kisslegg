import walks from "../data/walks.json";
import { fitWorldPeriod } from "./map-clock";
import { detailCodes } from "./model-art";
import { loadSprites, type StreetScene, streetSprite } from "./street-sprites";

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
    model(frame: number) {
      const code = modelCode(frame);
      if (!code) return;
      const id = Math.abs(code) - 1;
      const gait = Math.floor(id / 11);
      return {
        path: `walker-art/${Math.floor(gait / 16)}-${gait % 16}.rgba.webp`,
        column: id % 11,
        columns: 11,
        density: 24,
        clipped: code < 0,
      };
    },
  };
  const people = walks.routes.map((route, index) => ({
    at: walkerTrack(route, index),
    paint: streetSprite(book, pane, "walker", route.id, walks),
  }));
  const paint: StreetScene = (seconds, view) => {
    for (const person of people) {
      const { from, to, mix } = person.at(seconds);
      person.paint(from, 1, view, to, mix);
    }
  };
  paint.hide = () => {
    for (const person of people) person.paint.hide();
  };
  return paint;
}
