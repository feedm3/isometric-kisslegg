import { Check, Layers2, X } from "lucide-react";
import type { RefObject } from "react";

export function AtlasInfo({ dialogRef }: { dialogRef: RefObject<HTMLDialogElement | null> }) {
  return (
    <dialog ref={dialogRef} className="info-dialog" aria-labelledby="info-title">
      <div className="dialog-heading">
        <Layers2 size={26} />
        <button
          type="button"
          aria-label="Karteninfo schließen"
          onClick={() => dialogRef.current?.close()}
        >
          <X />
        </button>
      </div>
      <h2 id="info-title">Über die Karte</h2>
      <p>
        Der Ortsatlas reicht von Immenried bis Dürren. Mit „Region“ erreichst du die Dörfer und ihre
        Lokale. Gebäude und Gelände stammen aus der Landesvermessung. Farben, Fassaden, Baumkronen
        und Fahrzeuge sind illustriert.
      </p>
      <h3>Bedienung</h3>
      <p>
        Verschieben mit Maus, Finger oder Pfeiltasten. Zoomen mit Mausrad, zwei Fingern oder den
        Zoomtasten.
      </p>
      <h3>Kartennachweise</h3>
      <p>
        Datenquelle: <a href="https://www.lgl-bw.de/">LGL Baden-Württemberg</a>, LoD2, DGM1 und
        nDOM1, <a href="https://www.govdata.de/dl-de/by-2-0">dl-de/by-2-0</a> (verändert). Straßen,
        Gewässer und Flächennutzung ©{" "}
        <a href="https://www.openstreetmap.org/copyright">OpenStreetMap-Mitwirkende, ODbL</a>.
      </p>
      <button type="button" className="done" onClick={() => dialogRef.current?.close()}>
        <Check size={16} />
        Zur Karte
      </button>
    </dialog>
  );
}
