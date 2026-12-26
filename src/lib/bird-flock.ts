import {
  altitude,
  beatFrames,
  beatSeconds,
  flightHeading,
  flightPoint,
  flights,
  flightTime,
  flockPixel,
  formation,
  gooseSize,
  skeinFrame,
} from "./bird-flight";
import { shadowReach } from "./cast-shadow";
import { WORLD_LOOP_SECONDS } from "./map-clock";
import type { StreetScene, View } from "./street-sprites";

const density = 3;
const wingFrames = 3;
const size = gooseSize;

function paintGoose(
  ctx: CanvasRenderingContext2D,
  heading: number,
  back: number,
  left: number,
  wings: number,
  shadow: boolean,
) {
  // Wing tips rise 0.45 m on the upstroke and drop 0.3 m on the downstroke.
  const tip = [0.45, 0.05, -0.3][wings];
  const reach = [0.66, 0.8, 0.7][wings];
  const [dx, dy] = shadow ? shadowReach(1) : [0, 0];
  const at = (ahead: number, side: number, up: number) => {
    const height = shadow ? 0 : altitude + up * size;
    const [x, y] = flockPixel(heading, ahead * size - back, side * size + left, height);
    // The sun carries each part of the shadow by its own height.
    return [x + dx * (altitude + up * size), y + dy * (altitude + up * size)];
  };
  const shape = (points: number[][], colour: string) => {
    ctx.beginPath();
    for (const [x, y] of points) ctx.lineTo(x, y);
    ctx.closePath();
    ctx.fillStyle = colour;
    ctx.fill();
  };
  const soft = "rgba(24, 30, 38, 0.22)";
  // A greylag is about 0.85 m long with a 1.6 m wingspan.
  for (const side of [-1, 1]) {
    // Dark flight feathers behind the pale forewing.
    shape(
      [
        at(0.14, 0, 0),
        at(0.1, side * reach * 0.55, tip * 0.6),
        at(-0.06, side * reach, tip),
        at(-0.24, side * reach * 0.5, tip * 0.5),
        at(-0.17, 0, 0),
      ],
      shadow ? soft : "#4f4a43",
    );
    if (shadow) continue;
    shape(
      [
        at(0.14, 0, 0),
        at(0.1, side * reach * 0.55, tip * 0.6),
        at(0, side * reach * 0.8, tip * 0.85),
        at(-0.07, side * reach * 0.45, tip * 0.5),
        at(-0.03, 0, 0),
      ],
      side * Math.cos(heading) > 0 ? "#cfcabd" : "#b4aea1",
    );
  }
  // Body, long neck and the white rump.
  shape(
    [
      at(0.36, 0, 0),
      at(0.14, 0.1, 0),
      at(-0.24, 0.12, 0),
      at(-0.37, 0, 0),
      at(-0.24, -0.12, 0),
      at(0.14, -0.1, 0),
    ],
    shadow ? soft : "#8f8676",
  );
  if (shadow) return;
  shape([at(-0.2, 0.1, 0.02), at(-0.37, 0, 0.02), at(-0.2, -0.1, 0.02)], "#f1ede2");
  shape([at(0.35, 0.04, 0), at(0.47, 0, 0), at(0.35, -0.04, 0)], "#e8873a");
}

