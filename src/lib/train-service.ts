// Distance from a standing start, then constant line speed. Reading the same
// curve backwards gives the approach with zero velocity at the platform.
export function trainService(
  start: number,
  stop: number,
  end: number,
  speed: number,
  dwell: number,
  phase: number,
) {
  const ramp = 7;
  const travel = (seconds: number) =>
    seconds < ramp ? (speed * seconds ** 2) / (2 * ramp) : speed * (seconds - ramp / 2);
  const duration = (distance: number) =>
    distance < (speed * ramp) / 2
      ? Math.sqrt((2 * ramp * distance) / speed)
      : distance / speed + ramp / 2;
  const arrival = duration(stop - start);
  const departure = arrival + dwell;
  const cycle = departure + duration(end - stop);
  return (elapsed: number) => {
    const t = (elapsed + phase + arrival) % cycle;
    const center =
      t < arrival ? stop - travel(arrival - t) : stop + travel(Math.max(0, t - departure));
    return {
      center,
      opacity: Math.max(0, Math.min(1, (center - start) / 16, (end - center) / 16)),
    };
  };
}
