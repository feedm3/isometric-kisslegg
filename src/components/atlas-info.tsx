import { Layers2, X } from "lucide-react";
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
        und Fahrzeuge sind illustriert. Neuere Gebäude ergänzen wir aus amtlichen Grundrissen mit
        geschätzter Höhe und vereinfachter Dachform.
      </p>
      <p>
        Entwickelt von <a href="https://www.dietenberger.me/">Fabian Dietenberger</a>.
      </p>
      <h3>Kartennachweise</h3>
      <p>
        Datenquelle: <a href="https://www.lgl-bw.de/">LGL Baden-Württemberg</a>, ALKIS-Hausumringe,
        digitale Orthophotos (DOP20), LoD2, DGM1 und nDOM1,{" "}
        <a href="https://www.govdata.de/dl-de/by-2-0">dl-de/by-2-0</a> (verändert). Straßen,
        Gewässer und Flächennutzung ©{" "}
        <a href="https://www.openstreetmap.org/copyright">OpenStreetMap-Mitwirkende, ODbL</a>.
      </p>
      <button type="button" className="done" onClick={() => dialogRef.current?.close()}>
        Schließen
      </button>
    </dialog>
  );
}
