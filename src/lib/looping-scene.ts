import { type SheetCasts, sheetCasts } from "./cast-shadow";
import { venueJourney } from "./journey";
import { bindActor } from "./map-actor";
import { mapAsset } from "./map-asset";
import { fitWorldPeriod, WORLD_LOOP_SECONDS } from "./map-clock";
import { loadMapTexture } from "./map-texture";
import { detailCodes } from "./model-art";
import { minimumRepeatDistance } from "./resident-spacing";
import { type DecorTile, sceneDecor } from "./scene-decor";
import { sceneRefresh } from "./scene-refresh";
import { shadowedSprites } from "./shadowed-sprites";
import {
  copySheetFrame,
  loadSprites,
  type StreetScene,
  spritePoint,
  streetSprite,
  type View,
} from "./street-sprites";

type Rect = { left: number; top: number; width: number; height: number };
type Route = {
  id: string;
  offset: number;
  length: number;
  period: number;
  samplePeriod?: number;
  phase: number;
  // A stationary actor can briefly interrupt the regular gesture. Each
  // strip uses the last detail tier's density, columns and ground anchor.
  flyby?: { start: number; duration: number; poses: number[]; art: string; frame: Rect };
  point?: number[];
  repeatDistance?: number;
};
type Detail = {
  scale: number;
  columns: number;
  decor?: string;
  groups: {
    first: number;
    count: number;
    bounds: number[];
    art: string;
    frame: Rect;
    firstFrame?: number;
  }[];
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
  translucentDecor?: boolean;
  models?: { folder: string; columns: number; density: number };
  // The base frames that show a vehicle. See sheetCasts.
  casts?: SheetCasts;
};
export type LoopDecor<M extends LoopManifest> = M extends { decor: Rect } ? string : undefined;
type Book = Awaited<ReturnType<typeof loadSprites>>;
type SceneStyle = LoopManifest & { actorScope: string; sceneTitle?: string };

export function loopPosition(
  actor: Pick<Route, "period" | "phase" | "length" | "samplePeriod">,
  elapsed: number,
) {
  const fraction = (elapsed / actor.period + actor.phase) % 1;
  if (actor.samplePeriod === undefined) return fraction * actor.length;
  return Math.min(actor.length - 1, (fraction * actor.period * actor.length) / actor.samplePeriod);
}

export function loopTrack(data: DataView, positionScale: number, route: Route) {
  const actor = { ...route, period: fitWorldPeriod(route.period) };
  const frame = (pose: number) => data.getUint16(pose * 6 + 4, true);
  // These walks finish on a transparent hold. A driver can next appear at
  // the other end of town, so don't track the invisible return coordinate.
  const blank =
    !actor.point && /-(driver|recipient|shopper)$/.test(actor.id)
      ? frame(actor.offset + actor.length - 1)
      : undefined;
  // A tree can hide a walker mid-stride. Keep following a continuous walk
  // until its hidden poses include a stationary hold or the route ends.
  function endsWalk(pose: number) {
    const end = actor.offset + actor.length;
    while (pose > actor.offset && frame(pose - 1) === blank) pose--;
    if (pose === actor.offset) return true;
    for (let next = pose + 1; next < end; next++) {
      if (frame(next) !== blank) return false;
      if (data.getUint32((next - 1) * 6) === data.getUint32(next * 6)) return true;
    }
    return true;
  }
  function at(elapsed: number) {
    const position = loopPosition(actor, elapsed);
    const pose = Math.floor(position);
    const from = actor.offset + pose;
    const to = actor.offset + ((pose + 1) % actor.length);
    let mix = position - pose;
    if (blank !== undefined && (frame(from) === blank) !== (frame(to) === blank))
      mix = Math.round(mix);
    const sampled = mix < 0.5 ? from : to;
    return { from, to, mix, sampled, hidden: blank !== undefined && frame(sampled) === blank };
  }
  return {
    at,
    pointAt(elapsed: number) {
      if (actor.point) return actor.point;
      const { from, to, mix, sampled, hidden } = at(elapsed);
      if (hidden && endsWalk(sampled)) return null;
      return spritePoint(data, positionScale, from, to, mix);
    },
  };
}

// Story vehicles stand on the shadow of road traffic. A whole frame gets it
// from the model painter. A frame that scenery clips is composed with the
// shadow hidden behind the same roof or crown as the body beside it.
function vehicleCasts(book: Book, density: number, runs: SheetCasts) {
  const { shadow, whole } = sheetCasts(runs);
  const copy = (ctx: CanvasRenderingContext2D, frame: number) => {
    ctx.clearRect(0, 0, book.cell, book.cell);
    copySheetFrame(ctx, book, frame);
  };
  let sprites: ReturnType<typeof shadowedSprites> | undefined;
  // About 50 bytes for each clipped frame that came into view.
  const masks = new Map<number, Uint8Array>();
  let clipped = 0;
  const paintClipped = (ctx: CanvasRenderingContext2D) => copy(ctx, clipped);
  return {
    shadow,
    castFrame(ctx: CanvasRenderingContext2D, frame: number) {
      const base = whole(frame);
      const cast = shadow(frame);
      if (!cast || base === undefined || base === frame) return false;
      sprites ??= shadowedSprites(book.cell, density, copy);
      let mask = masks.get(frame);
      if (!mask) {
        clipped = frame;
        mask = sprites.mask(base, paintClipped);
        masks.set(frame, mask);
      }
      sprites.draw(ctx, base, undefined, cast, mask, 0);
      return true;
    },
  };
}

