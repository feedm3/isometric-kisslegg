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
  let frozen: number | undefined = worldPhase();
  let preview: { start: number; time: number; rate: number } | undefined;
  function seconds() {
    if (!preview) return frozen ?? worldPhase();
    const elapsed = (performance.now() - preview.start) / 1000;
    return (preview.time + elapsed * preview.rate) % WORLD_LOOP_SECONDS;
  }
  return {
    seconds,
    play(value: boolean) {
      frozen = value ? undefined : (frozen ?? worldPhase());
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
