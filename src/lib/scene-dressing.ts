import dressing from "../data/scene-dressing.json";
import type { LoopManifest } from "./looping-scene";
import { sceneRefresh } from "./scene-refresh";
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
  const cells: Record<string, LoopManifest> | undefined = dressing[id as keyof typeof dressing];
  const [, signal, refresh] = stage;
  const repaint = sceneRefresh(refresh);
  let visible = false;
  // Keep the story first and leave a gap for each pending or failed cell,
  // so the order never depends on which sheet decodes first.
  const scenes: (StreetScene | undefined)[] = [];
  async function load(name: string, manifest: LoopManifest, slot: number) {
    let scene: StreetScene;
    try {
      scene = await cell(manifest, `scene-dressing/${id}/${name}/actors`)(...stage);
    } catch {
      return;
    }
    if (signal.aborted) return;
    scenes[slot] = scene;
    if (visible) repaint.request();
  }
  Object.entries(cells ?? {}).forEach(([name, manifest], index) => {
    void load(name, manifest, index + 1);
  });
  scenes[0] = await story;
  signal.throwIfAborted();
  signal.addEventListener("abort", repaint.cancel, { once: true });
  return Object.assign(
    (elapsed: number, view: Parameters<StreetScene>[1]) => {
      visible = true;
      repaint.cancel();
      for (const scene of scenes) scene?.(elapsed, view);
    },
    {
      unloadable: true,
      hide() {
        visible = false;
        repaint.cancel();
        for (const scene of scenes) scene?.hide?.();
      },
      active: () => scenes.some((scene) => scene?.active?.()),
    },
  );
}
