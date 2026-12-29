import achweg from "../data/achweg.json";
import achwegSetting from "../data/achweg-setting.json";
import works from "../data/concrete-works-view.json";
import encounters from "../data/encounters.json";
import airfield from "../data/gliders.json";
import hikes from "../data/hikes.json";
import neighbourhood from "../data/neighbourhood.json";
import region from "../data/region.json";
import discoveries from "../data/resident-discoveries.json";
import residentDrives from "../data/resident-drives.json";
import runs from "../data/runs.json";
import shopping from "../data/shopping.json";
import skatepark from "../data/skatepark.json";
import solar from "../data/solar-field.json";
import wall from "../data/spital-wall.json";
import station from "../data/station.json";
import yard from "../data/vehicle-yard.json";
import venues from "../data/venues/venue-views.json";
import { arrival } from "./arrival";
import {
  balloonApproaching,
  balloonBounds,
  balloonLandmark,
  balloonPoint,
  balloonRide,
  duetChapter,
  duetPoint,
  gooseStory,
} from "./balloon-route";
import { flockApproaching, flockBounds, flockView } from "./bird-flight";
import { flightSample } from "./glider-flight";
import { errandApproach, residentJourney, type StoryAt, venueJourney } from "./journey";
import { lazyLoop } from "./lazy-loop";
import type { FollowPoint } from "./map-follow";
import { residentDiscovery, residentMinZoom } from "./resident-discoveries";
import { driveCamera } from "./resident-drives-camera";
import type { DecorTile } from "./scene-decor";
import { beaverInterview, isPublicScene } from "./scene-guide";
import { figureZoom, objectZoom, placeZoom, storyZoom, vehicleZoom } from "./scene-visibility";
import {
  planeApproaching,
  sightseeingBounds,
  sightseeingLandmark,
  sightseeingPoint,
} from "./sightseeing";
import type { StationHandoff } from "./station";
import type { StreetScene, View } from "./street-sprites";
import { railBounds, trainMaskZoom, trains } from "./train-routes";

export type MapActivity = {
  id: string;
  title: string;
  location: string;
  pointAt?: FollowPoint;
  landmarkAt?: (elapsed: number) => string;
  tapHint?: string;
  highlightSpan?: number;
  // Seconds until a followed actor is back on the map, for the countdown.
  arrival?: (elapsed: number) => number;
  storyAt?: StoryAt;
  picked?: {
    repeatDistance?: number;
    minZoom?: number;
    loadRoute?: (signal: AbortSignal) => Promise<FollowPoint>;
    anchor?: number[];
  };
  // The widest view in which the followed figure shows, if its place outlasts it.
  followMinZoom?: number;
  drive?: { phase: number; period: number; stops: { start: number; end: number; label: string }[] };
  discovery?: boolean;
  // Hidden from the guide until the visitor expands it.
  ambient?: boolean;
  // Omit from the expanded guide too. The map, shared links and dice still work.
  minor?: boolean;
  excludeFromSurprise?: boolean;
  activeSeconds?: string;
  group?: "rail" | "flight" | "residents";
  // `around` is kept in view on a narrow screen, with the point in the centre.
  view:
    | { bounds: number[] }
    | { point: number[]; zoom: number; around?: number[]; reframeOnPick?: boolean };
};

type StreetLayer = {
  displayRate?: boolean;
  // A long route may cross this viewport for only a few seconds per loop.
  approaching?: (elapsed: number, view: View) => boolean;
  // Hands its actors to another layer at `minZoom`, so it must end there at once.
  handsOver?: boolean;
  load: (
    pane: HTMLElement,
    signal: AbortSignal,
    refresh: () => void,
    report: (failed: boolean) => void,
  ) => Promise<StreetScene>;
  // The widest view with the whole scene. Below it the scene fades out. A place
  // with scenery derives it from its bounds. See scene-visibility.ts.
  minZoom: number;
  bounds: number[][];
  error: string;
};

export type SceneBounds = {
  crossing: { point: number[]; activeSeconds: string; bounds: number[][] };
  junction: { point: number[]; activeSeconds: string };
  zaisenhofen: { point: number[]; activeSeconds: string };
  roadTraffic: number[][];
  parkfest: number[];
  ducks: number[];
  schoolyard: { bounds: number[]; focus: number[] };
  cyclingSchool: number[];
  walks: number[][];
  bikepark: number[];
};

