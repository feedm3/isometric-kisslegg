// Road traffic, trains and gliders redraw at the display rate. A phone that
// keeps missing frames spends its time on those redraws and falls further
// behind. Step them at 30 Hz there and return to the display rate once the
// device keeps up. This only chooses which animation frames paint. Every
// painted pose still reads the shared map clock.
const windowMs = 1000;
const slowGap = 21; // more than a quarter of 60 Hz frames missed
const calmGap = 17.5;
const slowWindows = 3;
const firstPatience = 10;
const hintedPatience = 60; // a device that reports little memory has to prove more
const longestPatience = 160;
const reducedStep = 30; // every second 60 Hz frame, every third at 90 Hz
const pauseGap = 250;

// Only a small memory class starts a device at the reduced pace. A core count
// does not: weak phones report four to eight cores, while virtual machines and
// shared runners that keep up report two. Measured frame gaps decide the rest.
export function lowEndDevice(device: { deviceMemory?: number }) {
  return (device.deviceMemory ?? 8) <= 2;
}

export function framePace(startReduced: boolean, changed?: (reduced: boolean) => void) {
  let reduced = startReduced;
  let previous: number | undefined;
  let painted = -Infinity;
  let elapsed = 0;
  let frames = 0;
  let slow = 0;
  let calm = 0;
  let patience = startReduced ? hintedPatience : firstPatience;
  let recovered = -Infinity;

  function set(value: boolean, now: number) {
    reduced = value;
    slow = calm = 0;
    if (value) {
      // The last attempt at the display rate failed straight away. Wait longer.
      if (now - recovered < 30_000) patience = Math.min(longestPatience, patience * 2);
    } else recovered = now;
    changed?.(value);
  }

  return {
    reduced: () => reduced,
    // Call once per animation frame. Returns whether this frame should paint.
    step(now: number) {
      const gap = previous === undefined ? 0 : now - previous;
      previous = now;
      if (gap > pauseGap) {
        // A hidden tab, a paused map or a debugger says nothing about the device.
        elapsed = frames = 0;
      } else if (gap > 0) {
        elapsed += gap;
        frames++;
        if (elapsed >= windowMs) {
          const mean = elapsed / frames;
          elapsed = frames = 0;
          if (reduced) {
            calm = mean < calmGap ? calm + 1 : 0;
            if (calm >= patience) set(false, now);
          } else {
            slow = mean > slowGap ? slow + 1 : 0;
            if (slow >= slowWindows) set(true, now);
          }
        }
      }
      if (reduced && now - painted < reducedStep) return false;
      painted = now;
      return true;
    },
  };
}

export type FramePace = ReturnType<typeof framePace>;