function actors(
  book: Book,
  pane: HTMLElement,
  className: string,
  routes: Route[],
  style: SceneStyle,
) {
  const troupe = routes.map((route) => {
    const { at, pointAt } = loopTrack(book.data, style.positionScale, route);
    const draw = streetSprite(book, pane, className, route.id, {
      ...style,
      fixedPoint: route.point,
      poses: route,
    });
    if (route.repeatDistance !== undefined)
      draw.canvas.dataset.repeatDistance = String(route.repeatDistance);
    if (route.length > 1 && !draw.canvas.dataset.mapActivity) {
      const journey = venueJourney(style.actorScope.split("/")[0], route.id);
      // A direct car selection stays with the parked vehicle even when the
      // shared story camera follows the driver on foot.
      const vehicle =
        style.actorScope === `resident-drive-${route.id}/actors` ||
        (journey && !route.id.endsWith("-driver"));
      bindActor(draw.canvas, {
        title: style.sceneTitle,
        point: route.point,
        // The camera lets go of a figure that the wide view no longer shows.
        minZoom: draw.widestZoom,
        pointAt: route.point ? undefined : pointAt,
        ...journey,
        loadRoute: vehicle ? async () => pointAt : undefined,
      });
    }
    return { ...route, at, draw };
  });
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
      const { from, to, mix, hidden } = actor.at(elapsed);
      if (actor.draw.canvas.inert !== hidden) actor.draw.canvas.inert = hidden;
      actor.draw(from, 1, view, to, mix);
    }
    previousView = view;
  }
  function invalidate() {
    previousView = undefined;
  }
  return Object.assign(draw, {
    invalidate,
    hide() {
      invalidate();
      for (const actor of troupe) actor.draw.hide();
    },
  });
}

function scaledStyle(manifest: SceneStyle, scale: number) {
  return {
    ...manifest,
    cell: manifest.cell * scale,
    anchorX: manifest.anchorX * scale,
    anchorY: manifest.anchorY * scale,
    density: manifest.density * scale,
  };
}

// One short strip per reacting actor, only near an actual pass. Keep the
// ordinary tier warm so a late download or a quick reversal never leaves
// an empty nest or an empty spot in the playground.
function flybyStrip(
  manifest: SceneStyle,
  route: Route,
  strip: NonNullable<Route["flyby"]>,
  detail: Detail,
  data: Book["data"],
  actorClass: string,
  refresh: () => void,
) {
  let loading: AbortController | undefined;
  let ready: { sprite: ReturnType<typeof streetSprite>; container: HTMLDivElement } | undefined;
  function hide() {
    if (!loading) return;
    loading.abort();
    loading = undefined;
    ready = undefined;
  }
  return {
    hide,
    draw(elapsed: number, view: View) {
      const age = (elapsed - strip.start + WORLD_LOOP_SECONDS) % WORLD_LOOP_SECONDS;
      if (age >= strip.duration && age < WORLD_LOOP_SECONDS - 4) {
        hide();
        return;
      }
      if (!loading) {
        const controller = new AbortController();
        loading = controller;
        loadMapTexture(strip.art, controller.signal)
          .then((sheet) => {
            if (controller.signal.aborted) return;
            const style = scaledStyle(manifest, detail.scale);
            const point = route.point ?? spritePoint(data, style.positionScale, 0, 0, 0);
            const container = document.createElement("div");
            const sprite = streetSprite(
              { ...style, sheet, columns: detail.columns, frame: strip.frame, data },
              container,
              actorClass,
              route.id,
              { ...style, fixedPoint: point, poses: { offset: 0, length: 1 } },
            );
            // A schoolchild is selectable as a moving actor even though
            // the gesture itself stays put. Preserve the same follow mode.
            if (route.length > 1 && !sprite.canvas.dataset.mapActivity)
              bindActor(sprite.canvas, {
                title: style.sceneTitle,
                point: route.point,
                pointAt: route.point
                  ? undefined
                  : loopTrack(data, style.positionScale, route).pointAt,
                minZoom: sprite.widestZoom,
              });
            ready = { sprite, container };
            refresh();
          })
          .catch(() => {
            // The normal cycle continues until the next approach.
          });
      }
      if (!ready || age >= strip.duration) return;
      const sample = Math.round((age * (strip.poses.length - 1)) / strip.duration);
      ready.sprite(strip.poses[sample], 1, view);
      return ready.container;
    },
  };
}

