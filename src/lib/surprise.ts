import type { MapActivity } from "./map-activities";
import { containsPoint } from "./map-footprint";

// Give a garden routine the same chance as a train, even if it is performed
// at dozens of houses. Choose a fresh location each time its turn comes up.
export function surprisePicker(activities: MapActivity[], random = Math.random) {
  const seen = new Set<string>();
  const choose = <T>(items: T[]) => items[Math.floor(random() * items.length)];
  let previous: string | undefined;
  return (elapsed: number, current?: string) => {
    const groups = new Map<string, MapActivity[]>();
    for (const activity of activities) {
      if (activity.id === "venue-parking" || activity.title === current) continue;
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
    const title = choose(pool);
    seen.add(title);
    previous = title;
    const options = groups.get(title);
    if (options) return choose(options);
  };
}
