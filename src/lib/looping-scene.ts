import { mapAsset } from "./map-asset";
import { fitWorldPeriod } from "./map-clock";
import { loadMapTexture } from "./map-texture";
import { detailCodes } from "./model-art";
import { minimumRepeatDistance } from "./resident-spacing";
import { type DecorTile, sceneDecor } from "./scene-decor";
import { loadSprites, type StreetScene, streetSprite, type View } from "./street-sprites";

type Rect = { left: number; top: number; width: number; height: number };
type Route = {
  id: string;
  offset: number;
  length: number;
  period: number;
  samplePeriod?: number;
  phase: number;
  point?: number[];
  repeatDistance?: number;
};
type Detail = {
  scale: number;
  columns: number;
  decor?: string;
  groups: { first: number; count: number; bounds: number[]; art: string; frame: Rect }[];
};
export type LoopManifest = {
  fixed?: boolean;
  sheetPath?: string;
  cell: number;
  columns: number;
  density: number;
  anchorX: number;
  anchorY: number;
  positionScale: number;
  decor?: Rect;
  routes: Route[];
  details?: Detail[];
  decorTiles?: DecorTile[];
  decorDensity?: number;
  models?: { folder: string; columns: number; density: number };
};
export type LoopDecor<M extends LoopManifest> = M extends { decor: Rect } ? string : undefined;
type Book = Awaited<ReturnType<typeof loadSprites>>;
type SceneStyle = LoopManifest & { actorScope: string };

export function loopPosition(
  actor: Pick<Route, "period" | "phase" | "length" | "samplePeriod">,
  elapsed: number,
) {
  const fraction = (elapsed / actor.period + actor.phase) % 1;
  if (actor.samplePeriod === undefined) return fraction * actor.length;
  return Math.min(actor.length - 1, (fraction * actor.period * actor.length) / actor.samplePeriod);
}

function actors(
  book: Book,
  pane: HTMLElement,
  className: string,
  routes: Route[],
  style: SceneStyle,
) {
  const troupe = routes.map((route) => ({
    ...route,
    period: fitWorldPeriod(route.period),
    draw: streetSprite(book, pane, className, route.id, { ...style, fixedPoint: route.point }),
  }));
  let previousView: View | undefined;
  let spacing = 0;
  function draw(elapsed: number, view: View) {
    if (previousView !== view) spacing = minimumRepeatDistance(view);
    for (const actor of troupe) {
      if (actor.repeatDistance !== undefined && actor.repeatDistance < spacing) {
        if (previousView !== view) actor.draw.hide();
        continue;
      }
      if (actor.length === 1 && previousView === view) continue;
      const position = loopPosition(actor, elapsed);
      const pose = Math.floor(position);
      actor.draw(
        actor.offset + pose,
        1,
        view,
        actor.offset + ((pose + 1) % actor.length),
        position - pose,
      );
    }
    previousView = view;
  }
  return Object.assign(draw, {
    hide() {
      previousView = undefined;
      for (const actor of troupe) actor.draw.hide();
    },
  });
}

// A detail page has one cropped image per pose. Reuse the base coordinates;
// the generator's fixed ordering eliminates a second network request per page.
function detailGroup(
  book: Book,
  pane: HTMLElement,
  actorClass: string,
  manifest: SceneStyle,
  index: number,
  details: Detail[],
  signal: AbortSignal,
  refresh: () => void,
) {
  const {
    first,
    count,
    bounds: [left, top, right, bottom],
  } = details[0].groups[index];
  const routes = manifest.routes.slice(first, first + count);
  const slot = document.createElement("div");
  const base = document.createElement("div");
  pane.append(slot);
  slot.append(base);
  const preview = actors(book, base, actorClass, routes, manifest);
  const offset = routes[0].offset;
  const localRoutes = routes.map((route) => ({ ...route, offset: route.offset - offset }));
  const last = localRoutes[localRoutes.length - 1];
  const data = new DataView(
    book.data.buffer.slice(offset * 6, (offset + last.offset + last.length) * 6),
  );
  for (let pose = 0; pose < data.byteLength / 6; pose++) data.setUint16(pose * 6 + 4, pose, true);
  let current: Detail | undefined;
  let loading: AbortController | undefined;
  let paint = preview;
  function select(detail?: Detail) {
    if (current === detail) return;
    current = detail;
    loading?.abort();
    loading = undefined;
    if (!detail) {
      paint = preview;
      slot.replaceChildren(base);
      return;
    }
    const controller = new AbortController();
    loading = controller;
    const group = detail.groups[index];
    // Both scene teardown and a tier change call select() and cancel this request.
    loadMapTexture(group.art, controller.signal)
      .then((target) => {
        if (controller.signal.aborted || signal.aborted) return;
        const container = document.createElement("div");
        const { scale } = detail;
        const style = {
          ...manifest,
          cell: manifest.cell * scale,
          anchorX: manifest.anchorX * scale,
          anchorY: manifest.anchorY * scale,
          density: manifest.density * scale,
        };
        paint = actors(
          { ...style, columns: detail.columns, data, sheet: target, frame: group.frame },
          container,
          actorClass,
          localRoutes,
          style,
        );
        slot.replaceChildren(container);
        refresh();
      })
      .catch(() => {
        // The base book remains painted. A later visit retries the detail page.
      });
  }
  return {
    select(detail: Detail | undefined, view: View) {
      const padding = view.padding ?? 0;
      select(
        routes.some((route) => (route.repeatDistance ?? Infinity) >= minimumRepeatDistance(view)) &&
          left <= view.right - padding &&
          right >= view.left + padding &&
          top <= view.bottom - padding &&
          bottom >= view.top + padding
          ? detail
          : undefined,
      );
    },
    hide: () => select(),
    draw: (elapsed: number, view: View) => paint(elapsed, view),
  };
}

