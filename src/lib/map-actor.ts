import type { MapActivity, RegisteredActivity } from "./map-activities";

type MapActor = {
  id?: string;
  title?: string;
  location?: string;
  point?: number[];
  zoom?: number;
  minZoom?: number | (() => number);
  pointAt?: MapActivity["pointAt"];
  loadRoute?: NonNullable<MapActivity["picked"]>["loadRoute"];
  storyAt?: MapActivity["storyAt"];
  createTrack?: () => NonNullable<MapActivity["pointAt"]>;
};

const actors = new WeakMap<HTMLCanvasElement, MapActor>();
const selector = "canvas[data-map-activity], canvas[data-map-actor]";

export function bindActor(canvas: HTMLCanvasElement, actor: MapActor) {
  actors.set(canvas, actor);
  canvas.dataset.mapActor = "";
  const title =
    actor.title ?? canvas.closest<HTMLElement>("[data-scene-title]")?.dataset.sceneTitle;
  canvas.removeAttribute("aria-hidden");
  canvas.setAttribute("role", "button");
  canvas.setAttribute("aria-label", title ?? "Kartenszene ansehen");
  canvas.tabIndex = -1;
}

// A canvas can be much larger than its drawing. Read only the small area around
// the press, excluding the CSS padding around a cropped high-resolution model.
function hitDistance(canvas: HTMLCanvasElement, x: number, y: number, radius: number) {
  if (
    canvas.hidden ||
    canvas.inert ||
    !canvas.width ||
    !canvas.height ||
    canvas.style.opacity === "0"
  )
    return Infinity;
  const box = canvas.getBoundingClientRect();
  if (
    !box.width ||
    !box.height ||
    x < box.left - radius ||
    x > box.right + radius ||
    y < box.top - radius ||
    y > box.bottom + radius
  )
    return Infinity;
  // Riders rotate about the centre of a square canvas during a jump.
  // Undo the rotation before testing its pixels.
  if (canvas.style.transform.includes("rotate(")) {
    const { a, b } = new DOMMatrix(canvas.style.transform);
    const side = box.width / (Math.abs(a) + Math.abs(b));
    const u = x - box.x - box.width / 2;
    const v = y - box.y - box.height / 2;
    x = box.x + side / 2 + u * a + v * b;
    y = box.y + side / 2 + v * a - u * b;
    box.width = box.height = side;
  }
  const style = canvas.style;
  // The ground anchor need not sit at the centre of a cropped sheet.
  const scaleX = style.padding ? box.width / Number.parseFloat(style.width) : 0;
  const scaleY = style.padding ? box.height / Number.parseFloat(style.height) : 0;
  const insetX = scaleX && scaleX * Number.parseFloat(style.paddingLeft);
  const insetY = scaleY && scaleY * Number.parseFloat(style.paddingTop);
  const right = scaleX && scaleX * Number.parseFloat(style.paddingRight);
  const bottom = scaleY && scaleY * Number.parseFloat(style.paddingBottom);
  const dx = (box.width - insetX - right) / canvas.width;
  const dy = (box.height - insetY - bottom) / canvas.height;
  const cx = x - box.left - insetX;
  const cy = y - box.top - insetY;
  const left = Math.max(0, Math.floor((cx - radius) / dx));
  const top = Math.max(0, Math.floor((cy - radius) / dy));
  const width = Math.min(canvas.width, Math.ceil((cx + radius) / dx)) - left;
  const height = Math.min(canvas.height, Math.ceil((cy + radius) / dy)) - top;
  if (width <= 0 || height <= 0) return Infinity;
  const data = canvas.getContext("2d")?.getImageData(left, top, width, height).data;
  if (!data) return Infinity;
  let best = Infinity;
  for (let i = 3; i < data.length; i += 4) {
    if (data[i] < 48) continue;
    const pixel = i >> 2;
    // At maximum zoom one fallback pixel can be 16 CSS pixels wide.
    // Measure to its painted area so even a press in the corner counts.
    const u = Math.max(0, Math.abs((left + (pixel % width) + 0.5) * dx - cx) - dx / 2);
    const v = Math.max(0, Math.abs((top + Math.floor(pixel / width) + 0.5) * dy - cy) - dy / 2);
    best = Math.min(best, u * u + v * v);
  }
  return Math.sqrt(best);
}

