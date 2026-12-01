import { loadSprites, type StreetScene, streetSprite } from "./street-sprites";

type Manifest = {
  cell: number;
  columns: number;
  density: number;
  anchorX: number;
  anchorY: number;
  positionScale: number;
  decor?: { left: number; top: number; width: number; height: number };
  routes: { id: string; offset: number; length: number; period: number; phase: number }[];
};

export function loopingScene<M extends Manifest>(
  manifest: M,
  name: string,
  decorName: NoInfer<M> extends { decor: NonNullable<Manifest["decor"]> } ? string : undefined,
  actorClass: string,
) {
  return async (pane: HTMLElement, signal: AbortSignal): Promise<StreetScene> => {
    const decor = decorName ? new Image() : undefined;
    if (decor) decor.src = `/map/${decorName}.png`;
    const [book] = await Promise.all([
      loadSprites(manifest, `/map/${name}.bin`, `/map/${name}.png`, signal),
      decor?.decode(),
    ]);
    signal.throwIfAborted();
    if (decor && decorName && manifest.decor) {
      decor.alt = "";
      decor.className = decorName;
      for (const [key, value] of Object.entries(manifest.decor)) {
        decor.style.setProperty(key, `${value}px`);
      }
      pane.append(decor);
    }
    const actors = manifest.routes.map((route) => ({
      ...route,
      draw: streetSprite(book, pane, actorClass, route.id, manifest),
    }));
    let elapsed = 0;
    return (dt, view) => {
      elapsed += dt;
      for (const actor of actors) {
        const position = ((elapsed / actor.period + actor.phase) % 1) * actor.length;
        const pose = Math.floor(position);
        actor.draw(
          actor.offset + pose,
          1,
          view,
          actor.offset + ((pose + 1) % actor.length),
          position - pose,
        );
      }
    };
  };
}
