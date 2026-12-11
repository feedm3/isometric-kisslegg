import regionalTraffic from "../../public/map/road-life/index.json";
import bikepark from "../data/bikepark.json";
import cyclingSchool from "../data/cycling-school.json";
import ducks from "../data/ducks.json";
import parkfest from "../data/party.json";
import schoolyard from "../data/schoolyard.json";
import walks from "../data/walks.json";
import type { SceneBounds } from "./map-activities";
import { tileCoverage } from "./map-footprint";

// Import only at export time or in tests. The client gets the rectangles, not the pose data.
const bikePoints = bikepark.flat();
export const sceneBounds: SceneBounds = {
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