// Reuse the base coordinates. Most detail pages hold one image per pose.
// A page with firstFrame shares the preview's deduplicated frame order.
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
    firstFrame,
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
  for (let pose = 0; pose < data.byteLength / 6; pose++) {
    const at = pose * 6 + 4;
    const frame = firstFrame === undefined ? pose : data.getUint16(at, true) - firstFrame;
    data.setUint16(at, frame, true);
  }
  let current: Detail | undefined;
  let loading: AbortController | undefined;
  const fallback = { container: base, paint: preview };
  let ordinary = fallback;
  let attached = base;
  let showFlyby = false;
  const [route] = localRoutes;
  const flyby =
    route.flyby &&
    flybyStrip(
      manifest,
      route,
      route.flyby,
      details[details.length - 1],
      data,
      actorClass,
      refresh,
    );
  function attach(container: HTMLDivElement) {
    if (attached === container) return;
    const focused = attached.contains(document.activeElement) && document.activeElement;
    slot.replaceChildren(container);
    attached = container;
    if (focused instanceof HTMLCanvasElement) {
      for (const canvas of container.querySelectorAll("canvas")) {
        if (canvas.dataset.actor === focused.dataset.actor) canvas.focus({ preventScroll: true });
      }
    }
  }
  function select(detail?: Detail) {
    if (current === detail) return;
    current = detail;
    loading?.abort();
    loading = undefined;
    if (!detail) {
      ordinary = fallback;
      return;
    }
    const controller = new AbortController();
    loading = controller;
    const group = detail.groups[index];
    // Both scene teardown and a tier change call select() and cancel this request.
    // A visible base pose is already in place. Let first poses in the
    // rest of the camera precede the intermediate, high-DPI replacement.
    const priority = detail === details.at(-1) ? "auto" : "low";
    loadMapTexture(group.art, controller.signal, priority, signal)
      .then((target) => {
        if (controller.signal.aborted || signal.aborted) return;
        const container = document.createElement("div");
        const style = scaledStyle(manifest, detail.scale);
        const next = actors(
          { ...style, columns: detail.columns, data, sheet: target, frame: group.frame },
          container,
          actorClass,
          localRoutes,
          style,
        );
        ordinary = { container, paint: next };
        refresh();
      })
      .catch(() => {
        // The base book remains painted. A later visit retries the detail page.
      });
  }
  return {
    select(detail: Detail | undefined, view: View) {
      const padding = view.padding ?? 0;
      const visible =
        left <= view.right - padding &&
        right >= view.left + padding &&
        top <= view.bottom - padding &&
        bottom >= view.top + padding;
      // Below native zoom the wave is less than a pixel. Keep the usual
      // figures there even when a whole town fits on a high-DPI screen.
      showFlyby = visible && (view.scale ?? 1) >= 1;
      if (!showFlyby) flyby?.hide();
      // A newly exposed group doesn't need the tier we are leaving.
      if (view.deferDetail && !current) return;
      select(
        visible &&
          routes.some((route) => (route.repeatDistance ?? Infinity) >= minimumRepeatDistance(view))
          ? detail
          : undefined,
      );
    },
    hide() {
      flyby?.hide();
      select();
      attach(base);
    },
    draw(elapsed: number, view: View) {
      // Keep the old image attached until the replacement has pixels.
      const special = showFlyby && flyby?.draw(elapsed, view);
      if (!special) ordinary.paint(elapsed, view);
      attach(special || ordinary.container);
    },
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
      decorPath ? loadMapTexture(decorPath, signal, "high") : undefined,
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
    const codes =
      models &&
      detailCodes(`${models.folder}/frames.bin`, signal, () => {
        // The camera can stay still while the model index loads. Give parked
        // cars and other single poses one chance to replace their base art.
        plain?.invalidate();
        refresh();
      });
    const casts = models && manifest.casts && vehicleCasts(base, manifest.density, manifest.casts);
    const book = {
      ...base,
      ...casts,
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
      sceneDecor(
        decor,
        manifest.decorTiles,
        manifest.decorDensity ?? manifest.density,
        manifest.translucentDecor,
      );
    const details = manifest.details ?? [];
    const style = { ...manifest, activity, actorScope: name, sceneTitle: pane.dataset.sceneTitle };
    const plain = details.length
      ? undefined
      : actors(book, pane, actorClass, manifest.routes, style);
    const sheets = sceneRefresh(refresh);
    const groups = (details[0]?.groups ?? []).map((_, i) =>
      detailGroup(book, pane, actorClass, style, i, details, signal, sheets.request),
    );
    let previous: View | undefined;
    let decorSource = baseDecor;
    function setDecor(src: string) {
      if (!(decor instanceof HTMLImageElement) || decorSource === src) return;
      decorSource = src;
      decor.fetchPriority = "auto";
      decor.src = src;
    }
    if (decor) decor.onerror = () => setDecor(baseDecor);
    function paint(elapsed: number, view: View) {
      sheets.cancel();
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
      sheets.cancel();
      codes?.hide();
      previous = undefined;
      scenery?.hide();
      plain?.hide();
      for (const group of groups) group.hide();
      setDecor(baseDecor);
    }
    signal.addEventListener("abort", hide, { once: true });
    const animated = manifest.routes.some((route) => route.length > 1);
    return Object.assign(paint, { hide, active: () => animated, unloadable: true });
  };
}
