// Each byte is the difference from the same byte in the previous six-byte pose.
// Typed-array assignment wraps modulo 256, preserving signed coordinates and frame indices.
export function restorePoseBytes(bytes: Uint8Array) {
  for (let i = 6; i < bytes.length; i++) bytes[i] += bytes[i - 6];
}

export async function spritePoses(response: Response) {
  if (!response.ok || !response.body) throw new Error("Missing sprite poses");
  const buffer = await new Response(
    response.body.pipeThrough(new DecompressionStream("gzip")),
  ).arrayBuffer();
  restorePoseBytes(new Uint8Array(buffer));
  return buffer;
}
