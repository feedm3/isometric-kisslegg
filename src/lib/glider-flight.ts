// A cycle is sampled at a fixed interval. The page clock gives the same answer
// after a viewport change or a long absence with no intervening simulation.
export function flightPose(poses: number[][], step: number, elapsed: number, slot: number) {
  const phase = (elapsed / step + (((3 - slot) % 3) * poses.length) / 3) % poses.length;
  const index = Math.floor(phase);
  const a = poses[index];
  const b = poses[(index + 1) % poses.length];
  const mix = phase - index;
  const lerp = (axis: number) => a[axis] + (b[axis] - a[axis]) * mix;
  const turn = ((((b[3] - a[3] + 540) % 360) + 360) % 360) - 180;
  return {
    x: lerp(0),
    y: lerp(1),
    groundY: lerp(2),
    heading: a[3] + turn * mix,
    pitch: lerp(4),
    bank: lerp(5),
  };
}
