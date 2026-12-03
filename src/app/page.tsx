import { version } from "../../package.json";
import regionalTraffic from "../../public/map/road-life/index.json";
import Atlas from "../components/atlas";
import { OpeningMap } from "../components/opening-map";
import bikepark from "../data/bikepark.json";
import cyclingSchool from "../data/cycling-school.json";
import ducks from "../data/ducks.json";
import parkfest from "../data/party.json";
import schoolyard from "../data/schoolyard.json";
import walks from "../data/walks.json";
import type { SceneBounds } from "../lib/map-activities";
import { tileCoverage } from "../lib/map-footprint";

// This server component is rendered during static export. Only camera and
// culling rectangles cross into the client before a scene comes into view.
const bikePoints = bikepark.flat();
const sceneBounds: SceneBounds = {
  parkfest: parkfest.bounds,
  ducks: ducks.bounds,
  schoolyard: { bounds: schoolyard.bounds, focus: schoolyard.focus },
  cyclingSchool: cyclingSchool.bounds,
  walks: walks.routes.map((route) => route.bounds),
  roadTraffic: regionalTraffic.patches.flatMap((patch) => {
    const [, left, top, right, bottom] = patch as [string, number, number, number, number];
    return tileCoverage(left, top, right, bottom) === "outside" ? [] : [[left, top, right, bottom]];
  }),
  bikepark: [
    Math.min(...bikePoints.map((p) => p[0])) - 11,
    Math.min(...bikePoints.map((p) => p[1])) - 30,
    Math.max(...bikePoints.map((p) => p[0])) + 11,
    Math.max(...bikePoints.map((p) => p[1])) + 8,
  ],
};

export default function Home() {
  const build = process.env.VERCEL_GIT_COMMIT_SHA || process.env.ATLAS_RELEASE;
  const label = build ? `${version} · ${build.slice(0, 8)}` : version;
  return (
    <>
      <Atlas sceneBounds={sceneBounds} version={label} />
      <OpeningMap />
    </>
  );
}
