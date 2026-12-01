import type * as L from "leaflet";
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
import school from "../data/cycling-school.json";
import ducks from "../data/ducks.json";
import footprint from "../data/footprint.json";
import party from "../data/party.json";
import region from "../data/region.json";
import schoolyard from "../data/schoolyard.json";
import station from "../data/station.json";
import walks from "../data/walks.json";
import { bikeRiders } from "./bike-riders";
import { loopingScene } from "./looping-scene";
import type { MapClock } from "./map-clock";
import { parkParty } from "./park-party";
import { regionalTraffic } from "./regional-traffic";
import type { StreetScene } from "./street-sprites";
import { trains } from "./train-routes";
import { vehicleLayer } from "./vehicle-layer";
import { walkers } from "./walkers";

export type MapActivity = {
  id: string;
  title: string;
  location: string;
  icon: LucideIcon;
  subjects?: { title: string; point: (elapsed: number) => number[] }[];
  view: { bounds: number[] } | { point: number[]; zoom: number };
};

type StreetLayer = {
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

type ActivityLayer =
  | StreetLayer
  | { mount: (map: L.Map, signal: AbortSignal, clock: MapClock) => (playing: boolean) => void };

export const activities: (MapActivity & { layer: ActivityLayer; ambient?: boolean })[] = [
  {
    id: "parkfest",
    title: "Parkfest mit Livemusik",
    location: "Schlosspark · Schlossterrasse",
    icon: Guitar,
    view: { bounds: party.bounds },
    layer: {
      load: parkParty,
      minZoom: 2.5,
      bounds: [party.bounds],
      error: "Das Parkfest konnte nicht geladen werden.",
    },
  },
  {
    id: "bahnhof",
    title: "Züge am Bahnsteig",
    location: "Bahnhof Kißlegg",
    icon: TrainFront,
    subjects: trains,
    view: { point: station.point, zoom: 4 },
    layer: {
      load: (pane, signal) =>
        import("./station").then(({ stationTrains }) => stationTrains(pane, signal)),
      minZoom: 2,
      bounds: station.bounds,
      error: "Die Züge konnten nicht geladen werden.",
    },
  },
  {
    id: "schlosspark-enten",
    title: "Enten auf dem Teich",
    location: "Schlosspark",
    icon: Bird,
    view: { bounds: ducks.bounds },
    layer: {
      load: loopingScene(ducks, "ducks", undefined, "pond-duck"),
      minZoom: 3,
      bounds: [ducks.bounds],
      error: "Die Enten im Schlosspark konnten nicht geladen werden.",
    },
  },
  {
    id: "grundschule",
    title: "Große Pause",
    location: "Grundschule · Schulhof",
    icon: School,
    view: { bounds: schoolyard.focus },
    layer: {
      load: loopingScene(schoolyard, "schoolyard", "schoolyard-decor", "schoolyard-person"),
      minZoom: 2,
      bounds: [schoolyard.bounds],
      error: "Der Pausenhof konnte nicht geladen werden.",
    },
  },
  {
    id: "fahrradschule",
    title: "Radfahrstunde",
    location: "Jugendverkehrsschule",
    icon: GraduationCap,
    view: { bounds: school.bounds },
    layer: {
      load: loopingScene(school, "cycling-school", "cycling-school-markings", "cycling-lesson"),
      minZoom: 2.5,
      bounds: [school.bounds],
      error: "Die Fahrradschule konnte nicht geladen werden.",
    },
  },
  {
    id: "bikepark-runden",
    title: "Runden im Bikepark",
    location: "Bikepark Kißlegg",
    icon: Bike,
    view: { point: region.points.bikepark, zoom: 4 },
    layer: { mount: bikeRiders },
  },
  {
    id: "spaziergang",
    ambient: true,
    title: "Zu Fuß durchs Dorf",
    location: "Herrenstraße",
    icon: Footprints,
    view: { point: atlas.points.ochsen, zoom: 4 },
    layer: {
      load: walkers,
      minZoom: 1,
      bounds: walks.routes.map((route) => route.bounds),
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
      load: vehicleLayer,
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
      load: regionalTraffic,
      minZoom: 1.5,
      bounds: [footprint.bounds],
      error: "Ein Teil des Regionalverkehrs konnte nicht geladen werden.",
    },
  },
];