export type RegisteredActivity = MapActivity & {
  groupBounds?: number[];
  layer: StreetLayer;
  routeLayer?: StreetLayer;
};

const encounterZoom: Record<string, number> = {
  rasenmaeher: 7.25,
  skatepark: 7,
  schafweide: 6.5,
  torflore: 5,
  "platsch-am-obersee": 5.75,
  eisnase: 5.75,
};

// Include the school on the far side of the splash in the camera and
// selection ring. The actors themselves still load at their own bounds.
const waterFrames: Record<string, { bounds: number[]; span: number }> = {
  "platsch-am-obersee": { bounds: [-596, -696, -558, -644], span: 54 },
  "knapp-am-haken-vorbei": { bounds: [1380, 2326, 1418, 2364], span: 43 },
  seegespenst: { bounds: [882, 5796, 920, 5836], span: 43 },
};

// Keep both ends of each game together, including when a tap on the
// separately anchored LF 20 starts the drill at maximum zoom.
const gameViews: Record<string, { zoom: number; span: number }> = {
  feuerwehr: { zoom: 6.5, span: 48 },
  regenbogen: { zoom: 7.25, span: 26 },
  karottenflitzer: { zoom: 7, span: 26 },
  amtsschimmel: { zoom: 7.25, span: 24 },
  loewenmaehne: { zoom: 7.5, span: 19 },
  tubablasen: { zoom: 7.5, span: 20 },
  trockenspringen: { zoom: 7, span: 30 },
  ballregen: { zoom: 7.25, span: 25 },
  "la-ola": { zoom: 7.25, span: 23 },
};

function framedView({ bounds: [l, t, r, b], span }: (typeof waterFrames)[string], zoom: number) {
  const x = (l + r) / 2;
  const radius = span / 2 + 1;
  return { point: [x, (t + b) / 2], zoom, around: [x - radius, t, x + radius, b] };
}

function encounterCamera(
  id: string,
  point: number[],
  bounds: number[],
  scenery?: number[],
): Pick<RegisteredActivity, "groupBounds" | "highlightSpan" | "view"> {
  const game = gameViews[id];
  const zoom = game?.zoom ?? encounterZoom[id] ?? 6;
  const frame = game ? { bounds, span: game.span } : waterFrames[id];
  if (frame) {
    return {
      groupBounds: frame.bounds,
      highlightSpan: frame.span,
      view: { ...framedView(frame, zoom), reframeOnPick: !!game },
    };
  }
  return {
    groupBounds: bounds,
    view:
      id === "wald-dinos"
        ? { bounds }
        : id === beaverInterview
          ? { point: [point[0] - 0.5, point[1] - 4.5], zoom: 7, around: bounds }
          : {
              point: id === "eisnase" ? [point[0] - 8, point[1] + 14] : point,
              zoom,
              // The terrier crosses the entire rail, including on narrow phones.
              around: id === "skatepark" ? bounds : scenery,
            },
  };
}

// The cropped detail tiles bound the painted parts of the base image too.
// Keep the full scene rectangle for camera framing and the visibility threshold.
function paintedBounds(tiles: DecorTile[]) {
  return tiles.map(({ left, top, width, height }) => [left, top, left + width, top + height]);
}

