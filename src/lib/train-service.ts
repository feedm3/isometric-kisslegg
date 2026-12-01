// One departure wave clears all three single-track approaches before the next
// wave appears at the map edges. Elapsed zero opens on the platform calls.
const approachWindow = 245;
export const servicePeriod = approachWindow + 277;

export function trainService(
  start: number,
  stop: number,
  end: number,
  speed: number,
  dwell: number,
  phase: number,
  exitTime: number,
) {
  function leg(length: number, duration: number, t: number) {
    // Seven seconds from rest to station speed. Outside the yard a gentle
    // change in cruising speed fits the actual length of each approach.
    const ramp = 7;
    const yard = 45;
    if (t <= ramp) return (speed * t * t) / (2 * ramp);
    const adjustment = length - speed * (duration - ramp / 2);
    return speed * (t - ramp / 2) + adjustment * (Math.max(0, t - yard) / (duration - yard)) ** 2;
  }
  return (elapsed: number) => {
    const t =
      ((((elapsed + approachWindow) % servicePeriod) + servicePeriod) % servicePeriod) -
      approachWindow;
    const sinceArrival = t + phase;
    if (sinceArrival < 0) return stop - leg(stop - start, approachWindow - phase, -sinceArrival);
    if (sinceArrival <= dwell) return stop;
    if (t >= exitTime) return end;
    return stop + leg(end - stop, exitTime + phase - dwell, sinceArrival - dwell);
  };
}
