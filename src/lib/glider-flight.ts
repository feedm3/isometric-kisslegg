import course from "../data/gliders.json";

// Camera and renderer sample one closed track, including before artwork loads.
export function flightSample(elapsed: number, slot: number) {
  const count = course.track.length;
  const sample = ((elapsed - course.fleet[slot].launch) / course.step) % count;
  const phase = sample < 0 ? sample + count : sample;
  const index = Math.floor(phase);
  const next = (index + 1) % count;
  const mix = phase - index;
  const [x, y] = course.track[index];
  const [nx, ny] = course.track[next];
  return { x: x + (nx - x) * mix, y: y + (ny - y) * mix, index, next, mix };
}

export function flightPose(attitudes: number[][], elapsed: number, slot: number) {
  const { x, y, index, next, mix } = flightSample(elapsed, slot);
  const [groundY, heading, pitch, bank] = attitudes[index];
  const [nextGround, nextHeading, nextPitch, nextBank] = attitudes[next];
  const turn = ((((nextHeading - heading + 540) % 360) + 360) % 360) - 180;
  return {
    x,
    y,
    groundY: groundY + (nextGround - groundY) * mix,
    heading: heading + turn * mix,
    pitch: pitch + (nextPitch - pitch) * mix,
    bank: bank + (nextBank - bank) * mix,
  };
}
