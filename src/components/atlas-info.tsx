import { ArrowUpRight, ChevronDown, CodeXml, X } from "lucide-react";
import type { RefObject } from "react";

export function AtlasInfo({
  dialogRef,
  version,
}: {
  dialogRef: RefObject<HTMLDialogElement | null>;
  version: string;
}) {
  return (
    <dialog ref={dialogRef} className="info-dialog" aria-labelledby="info-title">
      <div className="dialog-heading">
        <h2 id="info-title">Über die Karte</h2>
        <button
          type="button"
          aria-label="Karteninfo schließen"
          onClick={() => dialogRef.current?.close()}
        >
          <X />
        </button>
      </div>
      <p>
        Hier kannst du Kißlegg im Allgäu im Kleinformat entdecken. Schau dich in Ruhe um, folge den
        Zügen oder beobachte das Treiben im Schlosspark. Vielleicht entdeckst du sogar etwas
        Unerwartetes.
        <small className="map-author">
          Aus Freude an Kißlegg gestaltet von{" "}
          <a href="https://www.dietenberger.me/">Fabian Dietenberger</a>.
        </small>
      </p>
      <a className="town-app" href="https://www.kisslegg.app/">
        <span>
          <strong>Zur Kißlegg-App</strong>
          Veranstaltungen, Restaurants und Neuigkeiten aus dem Ort
        </span>
        <ArrowUpRight size={22} aria-hidden="true" />
      </a>
      <section className="map-feedback">
        <h3>Ideen und Feedback</h3>
        <p>
          Was gefällt dir, was fehlt dir auf der Karte? Schreib mir an{" "}
          <a href="mailto:fabian@dietenberger.me?subject=Feedback%20zum%20Ortsatlas%20Ki%C3%9Flegg">
            fabian@dietenberger.me
          </a>
          .
        </p>
      </section>
      <details className="credits">
        <summary>
          Kartennachweise
          <ChevronDown className="credits-chevron" size={18} aria-hidden="true" />
        </summary>
        <MapCredits />
      </details>
      <footer className="info-footer">
        <div className="atlas-project">
          <a href="https://github.com/feedm3/isometric-kisslegg">
            <CodeXml size={16} aria-hidden="true" />
            Quellcode auf GitHub
          </a>
          <small className="atlas-version">Version {version}</small>
        </div>
        <button type="button" className="done" onClick={() => dialogRef.current?.close()}>
          Schließen
        </button>
      </footer>
    </dialog>
  );
}

export function MapCredits() {
  return (
    <ul className="map-credits">
      <li>
        <strong>Luftbilder und Vermessungsdaten</strong>
        <div>
          Datenquelle: LGL-BW (2026), <a href="https://www.lgl-bw.de/">www.lgl-bw.de</a> ·{" "}
          <a href="https://www.govdata.de/dl-de/by-2-0">dl-de/by-2-0</a> (verändert)
        </div>
        <a href="https://opengeodata.lgl-bw.de/">
          ALKIS-Hausumringe, LoD2, DGM1, DGM025, nDOM1 und DOP20
        </a>
        <div>
          <a href="https://www.lgl-bw.de/Produkte/Landschaftsmodelle/Basis-DLM/index.html">
            ATKIS Basis-DLM
          </a>{" "}
          für Schilfgürtel und Gewässerläufe. Die Wasserfarben zeigen die Nähe zum Ufer, keine
          gemessenen Tiefen. Das Landesmodell liefert Dachformen und Gebäudenutzung. Fenster, Türen
          und Farben sind illustriert.
        </div>
      </li>
      <li>
        <strong>Wiesen und Äcker</strong>
        <div>
          <a href="https://metadaten.geoportal-bw.de/geonetwork/srv/api/records/7c1ae842-c92a-45d3-8fee-6bf6c7d58485">
            FIONA-Flächen von 2022
          </a>{" "}
          mit Luftbildern abgeglichen. Datengrundlage: MLR (2026),{" "}
          <a href="https://www.govdata.de/dl-de/by-2-0">
            Datenlizenz Deutschland – Namensnennung – Version 2.0
          </a>
          , <a href="https://mlr.baden-wuerttemberg.de">mlr.baden-wuerttemberg.de</a> (verändert)
        </div>
      </li>
      <li>
        <strong>Straßen, Wege, Bahn, Gewässer, Flächen und Orte</strong>
        <div>
          © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap-Mitwirkende</a> ·{" "}
          <a href="https://opendatacommons.org/licenses/odbl/1-0/">ODbL 1.0</a>
        </div>
      </li>
      <li>
        <strong>Baumkronen und Einzelbäume</strong>
        <div>
          <a href="https://doi.org/10.11588/DATA/MKZPUY">Grinblat et al., HeiGIT (2026)</a> ·{" "}
          <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a> (verändert)
        </div>
        <div>
          Ergänzt mit LGL, OpenStreetMap und Naturdenkmalen. Grundlage: Daten aus dem{" "}
          <a href="https://www.lubw.baden-wuerttemberg.de/umweltinformationssystem">
            Umweltinformationssystem (UIS)
          </a>{" "}
          der LUBW Landesanstalt für Umwelt Baden-Württemberg.
        </div>
      </li>
      <li>
        <strong>Straßenklassifizierung</strong>
        <div>
          Straßendaten:{" "}
          <a href="https://mobidata-bw.de/dataset/strassennetz-netzknoten-baden-wuerttemberg">
            Straßeninformationsbank Baden-Württemberg
          </a>{" "}
          · <a href="https://www.govdata.de/dl-de/by-2-0">dl-de/by-2-0</a> (verändert)
        </div>
      </li>
      <li>
        <strong>Verkehrsaufkommen</strong>
        <div>
          Verkehrsministerium Baden-Württemberg ·{" "}
          <a href="https://mobidata-bw.de/dataset/endergebnisse_strassenverkehrszaehlung">
            Straßenverkehrszählung 2024
          </a>{" "}
          · <a href="https://www.govdata.de/dl-de/by-2-0">dl-de/by-2-0</a> (verändert)
        </div>
        <div>
          Die Zählwerte bestimmen, wie stark die Hauptstraßen im Verhältnis zueinander befahren
          sind. Die Karte zeigt eine belebte Tageszeit. Fahrten von und zu Wohnhäusern sind
          beispielhaft.
        </div>
      </li>
    </ul>
  );
}
