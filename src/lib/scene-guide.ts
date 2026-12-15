import type { MapActivity } from "./map-activities";

// The order is editorial. Keep it independent of the map's draw order and the
// surprise picker. Repeated resident motifs use the representative preview key.
const chapters = [
  {
    id: "picks",
    title: "Geheimtipps",
    order: [
      "hochzeitsfoto",
      "frosch-mit-vorsprung",
      "bienenbart",
      "glanzparade",
      "eisnase",
      "zwei-biber-ein-ast",
      "handstand",
      "hatschi",
      "endlich-da",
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
      "papierflieger",
      "seifenblasen",
      "doppelpass",
      "seilspringen",
      "apfelernte",
      "gartenatelier",
      "blumendusche",
      "kaffeepause-am-see",
      "lesestunde",
      "blumenpflege",
      "hofkehren",
    ],
  },
  {
    id: "wildlife",
    title: "Wildtiere",
    // Greylag geese, dancing grebes, hares, foxes and butterflies.
    order: ["graugaense", "resident-14", "resident-12", "resident-15", "resident-13"],
  },
  {
    id: "neighbours",
    title: "Nachbarschaft",
    order: [
      "resident-10",
      "resident-9",
      "resident-8",
      "resident-17",
      "resident-3",
      "resident-16",
      "resident-7",
      "resident-6",
      "resident-11",
      "resident-4",
      "resident-5",
      "resident-19",
      "resident-18",
      "resident-0",
      "resident-1",
      "resident-2",
    ],
  },
  {
    id: "traffic",
    title: "Unterwegs",
    order: [
      "besuch-beim-gartenfest",
      "einkauf-im-viertel",
      "grosse-landpartie",
      "einkaufsfahrt",
      "spaziergang",
      "zellersee-runde",
      "wiesengaenger",
      "parklauf",
      "lauf-zellersee",
      "lauf-ach",
      "sportplatzrunde",
      "kleine-feierabendrunde",
      "einkauf-feneberg",
      "einkauf-edeka",
      "einkauf-netto",
      "einkauf-aldi",
      "besorgung-edeka",
      "besorgung-netto",
      "besorgung-aldi",
      "kreuzung",
      "bahnuebergang",
      "zaisenhofen-verkehr",
      "venue-parking",
    ],
  },
] as const;

export function hiddenChapters(activities: MapActivity[]) {
  const motifs = new Map<string, MapActivity[]>();
  for (const activity of activities) {
    if (!activity.ambient) continue;
    const key = activity.thumbnail ?? activity.id;
    const sites = motifs.get(key) ?? [];
    sites.push(activity);
    motifs.set(key, sites);
  }

  const result = chapters.map(({ id, title, order }) => {
    const groups: MapActivity[][] = [];
    for (const key of order) {
      const sites = motifs.get(key);
      if (!sites) continue;
      motifs.delete(key);
      sites.sort((a, b) => a.location.localeCompare(b.location, "de") || a.id.localeCompare(b.id));
      groups.push(sites);
    }
    return { id, title, groups };
  });
  // New registrations remain discoverable until they have an editorial position.
  const neighbours = result.find((chapter) => chapter.id === "neighbours");
  neighbours?.groups.push(...motifs.values());
  return result;
}
