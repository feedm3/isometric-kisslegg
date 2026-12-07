import timetable from "../data/railway-turnbacks.json";
import { WORLD_LOOP_SECONDS } from "./map-clock";

const serviceInterval = WORLD_LOOP_SECONDS / 2;
const { turnaroundSeconds } = timetable;

function progress(time: number, duration: number, ramp: number) {
  const cruise = duration - ramp;
  if (time < ramp) return (time * time) / (2 * ramp * cruise);
  if (time > duration - ramp) {
    const remaining = duration - time;
    return 1 - (remaining * remaining) / (2 * ramp * cruise);
  }
  return (time - ramp / 2) / cruise;
}

type Excursion = { terminal: number; ramp: number };
type Service = { arrival: number; dwell: number; excursions: readonly Excursion[] };

// A double-ended formation waits clear of the illustrated edge, changes cabs,
// and returns on the same rail. Its physical ordering along the rail is fixed.
export function trainService(stop: number, { arrival, dwell, excursions }: Service) {
  const duration = (serviceInterval - dwell - turnaroundSeconds) / 2;
  return (elapsed: number) => {
    const loop =
      (((elapsed - arrival) % WORLD_LOOP_SECONDS) + WORLD_LOOP_SECONDS) % WORLD_LOOP_SECONDS;
    const { terminal, ramp } = excursions[Math.floor(loop / serviceInterval)];
    const time = (loop % serviceInterval) - dwell;
    if (time <= 0) return stop;
    if (time < duration) return stop + (terminal - stop) * progress(time, duration, ramp);
    if (time <= duration + turnaroundSeconds) return terminal;
    return (
      stop +
      (terminal - stop) * progress(serviceInterval - (loop % serviceInterval), duration, ramp)
    );
  };
}