export function mapActivities(bounds: SceneBounds): RegisteredActivity[] {
  const places = [
    ["solarpark", "Solarpark am Waldrand", "Östlich von Kißlegg", "solar-field", solar],
    ["skaterampen", "Skaterampen", "Gebrazhofer Straße", "skatepark", skatepark],
    [
      "fahrzeugreihen",
      "Fahrzeugreihen am Kreisverkehr",
      "Zaisenhofen · Wangener Straße",
      "vehicle-yard",
      yard,
    ],
  ] as const;
  const worksBounds = [2343, 1241, 2393, 1301];
  const followZoom = 3.5;
  const balloonLayer: StreetLayer = {
    load: async (pane) => (await import("./balloon")).balloon(pane),
    displayRate: true,
    approaching: balloonApproaching,
    minZoom: objectZoom(80),
    bounds: balloonBounds,
    error: "Der Heißluftballon konnte nicht geladen werden.",
  };
  const residentLayer: StreetLayer = {
    load: async (...args) => (await import("./atlas-residents")).atlasResidents(...args),
    minZoom: residentMinZoom,
    bounds: [region.bounds],
    error: "Ein Teil des Lebens auf der Karte konnte nicht geladen werden.",
  };
  const handoff: StationHandoff = {};
  const stationLayer: StreetLayer = {
    displayRate: true,
    handsOver: true,
    load: (pane, signal) =>
      import("./station").then(({ stationTrains }) => stationTrains(pane, signal, handoff)),
    minZoom: trainMaskZoom,
    bounds: station.bounds,
    error: "Die Züge konnten nicht geladen werden.",
  };
  const railwayLayer: StreetLayer = {
    displayRate: true,
    load: (pane, signal, refresh) =>
      import("./regional-trains").then(({ regionalTrains }) =>
        regionalTrains(pane, signal, refresh, handoff),
      ),
    minZoom: -5,
    bounds: railBounds,
    error: "Die Züge auf der Strecke konnten nicht geladen werden.",
  };
  const airfieldLayer: StreetLayer = {
    load: async (pane, signal) => (await import("./gliders")).gliders(pane, signal),
    displayRate: true,
    minZoom: -1,
    bounds: airfield.bounds,
    error: "Die Segelflugzeuge konnten nicht geladen werden.",
  };
  const roadLayer: StreetLayer = {
    load: async (...args) => (await import("./regional-traffic")).regionalTraffic(...args),
    displayRate: true,
    minZoom: 0,
    bounds: bounds.roadTraffic,
    error: "Der Straßenverkehr konnte nicht geladen werden.",
  };
  const training = [
    [
      "parklauf",
      "Lauf im Schlosspark",
      "Nördlicher Parkweg",
      () => import("../data/venues/parklauf.json"),
    ],
    [
      "lauf-zellersee",
      "Lauf in Richtung Zellersee",
      "Westlich des Zellersees",
      () => import("../data/venues/lauf-zellersee.json"),
    ],
    [
      "lauf-ach",
      "Lauf an der Ach",
      "Südlich der Wolfegger Ach",
      () => import("../data/venues/lauf-ach.json"),
    ],
    [
      "sportplatzrunde",
      "Gemeinsam warmlaufen",
      "Sportplatz Kißlegg",
      () => import("../data/venues/sportplatzrunde.json"),
    ],
  ] as const;
  const shops = [
    [
      "aldi",
      "Einkauf bei ALDI SÜD",
      "Siemensstraße 5 · Zaisenhofen",
      () => import("../data/shopping-aldi.json"),
    ],
    [
      "feneberg",
      "Einkauf bei Feneberg",
      "Pfarrer-Lohr-Straße 1",
      () => import("../data/shopping-feneberg.json"),
    ],
    ["netto", "Einkauf bei Netto", "Erlenweg 3", () => import("../data/shopping-netto.json")],
    [
      "edeka",
      "Einkauf bei EDEKA Hammer",
      "Erlenweg 1",
      () => import("../data/shopping-edeka.json"),
    ],
  ] as const;
  const venuesAndTrips = [
    {
      id: "hotel-yoga",
      title: "Yoga im Hotelgarten",
      location: "Hotel Sonnenstrahl",
      scenery: false,
      zoom: 5.25,
      ambient: false,
      manifest: () => import("../data/venues/hotel-yoga.json"),
    },
    {
      id: "klaeranlage",
      title: "Kontrollgang an den Klärbecken",
      location: "Kläranlage Kißlegg · Löhle 4",
      scenery: true,
      zoom: 4.75,
      ambient: false,
      manifest: () => import("../data/venues/klaeranlage.json"),
    },
    {
      id: "strandbad",
      title: "Badetag",
      location: "Strandbad am Obersee",
      scenery: true,
      zoom: 4.5,
      ambient: true,
      minor: true,
      manifest: () => import("../data/venues/strandbad.json"),
    },
    {
      id: "schlosspark-spielplatz",
      title: "Schaukeln und Rutschen",
      location: "Spielplatz im Schlosspark",
      scenery: false,
      zoom: 5.5,
      ambient: true,
      minor: true,
      manifest: () => import("../data/venues/schlosspark-spielplatz.json"),
    },
    {
      id: "pizza-express",
      title: "Pizza-Tour",
      location: "Da Salvatore · Zaisenhofen – Kißlegg",
      scenery: false,
      zoom: 5.25,
      ambient: false,
      manifest: () => import("../data/venues/pizza-express.json"),
    },
    {
      id: "einkaufsfahrt",
      title: "Vom Hotel zum Einkauf",
      location: "Sonnenstrahl · Feneberg",
      scenery: false,
      zoom: 5,
      ambient: true,
      minor: true,
      manifest: () => import("../data/venues/einkaufsfahrt.json"),
    },
    {
      id: "besorgung-aldi",
      title: "Einkaufsfahrt zu ALDI",
      location: "Siemensstraße",
      scenery: false,
      zoom: 5,
      ambient: true,
      minor: true,
      manifest: () => import("../data/venues/besorgung-aldi.json"),
    },
    {
      id: "besorgung-netto",
      title: "Einkaufsfahrt zu Netto und EDEKA",
      location: "Erlenweg",
      scenery: false,
      zoom: 5,
      ambient: true,
      minor: true,
      manifest: () => import("../data/venues/besorgung-netto.json"),
    },
    {
      id: "besorgung-edeka",
      title: "Einkaufsfahrt zu EDEKA",
      location: "Erlenweg",
      scenery: false,
      zoom: 5,
      ambient: true,
      minor: true,
      manifest: () => import("../data/venues/besorgung-edeka.json"),
    },
    {
      id: "venue-parking",
      title: "Parkende Autos",
      excludeFromSurprise: true,
      location: "Besucherparkplätze",
      scenery: false,
      zoom: 4,
      ambient: true,
      minor: true,
      manifest: () => import("../data/venues/venue-parking.json"),
    },
  ] as const;
  return [
    ...discoveries.map((site) => ({ ...residentDiscovery(site), layer: residentLayer })),
    {
      id: "glasfaser",
      title: "Gestern erst geteert!",
      location: "Glasfaserausbau · Herrenstraße",
      discovery: true,
      highlightSpan: 32,
      view: {
        point: [2368, 1272],
        zoom: 7,
        around: [2349, 1250, 2387, 1294],
        reframeOnPick: true,
      },
      layer: {
        bounds: [worksBounds],
        minZoom: placeZoom(worksBounds),
        load: async (pane, signal) =>
          (await import("./fibre-works")).fibreWorks(pane, signal, worksBounds),
        error: "Die Baustelle an der Herrenstraße konnte nicht geladen werden.",
      },
    },
    {
      id: "hausparty-am-achweg",
      title: "Hausparty am Achweg",
      location: "Fürst-Maximilian-Straße · Achweg",
      discovery: true,
      ambient: true,
      excludeFromSurprise: true,
      highlightSpan: 40,
      view: {
        point: achweg.point,
        zoom: 6.75,
        around: achweg.partyBounds,
        reframeOnPick: true,
      },
      layer: {
        bounds: [achwegSetting.bounds, achweg.bounds, achweg.partyBounds],
        minZoom: placeZoom(achwegSetting.bounds),
        load: async (pane, signal) => (await import("./achweg")).achwegRoofs(pane, signal),
        error: "Die Hausparty am Achweg konnte nicht geladen werden.",
      },
    },
    ...places.map(([id, title, location, directory, scene]) => ({
      id,
      title,
      location,
      ambient: true,
      minor: true,
      // The terrier already represents the skatepark in the surprise picker.
      excludeFromSurprise: id === "skaterampen",
      view: { bounds: scene.bounds },
      layer: {
        bounds: paintedBounds(scene.tiles),
        minZoom: placeZoom(scene.bounds),
        load: async (pane: HTMLElement, signal: AbortSignal) =>
          (await import("./static-scenery")).staticScenery(pane, signal, directory, scene),
        error: `Die Ansicht „${title}“ konnte nicht geladen werden.`,
      },
    })),
    {
      id: "spitalmauer",
      title: "Die alte Spitalmauer",
      location: "Bärenweiler",
      ambient: true,
      minor: true,
      view: { bounds: wall.bounds },
      layer: {
        bounds: paintedBounds(wall.tiles),
        minZoom: placeZoom(wall.bounds),
        load: async (pane: HTMLElement, signal: AbortSignal) =>
          (await import("./spital-wall")).spitalWall(pane, signal),
        error: "Die Spitalmauer konnte nicht geladen werden.",
      },
    },
    ...neighbourhood.map(({ id, title, location, point, bounds, discovery }) => ({
      id,
      title,
      location,
      ambient: true,
      minor: !discovery || id === "hofrennen",
      discovery,
      groupBounds: discovery ? bounds[0] : undefined,
      view: id === "hofrennen" ? { point, zoom: 6.25, around: bounds[0] } : { point, zoom: 5.5 },
      layer: {
        bounds,
        minZoom: discovery ? placeZoom(bounds[0]) : storyZoom,
        load: async (pane: HTMLElement, signal: AbortSignal, refresh: () => void) => {
          const [{ default: loops }, { loopingScene }] = await Promise.all([
            import("../data/neighbourhood-loops.json"),
            import("./looping-scene"),
          ]);
          signal.throwIfAborted();
          const load = loopingScene(
            loops[id as keyof typeof loops],
            `neighbourhood/${id}/actors`,
            undefined,
            "neighbourhood-resident",
            discovery ? { id, title } : undefined,
          );
          return load(pane, signal, refresh);
        },
        error: `Die Szene „${title}“ konnte nicht geladen werden.`,
      },
    })),
    ...residentDrives.map((drive) => ({
      id: drive.id,
      title: drive.title,
      location: drive.location,
      ambient: true,
      drive,
      ...residentJourney(drive),
      view: { point: drive.point, zoom: 4.5 },
      layer: {
        bounds: drive.bounds,
        minZoom: vehicleZoom,
        displayRate: true,
        load: async (
          pane: HTMLElement,
          signal: AbortSignal,
          refresh: () => void,
          report: (failed: boolean) => void,
        ) => {
          const { residentDrive } = await import("./resident-drives");
          return residentDrive(drive.id)(pane, signal, refresh, report);
        },
        error: `Die Fahrt „${drive.title}“ konnte nicht geladen werden.`,
      },
    })),
    {
      id: "rundflug",
      title: "Rundflug im Doppeldecker",
      location: "Kißlegg von oben",
      pointAt: sightseeingPoint,
      landmarkAt: sightseeingLandmark,
      highlightSpan: 49,
      // Start with the landscape in view even after a close-up tap. The
      // pilot crosses a phone's width in under a second at inspection zoom.
      view: { point: region.points.palace, zoom: 3.25, reframeOnPick: true },
      layer: {
        load: async (pane) => (await import("./biplane")).biplane(pane),
        displayRate: true,
        approaching: planeApproaching,
        minZoom: objectZoom(37),
        bounds: sightseeingBounds,
        error: "Der Doppeldecker konnte nicht geladen werden.",
      },
    },
    {
      ...balloonRide,
      location: "Über den drei Seen",
      pointAt: balloonPoint,
      landmarkAt: balloonLandmark,
      highlightSpan: 94,
      view: { point: region.points.palace, zoom: 4.25, reframeOnPick: true },
      layer: balloonLayer,
    },
    {
      ...gooseStory,
      location: "Am Ballonkorb",
      pointAt: duetPoint,
      landmarkAt: duetChapter,
      highlightSpan: 38,
      view: { point: region.points.palace, zoom: 6, reframeOnPick: true },
      layer: balloonLayer,
    },
    {
      id: "parkfest",
      title: "Parkfest mit Livemusik",
      location: "Schlosspark",
      view: { bounds: bounds.parkfest },
      layer: {
        load: lazyLoop(() => import("../data/party.json"), "party", "party-decor", "party-guest"),
        minZoom: placeZoom(bounds.parkfest),
        bounds: [bounds.parkfest],
        error: "Das Parkfest konnte nicht geladen werden.",
      },
    },
    {
      id: "betonwerk",
      ambient: true,
      minor: true,
      title: "Betonwerk Rinninger",
      location: "Stolzenseeweg 9",
      view: { point: works.point, zoom: 4 },
      layer: {
        load: lazyLoop(
          () => import("../data/concrete-works.json"),
          "concrete-works/actors",
          "concrete-works/plant-decor",
          "works-actor",
        ),
        minZoom: placeZoom(works.bounds),
        bounds: [works.bounds],
        error: "Das Betonwerk konnte nicht geladen werden.",
      },
    },
    ...trains.map((train) => ({
      id: train.id,
      group: "rail" as const,
      title: train.title,
      location: train.id === "bodo" ? "Reute · Bahnhof Kißlegg" : "Wallmusried · Bahnhof Kißlegg",
      pointAt: train.followPoint,
      arrival: arrival(train.followPoint),
      view: { point: station.point, zoom: followZoom },
      layer: stationLayer,
      routeLayer: railwayLayer,
    })),
    {
      id: "segelflug",
      group: "flight",
      title: "Segelflug am Windenstart",
      location: "Wallmusried",
      view: { point: airfield.point, zoom: 2 },
      layer: airfieldLayer,
    },
    ...airfield.fleet.map(({ id, name }, slot) => ({
      id,
      group: "flight" as const,
      title: name,
      location: "Segelflug · Wallmusried",
      pointAt: (elapsed: number) => {
        const { x, y } = flightSample(elapsed, slot);
        return [x, y];
      },
      view: { point: airfield.point, zoom: followZoom },
      layer: airfieldLayer,
    })),
    {
      id: "schlosspark-enten",
      ambient: true,
      minor: true,
      title: "Enten auf dem Teich",
      location: "Schlosspark",
      view: { bounds: bounds.ducks },
      layer: {
        load: lazyLoop(() => import("../data/ducks.json"), "ducks", undefined, "pond-duck"),
        minZoom: 3,
        bounds: [bounds.ducks],
        error: "Die Enten im Schlosspark konnten nicht geladen werden.",
      },
    },
    {
      id: "grundschule",
      title: "Große Pause",
      location: "Grundschule",
      view: { bounds: bounds.schoolyard.focus },
      layer: {
        load: lazyLoop(
          () => import("../data/schoolyard.json"),
          "schoolyard",
          "schoolyard-decor",
          "schoolyard-person",
        ),
        minZoom: placeZoom(bounds.schoolyard.bounds),
        bounds: [bounds.schoolyard.bounds],
        error: "Der Pausenhof konnte nicht geladen werden.",
      },
    },
    {
      id: "fahrradschule",
      title: "Radfahrstunde",
      location: "Jugendverkehrsschule",
      view: { bounds: bounds.cyclingSchool },
      layer: {
        load: lazyLoop(
          () => import("../data/cycling-school.json"),
          "cycling-school",
          "cycling-school-markings",
          "cycling-lesson",
        ),
        minZoom: placeZoom(bounds.cyclingSchool),
        bounds: [bounds.cyclingSchool],
        error: "Die Fahrradschule konnte nicht geladen werden.",
      },
    },
    {
      id: "bikepark-runden",
      title: "Runden im Bikepark",
      location: "Bikepark Kißlegg",
      view: { point: region.points.bikepark, zoom: 4 },
      layer: {
        load: async (pane) => (await import("./bike-riders")).bikeRiders(pane),
        minZoom: 1.75,
        bounds: [bounds.bikepark],
        error: "Der Bikepark konnte nicht geladen werden.",
      },
    },
    ...venuesAndTrips.map(({ id, zoom, scenery, manifest, ...details }) => {
      const site = venues[id];
      type VenueManifest = Awaited<ReturnType<typeof manifest>>["default"];
      return {
        id,
        ...details,
        ...venueJourney(id),
        view: { point: site.point, zoom },
        layer: {
          load: lazyLoop<VenueManifest>(
            manifest,
            `${id}/actors`,
            `${id}/forecourt.rgba`,
            "venue-actor",
          ),
          approaching: errandApproach(id),
          minZoom: scenery ? placeZoom(site.bounds[0]) : vehicleZoom,
          bounds: site.bounds,
          error: `Die Szene „${details.title}“ konnte nicht geladen werden.`,
        },
      };
    }),
    ...training.map(([id, title, location, manifest]) => {
      const { camera, point, bounds } = runs[id];
      return {
        id,
        title,
        location,
        ambient: true,
        minor: true,
        pointAt: (seconds: number) => driveCamera(camera, seconds),
        view: { point, zoom: 6 },
        layer: {
          load: lazyLoop(manifest, `${id}/actors`, undefined, "venue-actor"),
          minZoom: storyZoom,
          bounds,
          error: `Die Szene „${title}“ konnte nicht geladen werden.`,
        },
      };
    }),
    ...shops.map(([key, title, location, loadManifest]) => {
      const folder = `shopping-${key}`;
      return {
        id: `einkauf-${key}`,
        ...venueJourney(folder),
        ambient: true,
        title,
        location,
        view: { point: shopping[key].point, zoom: 4.75 },
        layer: {
          load: lazyLoop(
            loadManifest,
            `${folder}/actors`,
            `${folder}/forecourt.rgba`,
            "shopping-actor",
          ),
          minZoom: placeZoom(shopping[key].bounds),
          bounds: [shopping[key].bounds],
          error: `Die Szene „${title}“ konnte nicht geladen werden.`,
        },
      };
    }),
    ...encounters.map(({ id, title, location, point, bounds, sceneryBounds, dressed }) => ({
      id,
      title,
      location,
      ambient: !isPublicScene(id),
      minor: id === "ufo-landung",
      discovery: true,
      ...encounterCamera(id, point, bounds, dressed ? sceneryBounds : undefined),
      layer: {
        bounds: [sceneryBounds ?? bounds],
        // Without scenery the box holds just the figures, so it counts as one object.
        minZoom:
          sceneryBounds || id === "wald-dinos"
            ? placeZoom(sceneryBounds ?? bounds)
            : objectZoom(Math.max(bounds[2] - bounds[0], bounds[3] - bounds[1])),
        load: async (pane: HTMLElement, signal: AbortSignal, refresh: () => void) => {
          if (id === "wald-dinos") {
            const { woodland } = await import("./woodland");
            return woodland(pane, signal, refresh, { id, title, bounds });
          }
          signal.throwIfAborted();
          // One failed part ends the attempt. The others must not attach
          // their artwork to the emptied pane before the retry.
          const attempt = new AbortController();
          const stop = () => attempt.abort();
          signal.addEventListener("abort", stop, { once: true });
          const sources = Promise.all([
            import("../data/encounter-loops.json"),
            import("./looping-scene"),
          ]);
          const story = sources.then(([{ default: loops }, { loopingScene }]) => {
            attempt.signal.throwIfAborted();
            return loopingScene(
              loops[id as keyof typeof loops],
              `encounters/${id}/actors`,
              id === "torflore"
                ? `encounters/${id}/moor`
                : dressed
                  ? `scene-dressing/${id}/ground`
                  : undefined,
              "venue-actor",
              { id, title },
            )(pane, attempt.signal, refresh);
          });
          try {
            if (!dressed) return await story;
            // Fetch the companion manifest alongside the story. Start the
            // story's artwork first even if the companions arrive sooner.
            const [scene] = await Promise.all([
              import("./scene-dressing").then(async ({ dressedScene }) => {
                const [, { loopingScene }] = await sources;
                attempt.signal.throwIfAborted();
                return dressedScene(
                  id,
                  story,
                  (cell, name) => loopingScene(cell, name, undefined, "venue-actor"),
                  pane,
                  attempt.signal,
                  refresh,
                );
              }),
              story,
            ]);
            return scene;
          } catch (error) {
            signal.removeEventListener("abort", stop);
            stop();
            throw error;
          }
        },
        error: `Die Szene „${title}“ konnte nicht geladen werden.`,
      },
    })),
    ...(
      [
        ["burgermoos", "Familienausflug ins Burgermoos", "Erlebnispfad · Bohlensteg"],
        ["zellersee-runde", "Am Zellersee entlang", "Ortsrunde · Westufer"],
        ["wiesengaenger", "Auf dem Wiesengängerweg", "Obersee · Richtung Strandbad"],
      ] as const
    ).map(([id, title, location]) => {
      const { camera, bounds } = hikes[id];
      return {
        id,
        title,
        location,
        ambient: id !== "burgermoos",
        minor: id !== "burgermoos",
        view: { point: camera[0].slice(1), zoom: 6 },
        pointAt: (elapsed: number) => driveCamera(camera, elapsed),
        followMinZoom: figureZoom,
        layer: {
          bounds,
          // The timber trail is scenery, its walkers are not.
          minZoom: id === "burgermoos" ? 1.5 : storyZoom,
          load: async (pane: HTMLElement, signal: AbortSignal, refresh: () => void) =>
            (await import("./hiking")).hiking(id, pane, signal, refresh),
          error: `Die Wanderung „${title}“ konnte nicht geladen werden.`,
        },
      };
    }),
    {
      id: "spaziergang",
      ambient: true,
      minor: true,
      title: "Zu Fuß durchs Dorf",
      location: "Herrenstraße",
      view: { bounds: bounds.walks[0] },
      layer: {
        load: async (pane, signal, refresh) =>
          (await import("./walkers")).walkers(pane, signal, refresh),
        minZoom: 1,
        bounds: bounds.walks,
        error: "Die Fußgänger konnten nicht geladen werden.",
      },
    },
    {
      id: "kreuzung",
      ambient: true,
      minor: true,
      title: "Autos an der Kreuzung",
      location: "Herrenstraße",
      view: { point: bounds.junction.point, zoom: 4 },
      activeSeconds: bounds.junction.activeSeconds,
      layer: roadLayer,
    },
    {
      id: "zugweide",
      title: "Wenn der Zug vorbeifährt",
      location: "Weide bei Burg",
      ambient: true,
      view: { point: [-2016, 666], zoom: 5.75, around: [-2034, 629, -1998, 695] },
      layer: {
        load: async (pane, signal, refresh) => {
          const [{ railPasture }, { loopingScene }] = await Promise.all([
            import("./rail-pasture"),
            import("./looping-scene"),
          ]);
          return railPasture(pane, signal, refresh, trains, loopingScene);
        },
        minZoom: 2.5,
        bounds: [[-2034, 673, -1998, 695]],
        error: "Die Kühe an der Bahnstrecke konnten nicht geladen werden.",
      },
    },
    {
      id: "silberschwarm",
      ambient: true,
      title: "Gold zwischen Silber",
      location: "Fischschwarm im Zellersee",
      tapHint: "Tipp neben die Fische.",
      view: { point: [1399, 2348], zoom: 6 },
      layer: {
        load: async (pane, _signal, refresh) =>
          (await import("./lake-life")).lakeLife(pane, refresh),
        // The group is 12 native pixels across. Keep the individual fish
        // distinguishable, and avoid a sub-pixel shimmer on a wide map.
        minZoom: 3.25,
        bounds: [
          [820, 1450, 2000, 2910], // Zellersee
          [-1800, -2500, 320, -290], // Obersee
          [650, 5520, 1210, 6120], // Lautersee
        ],
        error: "Der Fischschwarm konnte nicht geladen werden.",
      },
    },
    {
      id: "graugaense",
      ambient: true,
      title: "Graugänse im Formationsflug",
      location: "Zellersee · Schlosspark",
      pointAt: flockView,
      view: { point: region.points.palace, zoom: followZoom },
      layer: {
        load: async (pane) => (await import("./bird-flock")).birdFlock(pane),
        displayRate: true,
        approaching: flockApproaching,
        minZoom: 1.5,
        bounds: flockBounds,
        error: "Die Graugänse konnten nicht geladen werden.",
      },
    },
    {
      id: "bahnuebergang",
      ambient: true,
      title: "Schranken am Bahnübergang",
      location: "Schloßstraße · L 265",
      view: { point: bounds.crossing.point, zoom: 5 },
      activeSeconds: bounds.crossing.activeSeconds,
      layer: {
        load: async (pane) => (await import("./level-crossings")).levelCrossings(pane),
        displayRate: true,
        minZoom: vehicleZoom,
        bounds: bounds.crossing.bounds,
        error: "Die Bahnschranken konnten nicht geladen werden.",
      },
    },
    {
      id: "zaisenhofen-verkehr",
      ambient: true,
      minor: true,
      title: "Verkehr in Zaisenhofen",
      location: "Wangener Straße · L 265",
      view: { point: bounds.zaisenhofen.point, zoom: 3 },
      activeSeconds: bounds.zaisenhofen.activeSeconds,
      layer: roadLayer,
    },
  ];
}
