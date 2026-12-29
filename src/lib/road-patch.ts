// After the pose columns come the original patch length and alternating
// runs of clear/set bits in the mask table (least significant bit first).
// A count of 255 continues the current run. The first run can be empty.
export function restoreRoadPatch(bytes: Uint8Array, start: number, count: number) {
  const end = start + count * 6;
  if (!Number.isSafeInteger(count) || count < 0 || end + 4 >= bytes.length)
    throw new Error("Invalid road pose count");
  const size = new DataView(bytes.buffer, bytes.byteOffset).getUint32(end, true);
  if (size < end || (size - end) * 8 > (bytes.length - end - 4) * 255)
    throw new Error("Invalid road mask size");
  const result = new Uint8Array(size);
  result.set(bytes.subarray(0, start));
  // Interleave the six running sums directly into the final buffer.
  for (let column = 0; column < 6; column++) {
    let sum = 0;
    for (let row = 0; row < count; row++) {
      sum += bytes[start + column * count + row];
      result[start + row * 6 + column] = sum;
    }
  }
  let bit = end * 8;
  let set = false;
  for (let i = end + 4; i < bytes.length; i++) {
    const run = bytes[i];
    const next = bit + run;
    if (set && run) {
      // Only the first and last byte can straddle two different runs.
      const first = bit >>> 3;
      const last = (next - 1) >>> 3;
      const left = 255 << (bit & 7);
      const right = 255 >>> (7 - ((next - 1) & 7));
      if (first === last) result[first] |= left & right;
      else {
        result[first] |= left;
        for (let j = first + 1; j < last; j++) result[j] = 255;
        result[last] = right;
      }
    }
    bit = next;
    if (run !== 255) set = !set;
  }
  if (bit !== size * 8) throw new Error("Incomplete road masks");
  return result;
}