function actorAt(node: HTMLElement, event: MouseEvent) {
  const { clientX, clientY, target } = event;
  let nearest: HTMLCanvasElement | undefined;
  let distance = window.matchMedia("(pointer: coarse)").matches ? 22 : 7;
  if (target instanceof HTMLCanvasElement && target.matches(selector)) {
    const d = hitDistance(target, clientX, clientY, distance);
    if (d < 1) return { canvas: target, distance: d };
    if (d < distance) {
      nearest = target;
      distance = d;
    }
  }
  for (const canvas of node.querySelectorAll<HTMLCanvasElement>(selector)) {
    if (canvas === target) continue;
    const d = hitDistance(canvas, clientX, clientY, distance);
    if (d < distance) {
      nearest = canvas;
      distance = d;
    }
  }
  return nearest && { canvas: nearest, distance };
}

function painted(canvas: HTMLCanvasElement) {
  return (
    !canvas.hidden &&
    !canvas.inert &&
    canvas.width &&
    canvas.height &&
    canvas.style.opacity !== "0" &&
    canvas
      .getContext("2d")
      ?.getImageData(0, 0, canvas.width, canvas.height)
      .data.some((v, i) => i % 4 === 3 && v >= 48)
  );
}

// A busy street can contain hundreds of actors. Enter from the map, then
// use the arrows to browse the visible ones without adding a Tab stop per actor.
function focusActor(node: HTMLElement, current?: HTMLCanvasElement, step = 1) {
  const view = node.getBoundingClientRect();
  const list = Array.from(node.querySelectorAll<HTMLCanvasElement>(selector));
  let i = current ? list.indexOf(current) : -1;
  for (let n = 0; n < list.length; n++) {
    i = (i + step + list.length) % list.length;
    const canvas = list[i];
    const box = canvas.getBoundingClientRect();
    if (
      box.right <= view.left ||
      box.left >= view.right ||
      box.bottom <= view.top ||
      box.top >= view.bottom ||
      !box.width ||
      !box.height ||
      !painted(canvas)
    )
      continue;
    canvas.focus({ preventScroll: true });
    return;
  }
}

