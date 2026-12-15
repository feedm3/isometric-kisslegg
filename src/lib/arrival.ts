import { WORLD_LOOP_SECONDS } from "./map-clock";

type PointAt = (elapsed: number) => number[] | undefined | null;

// Seconds until the camera can pick an actor up again, and 0 while it can
// follow. The moments it comes back are found once, on the first wait.
export function arrival(pointAt: PointAt) {
  let entries: number[] | undefined;
  return (elapsed: number) => {
    if (pointAt(elapsed)) return 0;
    if (!entries) {
      entries = [];
      const step = 0.5;
      for (let time = 0; time < WORLD_LOOP_SECONDS; time += step) {
        if (pointAt(time) || !pointAt(time + step)) continue;
        let away = time;
        let back = time + step;
        while (back - away > 1 / 64) {
          const middle = (away + back) / 2;
          if (pointAt(middle)) back = middle;
          else away = middle;
        }
        entries.push(back % WORLD_LOOP_SECONDS);
      }
    }
    const now = ((elapsed % WORLD_LOOP_SECONDS) + WORLD_LOOP_SECONDS) % WORLD_LOOP_SECONDS;
    let wait = Number.POSITIVE_INFINITY;
    for (const entry of entries)
      wait = Math.min(wait, (entry - now + WORLD_LOOP_SECONDS) % WORLD_LOOP_SECONDS);
    return wait;
  };
}

// "Kommt in 1:20". The last second reads 0:01, never 0:00.
export function arrivalLabel(seconds: number) {
  const whole = Math.max(1, Math.ceil(seconds));
  return `Kommt in ${Math.floor(whole / 60)}:${String(whole % 60).padStart(2, "0")}`;
}
