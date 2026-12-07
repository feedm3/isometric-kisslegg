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
  const seconds = () => frozen ?? worldPhase();
  return {
    seconds,
    play(value: boolean) {
      frozen = value ? undefined : seconds();
    },
  };
}

export type MapClock = ReturnType<typeof mapClock>;
