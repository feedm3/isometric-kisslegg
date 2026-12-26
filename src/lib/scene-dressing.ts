import type { LoopManifest } from "./looping-scene";
import type { StreetScene } from "./street-sprites";

type Paint = (pane: HTMLElement, signal: AbortSignal, refresh: () => void) => Promise<StreetScene>;

// Companion cells stand around a story scene: stalls, a fence, onlookers.
// They share its pane, clock and title but are not activities of their own.
// A cell that fails to load must not take the story with it.
export async function dressedScene(
  id: string,
  story: Promise<StreetScene>,
  cell: (manifest: LoopManifest, name: string) => Paint,
  ...stage: Parameters<Paint>
): Promise<StreetScene> {
  const { default: dressing } = await import("../data/scene-dressing.json");
  const cells: Record<string, LoopManifest> | undefined = dressing[id as keyof typeof dressing];
  const [first, ...around] = await Promise.all([
    story,
    ...Object.entries(cells ?? {}).map(([name, manifest]) =>
      cell(manifest, `scene-dressing/${id}/${name}/actors`)(...stage).catch(() => undefined),
    ),
  ]);
  stage[1].throwIfAborted();
  const scenes = [first, ...around.filter((scene) => scene !== undefined)];
  return Object.assign(
    (elapsed: number, view: Parameters<StreetScene>[1]) => {
      for (const scene of scenes) scene(elapsed, view);
    },
    {
      unloadable: true,
      hide() {
        for (const scene of scenes) scene.hide?.();
      },
      active: () => scenes.some((scene) => scene.active?.()),
    },
  );
}
