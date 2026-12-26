import type { MapActivity } from "./map-activities";
import { containsPoint } from "./map-footprint";

// The first rolls show the atlas at its best: crowd-pullers from the public
// scene list, as long as their actors are on stage.
export const openingScenes = [
  "parkfest",
  "ice",
  "baerenexpress",
  "grundschule",
  "schlossstoerche",
  "ballonfahrt",
  "segelflug-ask-13",
];
export const openingRolls = 3;

// On a roll, leave enough time to load the place and see the cause before
// the response. Rarer encounters get first choice if two windows overlap.
const encounters: [string, number, number][] = [
  ["grundschule", 720, 680],
  ["schlossstoerche", 720, 696.5],
  ["zugweide", 180, 62.6],
  ["zugweide", 180, 144],
  ["seegespenst", 36, 5.5],
  ["platsch-am-obersee", 30, 10 + 10 / 48],
  ["knapp-am-haken-vorbei", 24, 12.5],
];

// Give a garden routine the same chance as a train, even if it is performed
// at dozens of houses. Choose a fresh location each time its turn comes up.
export function surprisePicker(
  activities: MapActivity[],
  random = Math.random,
  openers = openingScenes,
) {
  const seen = new Set<string>();
  let rolls = 0;
  const choose = <T>(items: T[]) => items[Math.floor(random() * items.length)];
  let previous: string | undefined;
  return (elapsed: number, current?: string, playing = true) => {
    const upcoming = playing
      ? encounters
          .filter(([, period, time]) => {
            const lead = (period + time - (elapsed % period)) % period;
            return lead >= 2.5 && lead <= 5.5;
          })
          .map(([id]) => id)
      : [];
    const groups = new Map<string, MapActivity[]>();
    const timed = new Map<string, string>();
    for (const activity of activities) {
      if (activity.excludeFromSurprise || activity.title === current) continue;
      if (playing && activity.id === "zugweide" && !upcoming.includes(activity.id)) continue;
      if (activity.activeSeconds && activity.activeSeconds[Math.floor(elapsed)] !== "1") continue;
      if (activity.storyAt && !activity.storyAt(elapsed).actor) continue;
      if (activity.pointAt) {
        const point = activity.pointAt(elapsed);
        if (!point || !containsPoint(point[0], point[1])) continue;
        // Don't send a visitor to a parked car or an aircraft waiting to launch.
        const soon = activity.pointAt(elapsed + 5);
        if (!soon || Math.hypot(soon[0] - point[0], soon[1] - point[1]) < 0.5) continue;
      }
      const group = groups.get(activity.title);
      if (upcoming.includes(activity.id)) timed.set(activity.id, activity.title);
      if (group) group.push(activity);
      else groups.set(activity.title, [activity]);
    }
    const titles = Array.from(groups.keys());
    if (!titles.length) return;
    let pool = titles.filter((title) => !seen.has(title));
    if (!pool.length) {
      seen.clear();
      pool = titles.length > 1 ? titles.filter((title) => title !== previous) : titles;
    }
    if (rolls++ < openingRolls) {
      const strong = pool.filter((title) =>
        groups.get(title)?.some(({ id }) => openers.includes(id)),
      );
      if (strong.length) pool = strong;
    }
    const title =
      upcoming.map((id) => timed.get(id)).find((t) => t && pool.includes(t)) ?? choose(pool);
    seen.add(title);
    previous = title;
    const options = groups.get(title);
    if (options) return choose(options);
  };
}
