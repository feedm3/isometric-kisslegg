import type { MapActivity } from "./map-activities";

export const beaverInterview = "der-biber-sitzt-am-laengeren-hebel";

// Mix short local stories and journeys first, then keep the train and glider
// choices together. Each theme reads in the same order as the full guide.
const publicLineup = [
  [beaverInterview, "nature"],
  ["ballonfahrt", "travel"],
  ["parkfest", "village"],
  ["schlossstoerche", "nature"],
  ["glasfaser", "village"],
  ["hausparty-am-achweg", "village"],
  ["feuerwehr", "village"],
  ["skatepark", "village"],
  ["pizza-express", "travel"],
  ["rasenmaeher", "nature"],
  ["rundflug", "travel"],
  ["eisnase", "village"],
  ["amtsschimmel", "village"],
  ["platsch-am-obersee", "nature"],
  ["baerenexpress", "village"],
  ["gans-schoen-verliebt", "nature"],
  ["tubablasen", "village"],
  ["endlich-da", "village"],
  ["burgermoos", "nature"],
  ["torflore", "nature"],
  ["apfel-im-hut", "village"],
  ["loewenmaehne", "village"],
  ["strohhutdieb", "nature"],
  ["notenflug", "village"],
  ["knapp-am-haken-vorbei", "nature"],
  ["regenbogen", "village"],
  ["karottenflitzer", "village"],
  ["grundschule", "village"],
  ["trockenspringen", "village"],
  ["realschule", "village"],
  ["pausenaufsicht", "village"],
  ["fahrradschule", "village"],
  ["bikepark-runden", "village"],
  ["beinschuss", "village"],
  ["la-ola", "village"],
  ["ballregen", "village"],
  ["sandkoepfe", "village"],
  ["flunkyball", "village"],
  ["hotel-yoga", "village"],
  ["klaeranlage", "village"],
  ["ice", "travel"],
  ["arverio", "travel"],
  ["bodo", "travel"],
  ["segelflug", "travel"],
  ["segelflug-ask-13", "travel"],
  ["segelflug-dg-300", "travel"],
  ["segelflug-twin-astir-ii-acro", "travel"],
] as const;

type SceneTheme = (typeof publicLineup)[number][1];

function publicIds(theme: SceneTheme) {
  return publicLineup.filter(([, topic]) => topic === theme).map(([id]) => id);
}

const ranks = new Map<string, number>(publicLineup.map(([id], index) => [id, index]));

export function isPublicScene(id: string) {
  return ranks.has(id);
}

export function publicScenes(activities: MapActivity[]) {
  const rank = ({ id }: MapActivity) => ranks.get(id) ?? ranks.size;
  return activities.filter(({ ambient }) => !ambient).sort((a, b) => rank(a) - rank(b));
}

// Tips follow the same themes in every view. Classify them by the subject
// of the story, even when it moves (geese) or takes place by a railway (calf).
export const sceneThemes = [
  {
    id: "village",
    name: "Dorfleben",
    ids: [
      ...publicIds("village"),
      "hochzeitsfoto",
      "bluetenregen",
      "entenlift",
      "glanzparade",
      "kaffeepause-am-see",
      "gartenfest",
      "fliegende-scheibe",
      "zwergenstart",
      "handstand",
      "gartenmusik",
      "gartendrachen",
      "hundetrick",
      "gartentischtennis",
      "gartenatelier",
      "seifenblasen",
      "doppelpass",
      "seilspringen",
      "apfelernte",
      "blumendusche",
    ],
  },
  {
    id: "nature",
    name: "Natur",
    ids: [
      ...publicIds("nature"),
      "wald-dinos",
      "graugaense",
      "zugweide",
      "seegespenst",
      "maulwurfspost",
      "silberschwarm",
      "dackelflug",
      "zwei-biber-ein-ast",
      "hatschi",
      "frosch-mit-vorsprung",
      "flugschwein",
      "bienenbart",
      "gummistiefel",
      "froschkoenig",
      "schafweide",
      "schneckenrennen",
      "sockenkarussell",
      "sonnenblumenwunder",
      "zauberhase",
      "huehnerzirkus",
      "heuballett",
      "zirkusschaf",
    ],
  },
  {
    id: "travel",
    name: "Unterwegs",
    ids: [
      ...publicIds("travel"),
      "bahnuebergang",
      "grosse-landpartie",
      "besuch-beim-gartenfest",
      "kleine-feierabendrunde",
      "einkauf-im-viertel",
      "einkauf-feneberg",
      "einkauf-edeka",
      "einkauf-netto",
      "einkauf-aldi",
    ],
  },
] as const;

export function tipGroups(activities: MapActivity[]) {
  const hidden = new Map(
    activities.filter(({ ambient, minor }) => ambient && !minor).map((entry) => [entry.id, entry]),
  );
  return sceneThemes.map(({ id, name, ids }) => {
    const scenes: MapActivity[] = [];
    for (const key of ids) {
      const scene = hidden.get(key);
      if (scene) scenes.push(scene);
    }
    return { id, name, scenes };
  });
}
