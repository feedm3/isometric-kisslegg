import { WORLD_LOOP_SECONDS } from "./map-clock";

// Reaction windows of one resident on the world loop, three numbers each:
// start in seconds, duration in seconds and a code (kind × 2 + side, where
// side 1 means the event arrives from the right of the screen).
// scripts/map/world_events.py derives them from the shipped timetables.
export type CueWindows = readonly number[];

// The code of the window containing `time` plus the progress through it
// (0 ≤ progress < 1), or -1 outside every window. A window that starts late
// in the loop continues after the seam.
export function cueAt(windows: CueWindows, time: number) {
  for (let i = 0; i < windows.length; i += 3) {
    let elapsed = (time - windows[i]) % WORLD_LOOP_SECONDS;
    if (elapsed < 0) elapsed += WORLD_LOOP_SECONDS;
    const duration = windows[i + 1];
    if (elapsed < duration) return windows[i + 2] + Math.min(elapsed / duration, 1 - 1e-9);
  }
  return -1;
}

// Seconds from `time` until the next window opens, and that window's code.
export function nextCue(windows: CueWindows, time: number) {
  let wait = Infinity;
  let code = -1;
  for (let i = 0; i < windows.length; i += 3) {
    let ahead = (windows[i] - time) % WORLD_LOOP_SECONDS;
    if (ahead < 0) ahead += WORLD_LOOP_SECONDS;
    if (ahead < wait) {
      wait = ahead;
      code = windows[i + 2];
    }
  }
  return { wait, code };
}

export function parseCues(value: unknown, kindCount: number) {
  const actors = (value as { actors?: unknown } | null)?.actors;
  if (!actors || typeof actors !== "object") throw Error("Invalid resident cues");
  const cues = new Map<string, CueWindows>();
  for (const [key, windows] of Object.entries(actors)) {
    if (
      !Array.isArray(windows) ||
      windows.length % 3 !== 0 ||
      windows.some(
        (n, i) =>
          !Number.isFinite(n) ||
          n < 0 ||
          (i % 3 === 0 && n >= WORLD_LOOP_SECONDS) ||
          (i % 3 === 1 && (n <= 0 || n >= WORLD_LOOP_SECONDS)) ||
          (i % 3 === 2 && (!Number.isInteger(n) || n >= 2 * kindCount)),
      )
    )
      throw Error(`Invalid resident cues for ${key}`);
    cues.set(key, windows);
  }
  return cues;
}
