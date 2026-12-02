// A common circuit keeps the two through trains half a lap apart on both
// single-track branches. Each service spends seven seconds braking or starting.
export const servicePeriod = 480;
const rampSeconds = 7;

export function trainService(
  entry: number,
  stop: number,
  exit: number,
  arrival: number,
  dwell: number,
) {
  const approach = Math.abs(entry - stop);
  const departure = Math.abs(exit - stop);
  const speed = (approach + departure) / (servicePeriod - dwell - rampSeconds);
  const approachSeconds = approach / speed + rampSeconds / 2;

  function distanceFromStop(seconds: number) {
    if (seconds < rampSeconds) return (speed * seconds * seconds) / (2 * rampSeconds);
    return speed * (seconds - rampSeconds / 2);
  }

  return (elapsed: number) => {
    const journey = (elapsed - arrival + approachSeconds) % servicePeriod;
    const sinceArrival = (journey < 0 ? journey + servicePeriod : journey) - approachSeconds;
    if (sinceArrival < 0) return stop + Math.sign(entry - stop) * distanceFromStop(-sinceArrival);
    if (sinceArrival <= dwell) return stop;
    return stop + Math.sign(exit - stop) * distanceFromStop(sinceArrival - dwell);
  };
}
