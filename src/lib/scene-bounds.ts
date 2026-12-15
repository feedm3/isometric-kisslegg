import atlas from "../data/atlas.json";
import bikepark from "../data/bikepark.json";
import cyclingSchool from "../data/cycling-school.json";
import ducks from "../data/ducks.json";
import parkfest from "../data/party.json";
import schoolyard from "../data/schoolyard.json";
import walks from "../data/walks.json";
import { crossingMoments, levelCrossings } from "./level-crossing-state";
import type { SceneBounds } from "./map-activities";
import { roadBounds, trafficMoments } from "./road-assets";

// Import only at export time or in tests. Keep pose data out of the client bundle.
const bikePoints = bikepark.flat();
const junction = atlas.points.junction;
const zaisenhofen = [8229, 5323];
// Both platform approaches cross Schloßstraße beside the station.
const crossing = levelCrossings.find(({ road }) => road.startsWith("Schloßstraße"));
if (!crossing) throw new Error("Missing the Schloßstraße level crossing");
export const sceneBounds: SceneBounds = {
  crossing: {
    point: crossing.point,
    activeSeconds: crossingMoments(crossing.spans),
    bounds: levelCrossings.map(({ bounds }) => bounds),
  },
  junction: { point: junction, activeSeconds: trafficMoments(junction, 54) },
  zaisenhofen: { point: zaisenhofen, activeSeconds: trafficMoments(zaisenhofen, 106) },
  parkfest: parkfest.bounds,
  ducks: ducks.bounds,
  schoolyard: { bounds: schoolyard.bounds, focus: schoolyard.focus },
  cyclingSchool: cyclingSchool.bounds,
  walks: walks.routes.map((route) => route.bounds),
  roadTraffic: roadBounds(),
  bikepark: [
    Math.min(...bikePoints.map((p) => p[0])) - 11,
    Math.min(...bikePoints.map((p) => p[1])) - 30,
    Math.max(...bikePoints.map((p) => p[0])) + 11,
    Math.max(...bikePoints.map((p) => p[1])) + 8,
  ],
};
