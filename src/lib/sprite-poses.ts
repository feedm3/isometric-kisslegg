// Each byte is the difference from the same byte in the previous six-byte pose.
// Typed-array assignment wraps modulo 256, preserving signed coordinates and frame indices.
export function restorePoseBytes(bytes: Uint8Array) {
  for (let i = 6; i < bytes.length; i++) bytes[i] += bytes[i - 6];
}

// The static export groups each byte of a road pose into its own column.
// Interleave the six running sums in place, leaving the following masks alone.
export function restoreRoadPoses(bytes: Uint8Array, start: number, count: number) {
  const end = start + count * 6;
  if (!Number.isSafeInteger(count) || count < 0 || end > bytes.length)
    throw new Error("Invalid road pose count");
  const columns = Uint8Array.from(bytes.subarray(start, end));
  for (let column = 0; column < 6; column++) {
    let sum = 0;
    for (let row = 0; row < count; row++) {
      sum += columns[column * count + row];
      bytes[start + row * 6 + column] = sum;
    }
  }
}

export async function spritePoses(response: Response) {
  if (!response.ok || !response.body) throw new Error("Missing sprite poses");
  const buffer = await new Response(
    response.body.pipeThrough(new DecompressionStream("gzip")),
  ).arrayBuffer();
  restorePoseBytes(new Uint8Array(buffer));
  return buffer;
}
