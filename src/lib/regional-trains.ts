import {
  type CastShadow,
  coachShadow,
  paintShadow,
  shadowBounds,
  shadowReach,
} from "./cast-shadow";
import { bindActor } from "./map-actor";
import { tileCoverage } from "./map-footprint";
import { modelImage, vehicleArtDensity } from "./model-art";
import { hiddenCoach, railMasks } from "./rail-masks";
import type { StationHandoff } from "./station";
import { groundOrder, type StreetScene, type View } from "./street-sprites";
import { coachPadding, trainMaskScale, trains } from "./train-routes";

type Train = (typeof trains)[number];

// Where the shadow of a hidden part of a coach falls, from its sill to its
// roof, and the soft rim on the side facing the sun.
const hiddenShade = [-1, 0, 1, 2, 3, 4].map((height) => {
  const [x, y] = shadowReach(height);
  return [x, y] as const;
});

function ruralCoach(
  pane: HTMLElement,
  train: Train,
  i: number,
  masks: ReturnType<typeof railMasks>,
  refresh: () => void,
  handoff: StationHandoff,
  budget: { pixels: number },
) {
  const part = i === 0 ? "rear" : i === train.coaches.length - 1 ? "front" : "coach";
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 1;
  canvas.className = "rural-coach";
  canvas.dataset.route = train.id;
  bindActor(canvas, train.actor);
  canvas.hidden = true;
  pane.append(canvas);
  const context = canvas.getContext("2d");
  if (!context) throw Error("Train canvas unavailable");
  const ctx = context;
  type Heading = ReturnType<typeof modelImage>;
  let requested: Heading | undefined;
  let requestedPath = "";
  let fallback: Heading | undefined;
  let painted: Heading | undefined;
  let paintedSamples = 2;
  let previousMask: ReturnType<typeof masks.at>;
  let previousDensity = 0;
  let previousCast: CastShadow | undefined;
  let shadow: HTMLCanvasElement | undefined;
  function releaseShadow() {
    previousCast = undefined;
    if (!shadow) return;
    budget.pixels += shadow.width * shadow.height;
    shadow.width = shadow.height = 1;
    shadow = undefined;
  }

  function drawShadow(cast: CastShadow, density: number, reusable: boolean) {
    const { width, height } = canvas;
    if (!reusable || previousCast !== cast) releaseShadow();
    if (shadow) {
      ctx.drawImage(shadow, 0, 0);
      return;
    }
    paintShadow(ctx, cast, density, width / 2, height / 2);
    if (!reusable) return;
    // Wait for a second paint at the same heading before allocating. Copy
    // the entire uncut shadow at 1:1, including the soft rim at the ends.
    if (previousCast === cast && width * height <= budget.pixels) {
      const copy = document.createElement("canvas");
      copy.width = width;
      copy.height = height;
      const target = copy.getContext("2d");
      if (!target) return;
      copy.addEventListener("contextlost", () => {
        if (shadow === copy) releaseShadow();
      });
      target.drawImage(canvas, 0, 0);
      shadow = copy;
      budget.pixels -= width * height;
    }
    previousCast = cast;
  }

  const { shift } = train.coaches[i];
  function hide() {
    if (!requested && canvas.hidden) return;
    releaseShadow();
    canvas.hidden = true;
    canvas.width = canvas.height = 1;
    requested = fallback = painted = undefined;
    requestedPath = "";
    previousDensity = 0;
    previousMask = undefined;
  }
  return {
    hide,
    draw(center: number, view: View) {
      const distance = center + shift;
      const masked = (view.scale ?? 1) >= trainMaskScale;
      const inYard = distance >= 0 && distance <= train.length;
      // Keep an existing wide-view coach moving until the first station paint.
      if (masked && inYard && (handoff.preview || !requested)) return hide();
      const { x, y, heading } = train.coachPose(distance, i);
      if (
        x + coachPadding < view.left ||
        x - coachPadding > view.right ||
        y + coachPadding < view.top ||
        y - coachPadding > view.bottom ||
        tileCoverage(x - coachPadding, y - coachPadding, x + coachPadding, y + coachPadding) ===
          "outside"
      )
        return hide();
      const angle = part === "rear" ? (heading + 128) % 256 : heading;
      // Allow 25% enlargement of the small art before loading the 16x model.
      const detailed = masked && !inYard && (view.density ?? 1) > 2.5;
      const sourceDensity = detailed ? vehicleArtDensity : 2;
      const file = `${train.id}-${Number(part !== "coach")}-${angle}.webp`;
      const path = `${detailed ? "vehicle-art" : "railway-art"}/${file}`;
      // Each visible coach owns its heading. Its model can leave the shared
      // idle-image cache while another train is drawing on the same frame.
      if (
        !requested ||
        requestedPath !== path ||
        (requested.failedAt !== undefined && performance.now() - requested.failedAt >= 30000)
      ) {
        const next = modelImage(path);
        requestedPath = path;
        requested = next;
        fallback = undefined;
        if (!next.pixels)
          void next.ready.then(async () => {
            if (requested !== next || !canvas.isConnected) return;
            if (detailed && !next.pixels) {
              fallback = modelImage(`railway-art/${file}`);
              await fallback.ready;
            }
            if (requested === next && (next.pixels || fallback?.pixels)) refresh();
          });
      }
      const loaded = requested.pixels ? requested : fallback?.pixels ? fallback : undefined;
      const model = loaded ?? painted;
      canvas.style.transform = `translate(${x}px,${y}px) translate(-50%,-50%)`;
      canvas.style.zIndex = groundOrder(y);
      if (!model?.image) {
        canvas.hidden = !inYard || !handoff.preview;
        if (inYard) handoff.preview?.(ctx, train.stationRoute(i), distance);
        return;
      }
      const modelSamples = loaded ? (loaded === requested ? sourceDensity : 2) : paintedSamples;
      const density = Math.max(1, Math.min(vehicleArtDensity, Math.ceil(view.density ?? 1)));
      const mask = masked && !inYard ? masks.at(train.id, part, distance) : undefined;
      canvas.hidden = false;
      if (painted === model && previousMask === mask && previousDensity === density) return;
      painted = model;
      paintedSamples = modelSamples;
      previousMask = mask;
      previousDensity = density;
      const artWidth = model.image.width / modelSamples;
      const artHeight = model.image.height / modelSamples;
      const paintWidth = Math.ceil(artWidth * density),
        paintHeight = Math.ceil(artHeight * density);
      // The shadow reaches past the tight crop. Add whole samples evenly so
      // the centre stays on the ground anchor and the artwork stays crisp.
      const cast = coachShadow(train.coaches[i].length, angle, true, part === "coach");
      const reach = shadowBounds(cast);
      const extra = (far: number, painted: number) =>
        Math.max(0, Math.ceil(far * density - painted / 2));
      const padX = extra(Math.max(reach.right, -reach.left), paintWidth);
      const padY = extra(Math.max(reach.bottom, -reach.top), paintHeight);
      const width = paintWidth + 2 * padX,
        height = paintHeight + 2 * padY;
      const w = artWidth + (2 * padX) / density;
      const h = artHeight + (2 * padY) / density;
      if (canvas.width !== width || canvas.height !== height) {
        releaseShadow();
        canvas.width = width;
        canvas.height = height;
        canvas.style.width = `${w}px`;
        canvas.style.height = `${h}px`;
      } else ctx.clearRect(0, 0, width, height);
      const full = density === vehicleArtDensity && modelSamples === vehicleArtDensity;
      drawShadow(cast, density, full && !!mask && mask !== hiddenCoach);
      // Nothing hidden behind a tree or roof may shade the crown in front of it.
      const cut = mask?.(ctx, w, h, hiddenShade);
      ctx.drawImage(model.image, padX, padY, paintWidth, paintHeight);
      mask?.(ctx, w, h, undefined, full ? cut : undefined);
    },
  };
}

