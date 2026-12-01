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
        Lokale. Gebäude und Gelände stammen aus der Landesvermessung. Farben, Fassaden und
        Baumkronen sind illustriert. Die Menschen und Fahrzeuge auf den kartierten Wegen sind
        erfunden. Das Parkfest und die spielenden Kinder auf dem Schulhof sind frei gestaltet. Die
        Gehwegbreiten sind geschätzt. Anzahl und Tempo der Figuren sind frei gewählt. Neuere Gebäude
        ergänzen wir aus amtlichen Grundrissen mit geschätzter Höhe und vereinfachter Dachform.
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
        <a href="https://www.openstreetmap.org/copyright">OpenStreetMap-Mitwirkende, ODbL</a>.{" "}
        Straßendaten:{" "}
        <a href="https://mobidata-bw.de/dataset/strassennetz-netzknoten-baden-wuerttemberg">
          Straßeninformationsbank Baden-Württemberg
        </a>{" "}
        (verändert, <a href="https://www.govdata.de/dl-de/by-2-0">dl-de/by-2-0</a>). Die weißen
        Mittelstriche kennzeichnen klassifizierte Straßen im Atlas.
      </p>
      <button type="button" className="done" onClick={() => dialogRef.current?.close()}>
        Schließen
      </button>
    </dialog>
  );
}
