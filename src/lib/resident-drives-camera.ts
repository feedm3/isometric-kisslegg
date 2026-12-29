type Trip = { cameraDeltas: number[]; fps: number; positionScale?: number };
const cameras = new WeakMap<Trip, number[][]>();

// Expand only on first use and share between the guide and the visible car.
// Resident drives use the sprite grid. Venue visits use thousandths of a
// pixel for the transitions between the car and the driver on foot.
export function cameraTrack(trip: Trip) {
  const cached = cameras.get(trip);
  if (cached) return cached;
  const { cameraDeltas, fps, positionScale = 1000 } = trip;
  const points: number[][] = [];
  let frame = 0;
  let x = 0;
  let y = 0;
  for (let i = 0; i < cameraDeltas.length; i += 3) {
    frame += cameraDeltas[i];
    x += cameraDeltas[i + 1];
    y += cameraDeltas[i + 2];
    points.push([frame / fps, x / positionScale, y / positionScale]);
  }
  cameras.set(trip, points);
  return points;
}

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
