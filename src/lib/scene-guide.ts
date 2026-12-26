import type { MapActivity } from "./map-activities";

export const beaverInterview = "der-biber-sitzt-am-laengeren-hebel";

// The order is editorial. Keep it independent of the map's draw order and the
// surprise picker.
const chapters = [
  {
    id: "picks",
    title: "Geheimtipps",
    order: [
      "wald-dinos",
      "hochzeitsfoto",
      "frosch-mit-vorsprung",
      "silberschwarm",
      "bienenbart",
      "glanzparade",
      "zwei-biber-ein-ast",
      "handstand",
      "hatschi",
      "gummistiefel",
      "bluetenregen",
      "fliegende-scheibe",
    ],
  },
  {
    id: "tales",
    title: "Märchenhaftes Allgäu",
    order: [
      "seegespenst",
      "flugschwein",
      "maulwurfspost",
      "zwergenstart",
      "froschkoenig",
      "schneckenrennen",
      "zauberhase",
      "dackelflug",
      "sockenkarussell",
      "entenlift",
      "huehnerzirkus",
      "sonnenblumenwunder",
      "heuballett",
      "zirkusschaf",
    ],
  },
  {
    id: "play",
    title: "Spiel und Garten",
    order: [
      "gartenfest",
      "gartendrachen",
      "gartenmusik",
      "hundetrick",
      "gartentischtennis",
      "seifenblasen",
      "doppelpass",
      "seilspringen",
      "apfelernte",
      "schafweide",
      "gartenatelier",
      "blumendusche",
      "kaffeepause-am-see",
    ],
  },
  {
    id: "traffic",
    title: "Unterwegs",
    order: [
      "besuch-beim-gartenfest",
      "einkauf-im-viertel",
      "grosse-landpartie",
      "kleine-feierabendrunde",
      "einkauf-feneberg",
      "einkauf-edeka",
      "einkauf-netto",
      "einkauf-aldi",
      "bahnuebergang",
      "graugaense",
    ],
  },
] as const;

export function hiddenChapters(activities: MapActivity[]) {
  const hidden = new Map(
    activities.filter(({ ambient, minor }) => ambient && !minor).map((entry) => [entry.id, entry]),
  );
  const result = chapters.map(({ id, title, order }) => {
    const scenes: MapActivity[] = [];
    for (const key of order) {
      const scene = hidden.get(key);
      if (!scene) continue;
      hidden.delete(key);
      scenes.push(scene);
    }
    return { id, title, scenes };
  });
  // New registrations remain discoverable until they have an editorial position.
  result.find((chapter) => chapter.id === "play")?.scenes.push(...hidden.values());
  return result;
}
