import atlas from "../data/atlas.json";
import works from "../data/concrete-works-view.json";
import airfield from "../data/gliders.json";
import neighbourhood from "../data/neighbourhood.json";
import region from "../data/region.json";
import discoveries from "../data/resident-discoveries.json";
import residentDrives from "../data/resident-drives.json";
import shopping from "../data/shopping.json";
import station from "../data/station.json";
import venues from "../data/venues/venue-views.json";
import { flightSample } from "./glider-flight";
import { lazyLoop } from "./lazy-loop";
import { residentDiscovery } from "./resident-discoveries";
import { driveCamera } from "./resident-drives-camera";
import type { StreetScene } from "./street-sprites";
import { railBounds, trainMaskZoom, trains } from "./train-routes";

export type MapActivity = {
  id: string;
  title: string;
  location: string;
  pointAt?: (elapsed: number) => number[];
  drive?: { phase: number; period: number; stops: { start: number; end: number; label: string }[] };
  discovery?: boolean;
  group?: "rail" | "flight";
  train?: (typeof trains)[number];
  view: { bounds: number[] } | { point: number[]; zoom: number };
};

type StreetLayer = {
  elapsed?: (elapsed: number) => number;
  displayRate?: boolean;
  load: (
    pane: HTMLElement,
    signal: AbortSignal,
    refresh: () => void,
    report: (failed: boolean) => void,
  ) => Promise<StreetScene>;
  minZoom: number;
  bounds: number[][];
  error: string;
};

export type SceneBounds = {
  roadTraffic: number[][];
  parkfest: number[];
  ducks: number[];
  schoolyard: { bounds: number[]; focus: number[] };
  cyclingSchool: number[];
  walks: number[][];
  bikepark: number[];
};

export type RegisteredActivity = MapActivity & {
  layer: StreetLayer;
  routeLayer?: StreetLayer;
  ambient?: boolean;
};

