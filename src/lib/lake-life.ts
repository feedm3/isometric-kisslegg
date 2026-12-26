import { closeSplash, shoals, swimPhase, tilt, wake, wakeSeconds } from "./lake-motion";
import { paintShoal, paintSplash, paintWake } from "./lake-paint";
import { type MapClock, worldPhase } from "./map-clock";
import type { AtlasTiles } from "./map-tiles";
import type { StreetScene, View } from "./street-sprites";

const circle = Math.PI * 2;

function patch(pane: HTMLElement, name: string) {
  const canvas = document.createElement("canvas");
  const ctx = canvas.getContext("2d");
  if (!ctx) throw Error("No 2D context");
  canvas.className = name;
  canvas.setAttribute("aria-hidden", "true");
  canvas.width = canvas.height = 1;
  canvas.hidden = true;
  pane.append(canvas);
  function hide() {
    if (canvas.hidden) return;
    canvas.hidden = true;
    canvas.width = canvas.height = 1;
  }
  const at = (x: number, y: number, w: number, h: number, density: number) => {
    const width = Math.ceil(w * density),
      height = Math.ceil(h * density);
    if (canvas.width !== width || canvas.height !== height) {
      canvas.width = width;
      canvas.height = height;
    }
    if (canvas.style.width !== `${w}px`) {
      canvas.style.width = `${w}px`;
      canvas.style.height = `${h}px`;
    }
    if (canvas.hidden) canvas.hidden = false;
    canvas.style.transform = `translate3d(${x - w / 2}px,${y - h / 2}px,0)`;
    ctx.setTransform(width / w, 0, 0, height / h, width / 2, height / 2);
    ctx.clearRect(-w / 2, -h / 2, w, h);
    return ctx;
  };
  return { hide, at };
}

// Reject roofs, reeds and shorelines using the actual painted terrain at
// the centre and around the wave. One 17-pixel read only on a single tap.
function openWater(tiles: AtlasTiles, x: number, y: number, radius: number) {
  const strip = document.createElement("canvas");
  strip.width = 17;
  strip.height = 1;
  const c = strip.getContext("2d");
  if (!c) return false;
  try {
    if (!tiles.sample(x, y, c, 0)) return false;
    for (let i = 0; i < 16; i++) {
      const r = radius * (i < 8 ? 0.55 : 1.05);
      const angle = (i * circle) / 8;
      if (!tiles.sample(x + r * Math.cos(angle), y + r * tilt * Math.sin(angle), c, i + 1))
        return false;
    }
    const pixels = c.getImageData(0, 0, 17, 1).data;
    for (let i = 0; i < pixels.length; i += 4) {
      const r = pixels[i],
        g = pixels[i + 1],
        b = pixels[i + 2];
      if (g < 125 || g - r < 42 || b - g < 1 || b - g > 33 || pixels[i + 3] !== 255) return false;
    }
    return true;
  } catch {
    // An unreadable tile should never interfere with map controls.
    return false;
  }
}

function nearby(view: View, x: number, y: number, w: number, h: number) {
  // The loading margin can be wider than a phone at inspection zoom.
  // A local vector patch needs no network lead, only its visible pixels.
  const padding = view.padding ?? 0;
  return (
    view.left + padding <= x + w &&
    view.right - padding >= x - w &&
    view.top + padding <= y + h &&
    view.bottom - padding >= y - h
  );
}

export function lakeLife(pane: HTMLElement, refresh: () => void): StreetScene {
  const schools = shoals.map((school) => ({
    ...school,
    art: patch(pane, "fish-shoal"),
  }));
  type Splash = {
    x: number;
    y: number;
    radius: number;
    start: number;
    age: () => number;
    art: ReturnType<typeof patch>;
  };
  const ripples: Splash[] = [];
  const spare: Splash["art"][] = [];
  let trail: ReturnType<typeof patch> | undefined;
  function release(splash: Splash) {
    splash.art.hide();
    spare.push(splash.art);
  }
  let active = false;
  function hide() {
    for (const school of schools) school.art.hide();
    trail?.hide();
    for (const splash of ripples) release(splash);
    ripples.length = 0;
    active = false;
  }
  function tap(x: number, y: number, clock: MapClock, view: View, tiles: AtlasTiles) {
    const radius = Math.max(4, Math.min(24, 58 / (view.scale ?? 1)));
    if (!openWater(tiles, x, y, radius)) return false;
    // Keep at most three wave fronts, including their backing stores.
    const reuse = ripples.length >= 3 ? ripples.shift() : undefined;
    const now = clock.timestamp();
    ripples.push({
      x,
      y,
      radius,
      start: worldPhase(now),
      age: () => (clock.timestamp() - now) / 1000,
      art: reuse?.art ?? spare.pop() ?? patch(pane, "lake-ripple"),
    });
    return true;
  }
  function paint(time: number, view: View) {
    const density = Math.min(24, Math.ceil(view.density ?? 1));
    let swimming = false;
    let showingWake = false;
    for (const school of schools) {
      const { x, y, start, art } = school;
      if (!nearby(view, x, y, 25, 14)) {
        art.hide();
        continue;
      }
      swimming = true;
      const phase = swimPhase(school, time);
      const u = x + 12 * Math.sin(phase),
        v = y + 8 * tilt * Math.cos(phase);
      if (!nearby(view, u, v, 12, 8)) {
        art.hide();
        continue;
      }
      const heading = Math.atan2(-8 * Math.sin(phase), 12 * Math.cos(phase));
      let scare = 0;
      for (const splash of ripples) {
        const age = splash.age();
        if (age < 0 || age >= 2) continue;
        if (!closeSplash(school, splash.start, splash.x, splash.y)) continue;
        scare = Math.max(scare, Math.sin(Math.sqrt(age / 2) * Math.PI) ** 2);
      }
      const reaction = wake(school, time, heading);
      paintShoal(art.at(u, v, 24, 16, density), time + start, heading, scare, reaction);
      if (reaction && reaction.age < wakeSeconds && scare < 1) {
        const cx = school.splash.x + reaction.contact.dx / 2;
        const cy = school.splash.y + (reaction.contact.dy * tilt) / 2;
        if (!nearby(view, cx, cy, 9, 6)) continue;
        // The three lakes are far apart. Reuse one patch for the visible pass.
        trail ??= patch(pane, "lake-wake");
        paintWake(trail.at(cx, cy, 18, 12, density), reaction, 1 - scare);
        showingWake = true;
      }
    }
    if (!showingWake) trail?.hide();
    const wasActive = active;
    for (let i = ripples.length - 1; i >= 0; i--) {
      const { x, y, radius, art } = ripples[i];
      const age = ripples[i].age();
      if (age < 0 || age >= 2 || !nearby(view, x, y, radius, radius)) {
        release(ripples[i]);
        ripples.splice(i, 1);
        continue;
      }
      const c = art.at(x, y, 2.1 * radius, 1.55 * radius, Math.min(density, 128 / radius));
      paintSplash(c, age, radius);
    }
    active = swimming || ripples.length > 0;
    // Return a stationary lake to sleep after the last wave has subsided.
    if (wasActive && !active) queueMicrotask(refresh);
  }
  return Object.assign(paint, { hide, active: () => active, tap });
}
