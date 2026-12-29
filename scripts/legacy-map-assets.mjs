import { readdirSync } from "node:fs";
import { trails } from "../src/lib/discovery-trails.ts";
import { sceneThemes } from "../src/lib/scene-guide.ts";

// Keep the junction survey in public/map for the town baker. Both town
// and country now draw the road-life fleet, including its road-N headings.
export function offlineTraffic() {
  const paths = new Set(["cars.webp", "traffic.bin", "traffic-models.bin"]);
  for (const name of readdirSync("public/map/vehicle-art")) {
    if (/^town-[1-9]\d*\.webp$/.test(name)) paths.add(`vehicle-art/${name}`);
  }
  return paths;
}

// Both lists use scene thumbnails. Shared links to former entries still
// open their scenes directly. The place dialog uses its own larger crop.
export function unusedGuidePreviews() {
  const active = new Set(sceneThemes.flatMap(({ ids }) => ids));
  for (const trail of trails) active.add(trail.preview);
  const unused = new Set();
  for (const file of readdirSync("public/map/guide")) {
    const preview = /^(.+)-[123]\.webp$/.exec(file);
    if (preview && !active.has(preview[1])) unused.add(`guide/${file}`);
  }
  return unused;
}