export function loopingScene<M extends LoopManifest>(
  manifest: M,
  name: string,
  decorName: NoInfer<LoopDecor<M>>,
  actorClass: string,
  activity?: { id: string; title: string },
) {
  return async (
    pane: HTMLElement,
    signal: AbortSignal,
    refresh: () => void,
  ): Promise<StreetScene> => {
    const decorPath = manifest.decor && decorName ? `${decorName}.webp` : undefined;
    const baseDecor = decorPath ? mapAsset(decorPath) : "";
    const [base, decor] = await Promise.all([
      loadSprites(manifest, `/map/${name}.bin`, manifest.sheetPath ?? `${name}.rgba.webp`, signal),
      decorPath ? loadMapTexture(decorPath, signal) : undefined,
    ]);
    signal.throwIfAborted();
    if (decor && decorName && manifest.decor) {
      decor.setAttribute("aria-hidden", "true");
      decor.className = `scene-base-decor ${decorName}`;
      for (const [key, value] of Object.entries(manifest.decor)) {
        decor.style.setProperty(key, `${value}px`);
      }
      pane.append(decor);
    }
    const models = manifest.models;
    const codes = models && detailCodes(`${models.folder}/frames.bin`, signal, refresh);
    const book = {
      ...base,
      model:
        models && codes
          ? (frame: number) => {
              const code = codes(frame);
              if (!code) return;
              const idx = Math.abs(code) - 1;
              return {
                path: `${models.folder}/${Math.floor(idx / models.columns)}.rgba.webp`,
                columns: models.columns,
                column: idx % models.columns,
                density: models.density,
                clipped: code < 0,
              };
            }
          : undefined,
    };
    const scenery =
      decor &&
      manifest.decorTiles &&
      sceneDecor(decor, manifest.decorTiles, manifest.decorDensity ?? manifest.density);
    const details = manifest.details ?? [];
    const style = { ...manifest, activity, actorScope: name };
    const plain = details.length
      ? undefined
      : actors(book, pane, actorClass, manifest.routes, style);
    const groups = (details[0]?.groups ?? []).map((_, i) =>
      detailGroup(book, pane, actorClass, style, i, details, signal, refresh),
    );
    let previous: View | undefined;
    let decorSource = baseDecor;
    function setDecor(src: string) {
      if (!(decor instanceof HTMLImageElement) || decorSource === src) return;
      decorSource = src;
      decor.src = src;
    }
    if (decor) decor.onerror = () => setDecor(baseDecor);
    function paint(elapsed: number, view: View) {
      if (previous !== view) {
        previous = view;
        const density = view.density ?? 1;
        const tier =
          density > manifest.density
            ? (details.find((detail) => manifest.density * detail.scale >= density) ??
              details[details.length - 1])
            : undefined;
        for (const group of groups) group.select(tier, view);
        const box = manifest.decor;
        const showDecor =
          box &&
          box.left <= view.right &&
          box.left + box.width >= view.left &&
          box.top <= view.bottom &&
          box.top + box.height >= view.top;
        setDecor(tier?.decor && showDecor ? mapAsset(tier.decor) : baseDecor);
        scenery?.select(view);
      }
      plain?.(elapsed, view);
      for (const group of groups) group.draw(elapsed, view);
    }
    function hide() {
      previous = undefined;
      scenery?.hide();
      plain?.hide();
      for (const group of groups) group.hide();
      setDecor(baseDecor);
    }
    signal.addEventListener("abort", hide, { once: true });
    const animated = manifest.routes.some((route) => route.length > 1);
    return Object.assign(paint, { hide, active: () => animated });
  };
}
