import { readdirSync, readFileSync } from "node:fs";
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

// A shorter venue bake can leave old model sheets beyond the end of the
// current book. Negative codes address clipped versions of the same art.
export function extraVenueSheets(frames, columns, files) {
  if (!Number.isSafeInteger(columns) || columns < 1 || frames.length % 2)
    throw Error("Invalid venue model index");
  let last = 0;
  for (let i = 0; i < frames.length; i += 2) {
    last = Math.max(last, Math.abs(frames.readInt16LE(i)));
  }
  const count = Math.ceil(last / columns);
  return files.filter((file) => {
    const sheet = /^(\d+)\.rgba\.webp$/.exec(file);
    return sheet && Number(sheet[1]) >= count;
  });
}

export function unusedVenueSheets() {
  const unused = [];
  for (const file of readdirSync("src/data/venues")) {
    if (!file.endsWith(".json")) continue;
    const { models } = JSON.parse(readFileSync(`src/data/venues/${file}`, "utf8"));
    if (models?.folder !== `${file.slice(0, -5)}/models`) continue;
    const directory = `public/map/${models.folder}`;
    const frames = readFileSync(`${directory}/frames.bin`);
    const sheets = extraVenueSheets(frames, models.columns, readdirSync(directory));
    for (const sheet of sheets) unused.push(`${models.folder}/${sheet}`);
  }
  return unused;
}