export async function regionalTrains(
  pane: HTMLElement,
  signal: AbortSignal,
  refresh: () => void,
  handoff: StationHandoff,
): Promise<StreetScene> {
  handoff.refreshRailway = refresh;
  let pendingRefresh = 0;
  function refreshWhenReady() {
    if (pendingRefresh || signal.aborted) return;
    pendingRefresh = requestAnimationFrame(() => {
      pendingRefresh = 0;
      if (!signal.aborted) refresh();
    });
  }
  const masks = railMasks(signal, refreshWhenReady);
  // At most 16 MiB of RGBA shadow pixels across all visible trains.
  const budget = { pixels: 4 * 1024 * 1024 };
  const fleets = trains.map((train) => ({
    train,
    coaches: train.coaches.map((_, i) =>
      ruralCoach(pane, train, i, masks, refreshWhenReady, handoff, budget),
    ),
  }));
  const hide = () => {
    cancelAnimationFrame(pendingRefresh);
    pendingRefresh = 0;
    for (const { coaches } of fleets) for (const coach of coaches) coach.hide();
    masks.hide();
  };
  return Object.assign(
    (elapsed: number, view: View) => {
      if ((view.scale ?? 1) < trainMaskScale) masks.hide();
      for (const { train, coaches } of fleets) {
        const distance = train.position(elapsed);
        for (const coach of coaches) coach.draw(distance, view);
      }
    },
    { hide },
  );
}
