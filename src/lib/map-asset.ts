import { deliveryGroup } from "./map-bundle";
import { checkMapRelease, relayResourceError } from "./map-release";

// The static build signs top-level assets and finer delivery groups independently.
// A development server reads those same source files directly.
const versions: Record<string, string> = JSON.parse(process.env.NEXT_PUBLIC_MAP_VERSIONS || "{}");

export const isStaticExport = !!process.env.NEXT_PUBLIC_MAP_VERSIONS;

export function mapAsset(path: string) {
  const relative = path.replace(/^\/map\//, "");
  const version = versions[deliveryGroup(relative) ?? relative.split("/", 1)[0]];
  return `${version ? `/_atlas/${version}` : ""}/map/${relative}`;
}

export async function fetchMapAsset(path: string, init?: RequestInit) {
  const url = mapAsset(path);
  const response = await fetch(url, init);
  if (url.startsWith("/_atlas/") && (response.status === 404 || response.status === 410))
    checkMapRelease();
  return response;
}

export function mapImage() {
  const image = new Image();
  // Sprite sheets and textures are often decoded without ever entering the DOM.
  image.addEventListener("error", relayResourceError);
  return image;
}
