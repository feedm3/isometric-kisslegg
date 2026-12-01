// Each leg accelerates from rest and brakes symmetrically. Short legs use
// a triangular speed profile when there is too little track to reach line speed.
export function trainService(
  start: number,
  stop: number,
  end: number,
  speed: number,
  dwell: number,
  phase: number,
) {
  function leg(length: number) {
    const acceleration = speed / 7;
    const ramp = Math.min(7, Math.sqrt(length / acceleration));
    const peak = acceleration * ramp;
    const duration = length / peak + ramp;
    function distance(t: number) {
      if (t <= ramp) return (acceleration * t * t) / 2;
      if (t >= duration - ramp) return length - (acceleration * (duration - t) ** 2) / 2;
      return peak * (t - ramp / 2);
    }
    return { duration, distance };
  }
  const approach = leg(stop - start);
  const departure = leg(end - stop);
  const trip = approach.duration + dwell + departure.duration;
  const turnaround = 8;
  const cycle = 2 * (trip + turnaround);
  return (elapsed: number) => {
    const t = (elapsed + phase + approach.duration) % cycle;
    // Reflect the outbound trip for the return. Both cabs stay on their own
    // ends of the formation as the driver changes ends at the terminus.
    const outbound = t < trip ? t : Math.max(0, Math.min(trip, 2 * trip + turnaround - t));
    if (outbound < approach.duration) return start + approach.distance(outbound);
    const leaving = outbound - approach.duration - dwell;
    return leaving <= 0 ? stop : stop + departure.distance(leaving);
  };
}
