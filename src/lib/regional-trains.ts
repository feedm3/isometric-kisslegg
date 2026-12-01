import { containsPoint } from "./map-footprint";
import { modelImage } from "./model-art";
import { railMasks } from "./rail-masks";
import { groundOrder, type StreetScene, type View } from "./street-sprites";
import { trains } from "./train-routes";

type Train = (typeof trains)[number];
const colours = { ice: "#c4433c", arverio: "#267da9", bodo: "#d4a72b" };

function ruralCoach(
  pane: HTMLElement,
  train: Train,
  i: number,
  masks: ReturnType<typeof railMasks>,
  refresh: () => void,
) {
  const part = i === 0 ? "rear" : i === train.cars - 1 ? "front" : "coach";
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 1;
  canvas.className = "rural-coach";
  canvas.dataset.route = train.id;
  canvas.setAttribute("aria-hidden", "true");
  canvas.hidden = true;
  pane.append(canvas);
  const context = canvas.getContext("2d");
  if (!context) throw Error("Train canvas unavailable");
  const ctx = context;
  type Heading = ReturnType<typeof modelImage>;
  let requested: Heading | undefined;
  let requestedPath = "";
  let painted: Heading | undefined;
  let paintedSamples = 2;
  let fallbackBearing = Number.NaN;
  let previousMask: ReturnType<typeof masks.at>;
  let previousDensity = 0;
  const shift = (i - (train.cars - 1) / 2) * train.pitch;
  function hide() {
    if (canvas.hidden) return;
    canvas.hidden = true;
    canvas.width = canvas.height = 1;
    requested = painted = undefined;
    requestedPath = "";
    previousDensity = 0;
    previousMask = undefined;
  }
  return {
    hide,
    draw(center: number, view: View) {
      const distance = center + shift;
      if (distance >= 0 && distance <= train.length) return hide();
      const { x, y, heading, bearing } = train.railPose(distance);
      if (x + 48 < view.left || x - 48 > view.right || y + 48 < view.top || y - 48 > view.bottom)
        return hide();
      const angle = part === "rear" ? (heading + 128) % 256 : heading;
      // Allow 25% enlargement of the small art before loading the 16x model.
      const detailed = (view.density ?? 1) > 2.5;
      const sourceDensity = detailed ? 16 : 2;
      const path = `${detailed ? "vehicle-art" : "railway-art"}/${train.id}-${Number(part !== "coach")}-${angle}.webp`;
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
        if (!next.pixels && !next.failedAt)
          void next.ready.then(() => {
            if (requested === next && next.pixels && canvas.isConnected && !canvas.hidden)
              refresh();
          });
      }
      const model = requested.pixels ? requested : painted;
      const modelSamples = requested.pixels ? sourceDensity : paintedSamples;
      const density = Math.max(1, Math.min(16, Math.ceil(view.density ?? 1)));
      const mask = masks.at(train.id, part, distance);
      canvas.hidden = false;
      canvas.style.transform = `translate(${x}px,${y}px) translate(-50%,-50%)`;
      canvas.style.zIndex = groundOrder(y);
      if (
        painted === model &&
        previousMask === mask &&
        previousDensity === density &&
        (model || fallbackBearing === bearing)
      )
        return;
      painted = model;
      paintedSamples = modelSamples;
      fallbackBearing = bearing;
      previousMask = mask;
      previousDensity = density;
      const w = model ? model.image.naturalWidth / modelSamples : 86;
      const h = model ? model.image.naturalHeight / modelSamples : 86;
      const width = Math.ceil(w * density),
        height = Math.ceil(h * density);
      if (canvas.width !== width || canvas.height !== height) {
        canvas.width = width;
        canvas.height = height;
        canvas.style.width = `${w}px`;
        canvas.style.height = `${h}px`;
      } else ctx.clearRect(0, 0, width, height);
      if (model) ctx.drawImage(model.image, 0, 0, width, height);
      else {
        ctx.save();
        ctx.translate(width / 2, height / 2);
        ctx.rotate(bearing);
        ctx.fillStyle = colours[train.id];
        ctx.fillRect(
          -train.pitch * 1.35 * density,
          -3 * density,
          train.pitch * 2.7 * density,
          6 * density,
        );
        ctx.restore();
      }
      mask?.(ctx, w, h);
    },
  };
}

export async function regionalTrains(
  pane: HTMLElement,
  signal: AbortSignal,
  refresh: () => void,
): Promise<StreetScene> {
  let pendingRefresh = 0;
  function refreshWhenReady() {
    if (pendingRefresh || signal.aborted) return;
    pendingRefresh = requestAnimationFrame(() => {
      pendingRefresh = 0;
      if (!signal.aborted) refresh();
    });
  }
  const masks = railMasks(signal, refreshWhenReady);
  const fleets = trains.map((train) => {
    const symbol = document.createElement("span");
    symbol.className = "rail-symbol";
    symbol.dataset.route = train.id;
    symbol.style.setProperty("--livery", colours[train.id]);
    symbol.title = train.title;
    symbol.setAttribute("aria-hidden", "true");
    pane.append(symbol);
    return {
      train,
      symbol,
      coaches: Array.from({ length: train.cars }, (_, i) =>
        ruralCoach(pane, train, i, masks, refreshWhenReady),
      ),
    };
  });
  const hide = () => {
    cancelAnimationFrame(pendingRefresh);
    pendingRefresh = 0;
    for (const { symbol, coaches } of fleets) {
      symbol.hidden = true;
      for (const coach of coaches) coach.hide();
    }
    masks.hide();
  };
  return Object.assign(
    (elapsed: number, view: View) => {
      const scale = view.scale ?? 1;
      for (const { train, symbol, coaches } of fleets) {
        const distance = train.position(elapsed);
        if (scale >= 0.5) {
          symbol.hidden = true;
          for (const coach of coaches) coach.draw(distance, view);
        } else {
          for (const coach of coaches) coach.hide();
          const [x, y] = train.point(elapsed);
          const length = Math.max(19 / scale, train.cars * train.pitch * 2.8);
          symbol.hidden =
            x < view.left - length / 2 ||
            x > view.right + length / 2 ||
            y < view.top - length / 2 ||
            y > view.bottom + length / 2 ||
            !containsPoint(x, y);
          if (!symbol.hidden) {
            symbol.style.width = `${length * scale}px`;
            symbol.style.transform = `translate(${x}px,${y}px) rotate(${train.railPose(distance).bearing}rad) scale(${1 / scale}) translate(-50%,-50%)`;
          }
        }
      }
      if (scale < 0.5) masks.hide();
    },
    { hide },
  );
}
