import regionalTraffic from "../../public/map/road-life/index.json";
import atlas from "../data/atlas.json";
import bikepark from "../data/bikepark.json";
import cyclingSchool from "../data/cycling-school.json";
import ducks from "../data/ducks.json";
import parkfest from "../data/party.json";
import schoolyard from "../data/schoolyard.json";
import walks from "../data/walks.json";
import type { SceneBounds } from "./map-activities";
import { tileCoverage } from "./map-footprint";
import { trafficMoments } from "./road-assets";

// Import only at export time or in tests. Keep pose data out of the client bundle.
const bikePoints = bikepark.flat();
const junction = atlas.points.junction;
const zaisenhofen = [8229, 5323];
export const sceneBounds: SceneBounds = {
  junction: { point: junction, activeSeconds: trafficMoments(junction, 54) },
  zaisenhofen: { point: zaisenhofen, activeSeconds: trafficMoments(zaisenhofen, 106) },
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
