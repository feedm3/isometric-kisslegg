import { ArrowLeft, ArrowUpRight, ChevronRight, Dices, Landmark, Utensils } from "lucide-react";
import Image from "next/image";
import { useEffect, useRef } from "react";
import { type PlaceId, places, type Section, stories } from "../lib/places";

type GuideProps = {
  mapLoading: boolean;
  village: string;
  showParty: () => void;
  changeVillage: (name: string) => void;
  section: Section;
  selected: PlaceId | null;
  pick: (id: PlaceId) => void;
  browse: (section: Section) => void;
};
export function PlaceGuide({
  mapLoading,
  section,
  selected,
  pick,
  browse,
  village,
  changeVillage,
  showParty,
}: GuideProps) {
  const deck = useRef<PlaceId[]>([]);
  const heading = useRef<HTMLHeadingElement>(null);
  const index = useRef<HTMLElement>(null);
  const returnTo = useRef<string | null>(null);
  useEffect(() => {
    if (selected) heading.current?.focus({ preventScroll: true });
    else if (returnTo.current) {
      index.current?.querySelector<HTMLButtonElement>(returnTo.current)?.focus();
      returnTo.current = null;
    }
  }, [selected]);
  function draw() {
    if (!deck.current.length) {
      const ids = stories.map((p) => p.id);
      for (let i = ids.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));
        [ids[i], ids[j]] = [ids[j], ids[i]];
      }
      if (ids.at(-1) === selected) ids.reverse();
      deck.current = ids;
    }
    const next = deck.current.pop();
    if (next) pick(next);
  }
  const place = places.find((p) => p.id === selected);
  if (place)
    return (
      <section className="place-detail" key={place.id}>
        <button
          type="button"
          className="back"
          onClick={() => {
            returnTo.current = place.group === "story" ? ".surprise" : `[data-place="${place.id}"]`;
            browse(section);
          }}
        >
          <ArrowLeft size={16} />
          {section === "food" ? "Alle Lokale" : "Alle Orte"}
        </button>
        <Image
          unoptimized
          src={`/map/${place.id}.webp`}
          width={340}
          height={240}
          alt={`Kartenausschnitt mit ${place.name}`}
        />
        <p className="category">{place.kind}</p>
        <h1 ref={heading} tabIndex={-1}>
          {place.name}
        </h1>
        <p>{place.note || place.address}</p>
        <a href={place.url} target="_blank" rel="noreferrer">
          {place.group === "food"
            ? "Öffnungszeiten in der Kißlegg App"
            : place.url.startsWith("https://www.kisslegg.de/")
              ? "Bei der Gemeinde weiterlesen"
              : "Zur Geschichte des Ortes"}
          <ArrowUpRight size={15} />
        </a>
        {(place.id === "palace" || place.id === "park") && (
          <button type="button" className="surprise" onClick={showParty}>
            <span>Zum Parkfest</span>
            <ChevronRight size={16} />
          </button>
        )}
        {place.group === "story" && (
          <button type="button" className="surprise" onClick={draw}>
            <Dices size={17} /> Nächstes Fundstück
          </button>
        )}
      </section>
    );
  return (
    <section className="place-index" ref={index}>
      <h1>Orte entdecken</h1>
      <fieldset className="sections" aria-label="Orte auswählen">
        <button
          type="button"
          aria-pressed={section === "landmark"}
          onClick={() => browse("landmark")}
        >
          <Landmark size={15} /> Sehenswertes
        </button>
        <button type="button" aria-pressed={section === "food"} onClick={() => browse("food")}>
          <Utensils size={15} /> Einkehren
        </button>
      </fieldset>
      {section === "landmark" && (
        <button type="button" className="surprise" onClick={draw}>
          <Dices size={18} />
          <span>Ein Fundstück ziehen</span>
          <ChevronRight size={15} />
        </button>
      )}
      {section === "food" && (
        <div className="village-choice">
          <label htmlFor="food-village">Ort</label>
          <select
            id="food-village"
            disabled={mapLoading}
            value={village}
            onChange={(e) => changeVillage(e.target.value)}
          >
            {Array.from(new Set(places.filter((p) => p.group === "food").map((p) => p.village)))
              .sort((a, b) => (a ?? "").localeCompare(b ?? "", "de"))
              .map((name) => (
                <option key={name}>{name}</option>
              ))}
          </select>
        </div>
      )}
      <ul>
        {places
          .filter((p) => p.group === section && (section !== "food" || p.village === village))
          .map((p) => (
            <li key={p.id}>
              <button
                type="button"
                className="place-row"
                data-place={p.id}
                onClick={() => pick(p.id)}
              >
                {section === "landmark" && (
                  <Image unoptimized src={`/map/${p.id}.webp`} alt="" width={72} height={56} />
                )}
                <span>
                  <strong>{p.name}</strong>
                  <small>{p.kind}</small>
                </span>
                <ChevronRight size={16} />
              </button>
            </li>
          ))}
      </ul>
    </section>
  );
}
