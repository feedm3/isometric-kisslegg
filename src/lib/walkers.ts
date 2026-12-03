import walks from "../data/walks.json";
import { detailCodes } from "./model-art";
import { loadSprites, type StreetScene, streetSprite } from "./street-sprites";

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
  const people = walks.routes.map((route, index) => {
    const pace = [1.12, 1.36, 1.23, 1.42, 1.05][index % 5] / walks.step;
    const travel = (route.length - 1) / pace;
    const leg = travel + 1.4 + (index % 4) * 0.55;
    const start =
      index % 2 ? leg + (route.length - 1 - route.startPose) / pace : route.startPose / pace;
    return {
      route,
      pace,
      leg,
      start,
      paint: streetSprite(book, pane, "walker", route.id, walks),
    };
  });
  const paint: StreetScene = (seconds, view) => {
    for (const person of people) {
      const { leg, pace, route } = person;
      const time = (person.start + seconds) % (2 * leg);
      const inward = time >= leg;
      const phase = inward ? time - leg : time;
      const pose = Math.min(route.length - 1, Math.round(phase * pace));
      person.paint((inward ? route.returnOffset : route.offset) + pose, 1, view);
    }
  };
  paint.hide = () => {
    for (const person of people) person.paint.hide();
  };
  return paint;
}
