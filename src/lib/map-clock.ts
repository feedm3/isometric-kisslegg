// A page owns one monotonic timeline. Reading an offscreen scene later costs
// the same as reading it on the next frame, even after a long absence.
export function mapClock() {
  let accumulated = 0;
  let since: number | undefined;
  function seconds() {
    return accumulated + (since === undefined ? 0 : (performance.now() - since) / 1000);
  }
  return {
    seconds,
    play(value: boolean) {
      if (value === (since !== undefined)) return;
      accumulated = seconds();
      since = value ? performance.now() : undefined;
    },
  };
}

export type MapClock = ReturnType<typeof mapClock>;