function skein(pane: HTMLElement, flight: (typeof flights)[number]) {
  const heading = flightHeading(flight);
  const frame = skeinFrame(heading);
  const box = document.createElement("div");
  box.className = "bird-flock";
  box.style.width = `${frame.width}px`;
  box.style.height = `${frame.height}px`;
  const strip = document.createElement("canvas");
  strip.setAttribute("aria-hidden", "true");
  strip.width = frame.width * density * wingFrames;
  strip.height = frame.height * density;
  strip.style.width = `${frame.width * wingFrames}px`;
  strip.style.height = `${frame.height}px`;
  box.append(strip);
  pane.append(box);
  const ctx = strip.getContext("2d");
  if (!ctx) throw new Error("Canvas unavailable");
  for (let wings = 0; wings < wingFrames; wings++) {
    ctx.setTransform(
      density,
      0,
      0,
      density,
      (wings * frame.width + frame.left) * density,
      frame.top * density,
    );
    for (const shadow of [true, false])
      for (const goose of formation)
        paintGoose(
          ctx,
          heading,
          goose.back,
          goose.left,
          beatFrames[(wings + goose.beat) % beatFrames.length],
          shadow,
        );
  }
  const { duration, start, end } = flight;
  const at = ([x, y]: number[]) => `translate(${x - frame.left}px,${y - frame.top}px)`;
  // Cross the map at one pace, then wait beyond its edge for the next loop.
  const flying = box.animate(
    [
      { offset: 0, transform: at(start) },
      { offset: duration / WORLD_LOOP_SECONDS, transform: at(end) },
      { offset: 1, transform: at(end) },
    ],
    { duration: WORLD_LOOP_SECONDS * 1000, iterations: Infinity },
  );
  const beat = strip.animate(
    beatFrames.map((wings, step) => ({
      offset: step / beatFrames.length,
      transform: `translateX(${-wings * frame.width}px)`,
      easing: "steps(1, jump-end)",
    })),
    { duration: beatSeconds * 1000, iterations: Infinity },
  );
  flying.pause();
  beat.pause();
  return { box, animations: [flying, beat] };
}

// The compositor flies and flaps the geese. Script only keeps them on the
// world clock, builds a skein as it nears the view and stops it with the map.
export function birdFlock(pane: HTMLElement): StreetScene {
  const skeins = flights.map((flight) => ({
    flight,
    frame: skeinFrame(flightHeading(flight)),
    shown: undefined as ReturnType<typeof skein> | undefined,
  }));
  let seen = 0;
  let last = 0;
  let watch: ReturnType<typeof setInterval> | undefined;
  function remove(item: (typeof skeins)[number]) {
    for (const animation of item.shown?.animations ?? []) animation.cancel();
    item.shown?.box.remove();
    item.shown = undefined;
  }
  function hold() {
    clearInterval(watch);
    watch = undefined;
    for (const { flight, shown } of skeins)
      for (const animation of shown?.animations ?? []) {
        animation.pause();
        animation.currentTime = flightTime(flight, last) * 1000;
      }
  }
  return Object.assign(
    (elapsed: number, view: View) => {
      const now = performance.now();
      // A single repaint of a paused map must not start the flight.
      const ticking = elapsed !== last && now - seen < 250;
      seen = now;
      last = elapsed;
      for (const item of skeins) {
        const { flight, frame } = item;
        const point = flightPoint(flight, elapsed);
        const near =
          point &&
          point[0] - frame.left < view.right + 200 &&
          point[0] - frame.left + frame.width > view.left - 200 &&
          point[1] - frame.top < view.bottom + 200 &&
          point[1] - frame.top + frame.height > view.top - 200;
        if (!near) {
          remove(item);
          continue;
        }
        item.shown ??= skein(pane, flight);
        const time = flightTime(flight, elapsed) * 1000;
        for (const animation of item.shown.animations) {
          const span = Number(animation.effect?.getTiming().duration);
          const drift = Math.abs((Number(animation.currentTime) % span) - (time % span));
          // Leave a running animation alone while it agrees with the clock.
          if (!(drift < 40 || span - drift < 40)) animation.currentTime = time;
          const running = animation.playState === "running";
          if (ticking && !running) animation.play();
          else if (!ticking && running) animation.pause();
        }
      }
      // A paused or hidden map stops calling. Freeze on the last world second.
      if (ticking)
        watch ??= setInterval(() => {
          if (performance.now() - seen > 250) hold();
        }, 250);
    },
    {
      hide() {
        clearInterval(watch);
        watch = undefined;
        for (const item of skeins) remove(item);
      },
    },
  );
}
