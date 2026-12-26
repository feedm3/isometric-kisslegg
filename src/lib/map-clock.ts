export const WORLD_LOOP_SECONDS = 720;
const worldLoopMilliseconds = WORLD_LOOP_SECONDS * 1000;

export function worldPhase(milliseconds = Date.now()) {
  const remainder = milliseconds % worldLoopMilliseconds;
  return (remainder < 0 ? remainder + worldLoopMilliseconds : remainder) / 1000;
}

// Pick the closest whole number of repetitions for a short local cycle.
export function fitWorldPeriod(preferredSeconds: number) {
  return WORLD_LOOP_SECONDS / Math.max(1, Math.round(WORLD_LOOP_SECONDS / preferredSeconds));
}

export function mapClock() {
  let frozen: number | undefined = Date.now();
  let preview: { start: number; time: number; rate: number } | undefined;
  // Keep the date for one-off interactions. Their lifetime must not wrap
  // if the tab wakes up exactly one lap after a tap.
  const timestamp = () => frozen ?? Date.now();
  function seconds() {
    if (!preview) return worldPhase(timestamp());
    const elapsed = (performance.now() - preview.start) / 1000;
    return (preview.time + elapsed * preview.rate) % WORLD_LOOP_SECONDS;
  }
  return {
    seconds,
    timestamp,
    play(value: boolean) {
      frozen = value ? undefined : timestamp();
    },
    inspect(time: number, rate: number) {
      preview = { time, rate, start: performance.now() };
    },
    release() {
      preview = undefined;
    },
  };
}

export type MapClock = ReturnType<typeof mapClock>;
