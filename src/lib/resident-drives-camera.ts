// Timed samples include the closing pose so the camera stays on the parked car
// across the loop boundary and during a driver's walk.
export function driveCamera(track: number[][], elapsed: number) {
  const end = track.length - 1;
  return trackPosition(track, elapsed % track[end][0]);
}

function trackPosition(track: number[][], time: number) {
  let low = 0;
  let high = track.length - 1;
  while (high - low > 1) {
    const mid = (low + high) >>> 1;
    if (track[mid][0] <= time) low = mid;
    else high = mid;
  }
  const [a, x, y] = track[low];
  const [b, nx, ny] = track[high];
  const mix = (time - a) / (b - a);
  return [x + (nx - x) * mix, y + (ny - y) * mix];
}

export function driverPosition(
  walk: { start: number; dwell: number; outside: boolean; track: number[][] },
  tripTime: number,
) {
  const elapsed = tripTime - walk.start;
  const duration = walk.track[walk.track.length - 1][0];
  const end = duration * 2 + walk.dwell;
  if (elapsed < 0 || elapsed > end) return;
  if (elapsed < duration) return trackPosition(walk.track, elapsed);
  if (elapsed > duration + walk.dwell) return trackPosition(walk.track, end - elapsed);
  if (walk.outside) return walk.track[walk.track.length - 1].slice(1);
}
