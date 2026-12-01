import walks from "../data/walks.json";
import { loadSprites, type StreetScene, streetSprite } from "./street-sprites";

export async function walkers(pane: HTMLElement, signal: AbortSignal): Promise<StreetScene> {
  const book = await loadSprites(walks, "/map/walkers.bin", "/map/walkers.png", signal);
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
  return (seconds, view) => {
    for (const person of people) {
      const { leg, pace, route } = person;
      const time = (person.start + seconds) % (2 * leg);
      const inward = time >= leg;
      const phase = inward ? time - leg : time;
      const pose = Math.min(route.length - 1, Math.round(phase * pace));
      person.paint((inward ? route.returnOffset : route.offset) + pose, 1, view);
    }
  };
}
