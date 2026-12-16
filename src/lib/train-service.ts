import timetable from "../data/railway-turnbacks.json";
import { WORLD_LOOP_SECONDS } from "./map-clock";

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

type Excursion = { end: number; terminal: number; ramp: number };
type Service = { arrival: number; dwell: number; excursions: readonly Excursion[] };

// Each excursion includes its platform stop, outward run, cab change and
// return. The formation keeps its physical ordering when reversing.
export function trainService(stop: number, { arrival, dwell, excursions }: Service) {
  return (elapsed: number) => {
    const loop =
      (((elapsed - arrival) % WORLD_LOOP_SECONDS) + WORLD_LOOP_SECONDS) % WORLD_LOOP_SECONDS;
    let start = 0;
    for (const { end, terminal, ramp } of excursions) {
      if (loop < end) {
        const duration = (end - start - dwell - turnaroundSeconds) / 2;
        const travel = Math.min(loop - start - dwell, end - loop);
        if (travel <= 0) return stop;
        if (travel >= duration) return terminal;
        return stop + (terminal - stop) * progress(travel, duration, ramp);
      }
      start = end;
    }
    throw new Error("Incomplete rail timetable");
  };
}
