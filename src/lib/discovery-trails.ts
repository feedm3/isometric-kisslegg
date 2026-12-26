import type { RegisteredActivity } from "./map-activities";

type Stop = { id: string; caption: string; zoom?: number };
type Trail = {
  id: "water" | "village" | "country" | "tales";
  title: string;
  preview: string;
  description: string;
  stops: Stop[];
};

export type Visit = { trail: Trail; index: number };

export const trails: Trail[] = [
  {
    id: "water",
    title: "Drei Seen",
    preview: "seegespenst",
    description: "Vom Sprungturm zum Seeungeheuer",
    stops: [
      { id: "platsch-am-obersee", caption: "Ein Sprung in den Obersee" },
      { id: "knapp-am-haken-vorbei", caption: "Anglerglück am Zellersee" },
      { id: "silberschwarm", caption: "Unter dem Angelboot" },
      { id: "frosch-mit-vorsprung", caption: "Im Schilf am Lautersee" },
      { id: "seegespenst", caption: "Der kleine Drache vom Lautersee" },
    ],
  },
  {
    id: "village",
    title: "Rund ums Schloss",
    preview: "schlossstoerche",
    description: "Markttag, Erdbeereis und Musik im Park",
    stops: [
      { id: "schlossstoerche", caption: "Im Nest auf dem Schlossdach", zoom: 7.25 },
      { id: "apfel-im-hut", caption: "Wochenmarkt am Rathaus", zoom: 6 },
      { id: "eisnase", caption: "Erdbeereis bei Dolomiti", zoom: 6.75 },
      { id: "baerenexpress", caption: "Kinderflohmarkt am Ententeich", zoom: 6.25 },
      { id: "parkfest", caption: "Livemusik im Schlosspark" },
    ],
  },
  {
    id: "country",
    title: "Über die Weiden",
    preview: "strohhutdieb",
    description: "Ein Ausflug zu Kälbern, Pferden und Bienen",
    stops: [
      { id: "hatschi", caption: "Bei den Kälbchen in Oberriedgarten" },
      { id: "strohhutdieb", caption: "Auf der Koppel bei Unterhorgen", zoom: 6.5 },
      { id: "bienenbart", caption: "Zwischen Obstbäumen und Bienen", zoom: 6.75 },
      { id: "rasenmaeher", caption: "Zwei Rasenmäher im Solarpark" },
    ],
  },
  {
    id: "tales",
    title: "Wie im Märchen",
    preview: "flugschwein",
    description: "Flugversuche und ein Wald voller Saurier",
    stops: [
      { id: "flugschwein", caption: "Abflug in Waffenried" },
      { id: "dackelflug", caption: "Drachenwind in Straßburg" },
      { id: "froschkoenig", caption: "Der König von Rempertshofen", zoom: 7.75 },
      { id: "wald-dinos", caption: "Urzeit im Wald bei Burg" },
    ],
  },
];

// Keep each story's ordinary hash. Frame the action itself on the tour
// and use a tighter shot for small scenes like the storks on the roof.
export function trailStop(activities: RegisteredActivity[], visit: Visit) {
  const stop = visit.trail.stops[visit.index];
  const activity = activities.find((scene) => scene.id === stop.id);
  if (!activity) return;
  if (!("point" in activity.view) || !activity.groupBounds) return activity;
  const [l, t, r, b] = activity.groupBounds;
  return {
    ...activity,
    view: {
      point: [(l + r) / 2, (t + b) / 2],
      zoom: stop.zoom ?? activity.view.zoom,
      around: stop.zoom ? [l - 2, t, r + 2, b] : activity.view.around,
    },
  };
}
