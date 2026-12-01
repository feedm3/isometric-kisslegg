import { X } from "lucide-react";
import type { RefObject } from "react";

export function AtlasInfo({ dialogRef }: { dialogRef: RefObject<HTMLDialogElement | null> }) {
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
        Erkunde Kißlegg, Zaisenhofen und die Weiler rund um den Ort aus der Vogelperspektive. Im
        illustrierten Ortsatlas von <a href="https://www.dietenberger.me/">Fabian Dietenberger</a>{" "}
        kannst du beim Parkfest im Schlosspark vorbeischauen oder die Züge am Bahnhof beobachten.
      </p>
      <p>
        In unserer <a href="https://www.kisslegg.app/">Kißlegg App</a> findest du Veranstaltungen,
        Restaurants und Neuigkeiten aus dem Ort.
      </p>
      <section className="map-feedback">
        <h3>Was fehlt auf der Karte?</h3>
        <p>
          Kennst du einen besonderen Ort oder hast du eine Idee für eine neue Szene? Schreib mir an{" "}
          <a href="mailto:fabian@dietenberger.me?subject=Idee%20f%C3%BCr%20den%20Ortsatlas%20Ki%C3%9Flegg">
            fabian@dietenberger.me
          </a>
          .
        </p>
      </section>
      <h3 className="credits-heading">Kartennachweise</h3>
      <ul className="map-credits">
        <li>
          <strong>Luftbilder und Vermessungsdaten</strong>
          <div>
            Datenquelle: LGL, <a href="https://www.lgl-bw.de/">www.lgl-bw.de</a> ·{" "}
            <a href="https://www.govdata.de/dl-de/by-2-0">dl-de/by-2-0</a> (verändert)
          </div>
          <a href="https://opengeodata.lgl-bw.de/">
            ALKIS-Hausumringe, LoD2, DGM1, nDOM1 und DOP20
          </a>
        </li>
        <li>
          <strong>Straßen, Wege, Bahn, Gewässer, Flächen und Orte</strong>
          <div>
            © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap-Mitwirkende</a> ·{" "}
            <a href="https://opendatacommons.org/licenses/odbl/1-0/">ODbL 1.0</a>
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
      </ul>
      <button type="button" className="done" onClick={() => dialogRef.current?.close()}>
        Schließen
      </button>
    </dialog>
  );
}
