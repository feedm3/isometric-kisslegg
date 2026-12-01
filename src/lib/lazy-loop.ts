import type { LoopDecor, LoopManifest } from "./looping-scene";

export function lazyLoop<M extends LoopManifest>(
  loadManifest: () => Promise<{ default: M }>,
  name: string,
  decor: LoopDecor<NoInfer<M>>,
  actorClass: string,
) {
  return async (pane: HTMLElement, signal: AbortSignal, refresh: () => void) => {
    const [{ default: manifest }, { loopingScene }] = await Promise.all([
      loadManifest(),
      import("./looping-scene"),
    ]);
    signal.throwIfAborted();
    return loopingScene(manifest, name, decor, actorClass)(pane, signal, refresh);
  };
}
