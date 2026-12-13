import { WORLD_LOOP_SECONDS } from "./map-clock";

export type Itinerary = {
  offset: number;
  stops: [arrival: number, departure: number, sample: number, pitch: number, yaw: number][];
};

function smooth(x: number) {
  return x * x * (3 - 2 * x);
}

export function woodlandMotion(route: Itinerary, samples: number, elapsed: number) {
  const time = (elapsed + route.offset) % WORLD_LOOP_SECONDS;
  const { stops } = route;
  const i = stops.findLastIndex(([arrival]) => arrival <= time);
  const [arrival, departure, start, pitch, yaw] = stops[i];
  if (time <= departure) {
    // All feet stay down. The neck reaches out, takes
    // several bites or looks around, then straightens before the next step.
    const age = time - arrival;
    const weight = smooth(Math.min(1, age / 1.65, (departure - time) / 1.65));
    const feeding = pitch > 0.15;
    const rhythm = age * (1.45 + Math.abs(yaw)) + 0.3 * Math.sin(age);
    const reach = feeding ? 0.84 - 0.16 * Math.cos(rhythm) : Math.sin(rhythm * 0.49);
    return {
      cursor: start,
      rest: 1,
      pitch: weight * (pitch * reach + 0.019 * Math.sin(4.3 * age)),
      yaw: weight * yaw * (feeding ? 0.84 + 0.16 * reach : reach),
      bite: feeding ? weight * Math.max(0, -Math.cos(rhythm - 0.67)) : 0,
      sway: weight * Math.sin(1.02 * age),
    };
  }

  // Integrate a trapezoidal speed profile. The final leg ends at the
  // first stop at 720 s, including when a leg crosses sample zero.
  const next = stops[i + 1];
  const duration = (next?.[0] ?? WORLD_LOOP_SECONDS) - departure;
  const distance = ((next ?? stops[0])[2] - start + samples) % samples;
  const ramp = Math.min(duration * 0.2, 1.4);
  const t = time - departure;
  const remaining = duration - t;
  const travel =
    t < ramp
      ? (t * t) / (2 * ramp)
      : remaining < ramp
        ? duration - ramp - (remaining * remaining) / (2 * ramp)
        : t - ramp / 2;
  return {
    cursor: (start + (distance * travel) / (duration - ramp)) % samples,
    rest: 1 - smooth(Math.min(1, t / ramp, remaining / ramp)),
    pitch: 0,
    yaw: 0,
    bite: 0,
    sway: 0,
  };
}
