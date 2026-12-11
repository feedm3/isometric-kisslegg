export const residentMinZoom = 2;

export const residentTitles = [
  "Noch eine Seite auf der Gartenbank",
  "Eine Gießkanne für die Blumen",
  "Mit dem Besen über den Hof",
  "Ein Gruß am Hochbeet",
  "Masche für Masche zum Schal",
  "Teezeit im Garten",
  "Frische Wäsche auf der Leine",
  "Nachschub am Futterhäuschen",
  "Ein Schmetterling vor der Kamera",
  "Ein Lied auf der Ukulele",
  "Eine Katze lässt sich kraulen",
  "Ein Setzling für den Sommer",
  "Der Feldhase schlägt einen Haken",
  "Zwei Falter tanzen um die Blüten",
  "Ein Pas de deux der Haubentaucher",
  "Ein Fuchs spitzt die Ohren",
  "Mit Rollkoffer und Fahrkarte am Bahnsteig",
  "Mit dem Instrumentenkoffer zur Probe",
  "Eine Zeitungspause im Garten des Seniorenzentrums",
  "Eine Plauderpause am Ulrichspark",
];

export function residentDiscovery(site: {
  id: string;
  location: string;
  point: number[];
  styleIndex: number;
}) {
  return {
    id: site.id,
    title: residentTitles[site.styleIndex],
    group: "residents" as const,
    thumbnail: `resident-${site.styleIndex}`,
    location: site.location,
    discovery: true,
    ambient: true,
    view: { point: site.point, zoom: 5.5 },
  };
}