export function mapActivities(
  bounds: SceneBounds,
  railwayTime: (elapsed: number) => number,
): RegisteredActivity[] {
  const followZoom = 3.5;
  const residentLayer: StreetLayer = {
    load: async (...args) => (await import("./atlas-residents")).atlasResidents(...args),
    minZoom: 2,
    bounds: [region.bounds],
    error: "Ein Teil des Lebens auf der Karte konnte nicht geladen werden.",
  };
  const stationLayer: StreetLayer = {
    displayRate: true,
    elapsed: railwayTime,
    load: (pane, signal) =>
      import("./station").then(({ stationTrains }) => stationTrains(pane, signal)),
    minZoom: trainMaskZoom,
    bounds: station.bounds,
    error: "Die Züge konnten nicht geladen werden.",
  };
  const railwayLayer: StreetLayer = {
    displayRate: true,
    elapsed: railwayTime,
    load: (pane, signal, refresh) =>
      import("./regional-trains").then(({ regionalTrains }) =>
        regionalTrains(pane, signal, refresh),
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
      "Erlenweg 2 · früherer Standort",
      () => import("../data/shopping-edeka.json"),
    ],
  ] as const;
  const venuesAndTrips = [
    [
      "hotel-yoga",
      "Yoga im Hotelgarten",
      "Hotel Sonnenstrahl",
      5.25,
      () => import("../data/venues/hotel-yoga.json"),
    ],
    [
      "klaeranlage",
      "Kontrollgang an den Klärbecken",
      "Kläranlage Kißlegg · Löhle 4",
      4.75,
      () => import("../data/venues/klaeranlage.json"),
    ],
    [
      "strandbad",
      "Badetag",
      "Strandbad am Obersee",
      4.5,
      () => import("../data/venues/strandbad.json"),
    ],
    [
      "schlosspark-spielplatz",
      "Schaukeln und Rutschen",
      "Spielplatz im Schlosspark",
      5.5,
      () => import("../data/venues/schlosspark-spielplatz.json"),
    ],
    [
      "pizza-express",
      "Pizza Tour",
      "Da Salvatore · Steinbeisstraße 7/1",
      5.25,
      () => import("../data/venues/pizza-express.json"),
    ],
    [
      "einkaufsfahrt",
      "Vom Hotel zum Einkauf",
      "Sonnenstrahl · Feneberg",
      5,
      () => import("../data/venues/einkaufsfahrt.json"),
    ],
    [
      "besorgung-aldi",
      "Einkaufsfahrt zu ALDI",
      "Siemensstraße",
      5,
      () => import("../data/venues/besorgung-aldi.json"),
    ],
    [
      "besorgung-netto",
      "Einkaufsfahrt zu Netto",
      "Erlenweg",
      5,
      () => import("../data/venues/besorgung-netto.json"),
    ],
    [
      "besorgung-edeka",
      "Einkaufsfahrt zu EDEKA",
      "Erlenweg",
      5,
      () => import("../data/venues/besorgung-edeka.json"),
    ],
    [
      "venue-parking",
      "Parkende Autos",
      "Besucherparkplätze",
      4,
      () => import("../data/venues/venue-parking.json"),
    ],
  ] as const;
  return [
    ...discoveries.map((site) => ({ ...residentDiscovery(site), layer: residentLayer })),
    ...neighbourhood.map(({ id, title, location, point, bounds, discovery }) => ({
      id,
      title,
      location,
      ambient: true,
      discovery,
      view: { point, zoom: 5.5 },
      layer: {
        bounds,
        minZoom: 2.5,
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
      pointAt: (elapsed: number) => driveCamera(drive.camera, elapsed + drive.phase),
      view: { point: drive.point, zoom: 4.5 },
      layer: {
        bounds: drive.bounds,
        minZoom: 1.5,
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
      id: "parkfest",
      title: "Parkfest mit Livemusik",
      location: "Schlosspark",
      view: { bounds: bounds.parkfest },
      layer: {
        load: lazyLoop(() => import("../data/party.json"), "party", "party-decor", "party-guest"),
        minZoom: 2.5,
        bounds: [bounds.parkfest],
        error: "Das Parkfest konnte nicht geladen werden.",
      },
    },
    {
      id: "betonwerk",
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
        minZoom: 1.5,
        bounds: [works.bounds],
        error: "Das Betonwerk konnte nicht geladen werden.",
      },
    },
    ...trains.map((train) => ({
      id: train.id,
      group: "rail" as const,
      title: train.title,
      location: train.id === "bodo" ? "Reute · Bahnhof Kißlegg" : "Wallmusried · Bahnhof Kißlegg",
      train,
      pointAt: (elapsed: number) => train.point(railwayTime(elapsed)),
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
        minZoom: 2,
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
        minZoom: 2.5,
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
    ...venuesAndTrips.map(([id, title, location, zoom, manifest]) => {
      const site = venues[id];
      return {
        id,
        title,
        location,
        ambient: id === "venue-parking" || id === "einkaufsfahrt" || id.startsWith("besorgung-"),
        pointAt:
          "camera" in site ? (elapsed: number) => driveCamera(site.camera, elapsed) : undefined,
        view: { point: site.point, zoom },
        layer: {
          load:
            id === "strandbad" || id === "klaeranlage"
              ? lazyLoop(manifest, `${id}/actors`, `${id}/forecourt.rgba`, "venue-actor")
              : lazyLoop(manifest, `${id}/actors`, undefined, "venue-actor"),
          minZoom: 2.5,
          bounds: site.bounds,
          error: `Die Szene „${title}“ konnte nicht geladen werden.`,
        },
      };
    }),
    ...shops.map(([key, title, location, loadManifest]) => {
      const folder = `shopping-${key}`;
      return {
        id: `einkauf-${key}`,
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
          minZoom: 2,
          bounds: [shopping[key].bounds],
          error: `Die Szene „${title}“ konnte nicht geladen werden.`,
        },
      };
    }),
    {
      id: "spaziergang",
      ambient: true,
      title: "Zu Fuß durchs Dorf",
      location: "Herrenstraße",
      view: { point: atlas.points.ochsen, zoom: 4 },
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
      title: "Autos an der Kreuzung",
      location: "Herrenstraße",
      view: { point: atlas.points.junction, zoom: 4 },
      layer: {
        displayRate: true,
        load: async (pane, signal, refresh) =>
          (await import("./vehicle-layer")).vehicleLayer(pane, signal, refresh),
        minZoom: 0,
        bounds: atlas.traffic.bounds,
        error: "Die Autos konnten nicht geladen werden.",
      },
    },
    {
      id: "zaisenhofen-verkehr",
      ambient: true,
      title: "Verkehr in Zaisenhofen",
      location: "Siemensstraße und Steinbeisstraße",
      view: { point: region.points.salvatore, zoom: 3 },
      layer: {
        displayRate: true,
        load: async (...args) => (await import("./regional-traffic")).regionalTraffic(...args),
        minZoom: 1.5,
        bounds: bounds.roadTraffic,
        error: "Ein Teil des Regionalverkehrs konnte nicht geladen werden.",
      },
    },
  ];
}
