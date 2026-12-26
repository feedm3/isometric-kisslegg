import pasture from "../data/rail-pasture.json";
import type { loopingScene } from "./looping-scene";
import type { StreetScene, View } from "./street-sprites";
import type { trains } from "./train-routes";

// An open meadow by the Reute branch. The three animals stand 14–19 m
// from the rails, just beyond the trees at metre 1720 of the shuttle route.
const meadow = 1720;
const herd = [
  { cell: "kuh-schreck", point: [-2013, 681], delay: 0 },
  { cell: "kalb", point: [-2005, 692], delay: 0.32 },
  { cell: "kuh-liegt", point: [-2026, 691], delay: 0.58 },
] as const;

// Reuse the 48 poses from pasture_dressing.py. Before frame 27 the herd
// grazes, then the cow lifts her head, the calf hops and the resting cow
// pricks her ears. Drive those poses from the actual front and rear cabs.
export function pastureFrame(elapsed: number, delay: number, shuttle: (typeof trains)[number]) {
  const { position, halfLength } = shuttle;
  const idle = 10 * (1 - Math.cos((Math.PI * 2 * (elapsed + 3 * delay)) / 6));
  const time = elapsed - delay;
  const centre = position(time);
  const distance = centre - meadow;
  if (Math.abs(distance) >= halfLength + 70) return idle;
  const travel = centre > position(time - 0.25) ? distance : -distance;
  const front = travel + halfLength;
  const rear = travel - halfLength;
  if (front < -10) return idle + (27 - idle) * ((front + 70) / 60);
  // Get the calf back on its feet (pose 33) in about half a second.
  // Only the standing, attentive poses last for the train's full length.
  if (front < 8) return 27 + (front + 10) / 3;
  if (rear < 0) return 33 + 2 * ((front - 8) / (2 * halfLength - 8));
  if (rear < 45) return 35 + 13 * (rear / 45);
  return idle * ((rear - 45) / 25);
}

export async function railPasture(
  pane: HTMLElement,
  signal: AbortSignal,
  refresh: () => void,
  routes: typeof trains,
  loop: typeof loopingScene,
): Promise<StreetScene> {
  const shuttle = routes.find((train) => train.id === "bodo");
  if (!shuttle) throw Error("Missing Reute shuttle");
  const { sceneId, sceneTitle } = pane.dataset;
  const activity = sceneId && sceneTitle ? { id: sceneId, title: sceneTitle } : undefined;
  // A failed decode must leave no partial herd for the layer's retry.
  const stage = document.createElement("div");
  const animals = await Promise.all(
    herd.map(async ({ cell, point, delay }) => {
      const source = pasture[cell];
      const [route] = source.routes;
      const dx = point[0] - route.point[0];
      const dy = point[1] - route.point[1];
      // Move the fixed anchor and the close-up request bounds together.
      // All three share the original one-request texture pack at each tier.
      const manifest = {
        ...source,
        routes: [{ ...route, id: `zugweide-${cell}`, point: [...point] }],
        details: source.details.map((tier) => ({
          ...tier,
          groups: tier.groups.map((group) => {
            const [l, t, r, b] = group.bounds;
            return { ...group, bounds: [l + dx, t + dy, r + dx, b + dy] };
          }),
        })),
      };
      const draw = await loop(
        manifest,
        `zugweide/${cell}`,
        undefined,
        "venue-actor",
        activity,
      )(stage, signal, refresh);
      return { draw, delay, secondsPerFrame: route.period / route.length };
    }),
  );
  signal.throwIfAborted();
  pane.append(...stage.children);
  return Object.assign(
    (elapsed: number, view: View) => {
      for (const { draw, delay, secondsPerFrame } of animals)
        draw(pastureFrame(elapsed, delay, shuttle) * secondsPerFrame, view);
    },
    {
      unloadable: true,
      hide() {
        for (const { draw } of animals) draw.hide?.();
      },
    },
  );
}
