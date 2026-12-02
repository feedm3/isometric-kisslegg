// Each byte is the difference from the same byte in the previous six-byte pose.
// Typed-array assignment wraps modulo 256, preserving signed coordinates and frame indices.
export async function spritePoses(response: Response) {
  if (!response.ok || !response.body) throw new Error("Missing sprite poses");
  const buffer = await new Response(
    response.body.pipeThrough(new DecompressionStream("gzip")),
  ).arrayBuffer();
  const bytes = new Uint8Array(buffer);
  for (let i = 6; i < bytes.length; i++) bytes[i] += bytes[i - 6];
  return buffer;
}
