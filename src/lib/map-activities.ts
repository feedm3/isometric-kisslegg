import {
  Bike,
  Bird,
  CarFront,
  Footprints,
  GraduationCap,
  Guitar,
  type LucideIcon,
  School,
  TrainFront,
  Truck,
} from "lucide-react";
import atlas from "../data/atlas.json";
import footprint from "../data/footprint.json";
import region from "../data/region.json";
import station from "../data/station.json";
import { lazyLoop } from "./lazy-loop";
import type { StreetScene } from "./street-sprites";
import { railBounds, trainMaskZoom, trains } from "./train-routes";

export type MapActivity = {
  id: string;
  title: string;
  location: string;
  icon: LucideIcon;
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
  const stationLayer: StreetLayer = {
    elapsed: railwayTime,
    load: (pane, signal) =>
      import("./station").then(({ stationTrains }) => stationTrains(pane, signal)),
    minZoom: trainMaskZoom,
    bounds: station.bounds,
    error: "Die Züge konnten nicht geladen werden.",
  };
  const railwayLayer: StreetLayer = {
    elapsed: railwayTime,
    load: (pane, signal, refresh) =>
      import("./regional-trains").then(({ regionalTrains }) =>
        regionalTrains(pane, signal, refresh),
      ),
    minZoom: -5,
    bounds: railBounds,
    error: "Die Züge auf der Strecke konnten nicht geladen werden.",
  };
  return [
    {
      id: "parkfest",
      title: "Parkfest mit Livemusik",
      location: "Schlosspark · Schlossterrasse",
      icon: Guitar,
      view: { bounds: bounds.parkfest },
      layer: {
        load: lazyLoop(() => import("../data/party.json"), "party", "party-decor", "party-guest"),
        minZoom: 2.5,
        bounds: [bounds.parkfest],
        error: "Das Parkfest konnte nicht geladen werden.",
      },
    },
    ...trains.map((train) => ({
      id: train.id,
      title: train.title,
      location: train.id === "bodo" ? "Reute · Bahnhof Kißlegg" : "Wallmusried · Bahnhof Kißlegg",
      icon: TrainFront,
      train,
      view: { point: station.point, zoom: 4 },
      layer: stationLayer,
      routeLayer: railwayLayer,
    })),
    {
      id: "schlosspark-enten",
      title: "Enten auf dem Teich",
      location: "Schlosspark",
      icon: Bird,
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
      location: "Grundschule · Schulhof",
      icon: School,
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
      icon: GraduationCap,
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
      icon: Bike,
      view: { point: region.points.bikepark, zoom: 4 },
      layer: {
        load: async (pane) => (await import("./bike-riders")).bikeRiders(pane),
        minZoom: 1.75,
        bounds: [bounds.bikepark],
        error: "Der Bikepark konnte nicht geladen werden.",
      },
    },
    {
      id: "spaziergang",
      ambient: true,
      title: "Zu Fuß durchs Dorf",
      location: "Herrenstraße",
      icon: Footprints,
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
      icon: CarFront,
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
      icon: Truck,
      view: { point: region.points.salvatore, zoom: 3 },
      layer: {
        displayRate: true,
        load: async (...args) => (await import("./regional-traffic")).regionalTraffic(...args),
        minZoom: 1.5,
        bounds: [footprint.bounds],
        error: "Ein Teil des Regionalverkehrs konnte nicht geladen werden.",
      },
    },
  ];
}