export function actorPicker(
  node: HTMLElement,
  activities: RegisteredActivity[],
  seconds: () => number,
  pick: (activity: MapActivity) => void,
  signal: AbortSignal,
  enabled: () => boolean,
) {
  const registered = new Map(activities.map((activity) => [activity.id, activity]));
  function resolve(canvas?: HTMLCanvasElement): MapActivity | undefined {
    if (!canvas) return;
    const actor = actors.get(canvas);
    const sceneId = canvas.closest<HTMLElement>("[data-scene-id]")?.dataset.sceneId;
    const id = canvas.dataset.mapActivity ?? actor?.id ?? sceneId ?? "";
    const scene = registered.get(id);
    const picked: NonNullable<MapActivity["picked"]> = {
      anchor: actor?.point,
      repeatDistance:
        canvas.dataset.repeatDistance === undefined
          ? undefined
          : Number(canvas.dataset.repeatDistance),
      loadRoute: actor?.loadRoute,
      minZoom: typeof actor?.minZoom === "function" ? actor.minZoom() : actor?.minZoom,
    };
    // A gesture must never reuse the previous trip's lap guard.
    const pointAt = actor?.createTrack?.() ?? actor?.pointAt;
    // A fixed companion such as the fire engine can share the story camera.
    // Moving actors and ordinary companion cells keep their own targets.
    const discovery = scene?.discovery && "point" in scene.view ? scene.view : undefined;
    if (
      canvas.dataset.mapActivity ||
      (!pointAt && scene && (!actor?.point || discovery?.reframeOnPick))
    ) {
      if (discovery) picked.anchor = discovery.point;
      return scene && { ...scene, picked };
    }
    const title = scene?.title ?? actor?.title;
    const point = actor?.point ?? pointAt?.(seconds());
    if (!actor || !title || !point) return;
    return {
      id,
      title,
      picked,
      location: actor.location ?? scene?.location ?? "",
      pointAt,
      storyAt: actor.storyAt,
      view: { point, zoom: actor.zoom ?? 4.5 },
    };
  }
  // Record the actor on contact. By release a fast car can have moved beyond
  // the finger or handed over to the next road patch. Leaflet still decides
  // whether the gesture was a click, a drag or a pinch.
  let press: MapActivity | null | undefined;
  let nearby = false;
  const pane = node.querySelector(".leaflet-map-pane");
  let catchingPan = false;
  let firstTap: { x: number; y: number } | undefined;
  let secondTap = false;
  let pending: number | undefined;
  function cancel() {
    window.clearTimeout(pending);
    firstTap = undefined;
    secondTap = false;
  }
  signal.addEventListener("abort", cancel, { once: true });
  document.addEventListener(
    "pointerdown",
    (event) => {
      const first = firstTap;
      cancel();
      secondTap =
        !!first &&
        event.pointerType === "touch" &&
        event.isPrimary &&
        Math.hypot(event.clientX - first.x, event.clientY - first.y) < 22;
    },
    { capture: true, signal },
  );
  node.addEventListener(
    "pointerdown",
    (event) => {
      // A tap that arrests a fling should leave the controls hidden.
      catchingPan = !!pane?.classList.contains("leaflet-pan-anim");
      const hit =
        enabled() && event.isPrimary && event.button === 0 ? actorAt(node, event) : undefined;
      press = resolve(hit?.canvas) ?? null;
      nearby = event.pointerType === "touch" && !!hit && hit.distance >= 1;
    },
    { capture: true, passive: true, signal },
  );
  node.addEventListener(
    "keydown",
    (event) => {
      if (!enabled() || event.altKey || event.ctrlKey || event.metaKey) return;
      const canvas = event.target;
      if (canvas === node && event.key === "Enter") {
        event.preventDefault();
        if (!event.repeat) focusActor(node);
        return;
      }
      if (!(canvas instanceof HTMLCanvasElement) || !canvas.matches(selector)) return;
      if (event.key === "Escape") {
        event.stopPropagation();
        node.focus({ preventScroll: true });
        return;
      }
      if (["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"].includes(event.key)) {
        event.preventDefault();
        event.stopPropagation();
        focusActor(node, canvas, event.key === "ArrowLeft" || event.key === "ArrowUp" ? -1 : 1);
        return;
      }
      if (event.key !== "Enter" && event.key !== " ") return;
      event.preventDefault();
      if (event.repeat || !painted(canvas)) return;
      const activity = resolve(canvas);
      if (activity) pick(activity);
    },
    { signal },
  );
  function click(event: MouseEvent, emptyTap: () => void, zoom: () => void) {
    if (!enabled()) return;
    const activity = press === undefined ? resolve(actorAt(node, event)?.canvas) : press;
    press = undefined;
    if (secondTap) {
      cancel();
      // Some WebKit versions emit two mouse clicks after touch input. Give
      // native double-click zoom first chance to cancel this fallback.
      pending = window.setTimeout(zoom, 60);
      return;
    }
    if (!activity && (catchingPan || event.detail >= 2)) return;
    // Give double-tap zoom priority on empty ground and near an actor.
    // A direct hit on painted pixels still selects immediately.
    if (!activity || nearby) {
      firstTap = { x: event.clientX, y: event.clientY };
      pending = window.setTimeout(() => {
        firstTap = undefined;
        if (!enabled()) return;
        if (activity) pick(activity);
        else emptyTap();
      }, 220);
    } else pick(activity);
  }
  return { click, cancel };
}
