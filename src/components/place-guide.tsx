import { ArrowLeft, ArrowUpRight, ChevronRight, Eye, Landmark, Utensils } from "lucide-react";
import Image from "next/image";
import { useEffect, useRef } from "react";
import type { MapActivity } from "../lib/map-activities";
import { mapAsset } from "../lib/map-asset";
import { type PlaceId, places, type Section } from "../lib/places";

type GuideProps = {
  mapLoading: boolean;
  village: string;
  activities: MapActivity[];
  watched: string | null;
  subject?: string;
  watch: (activity: MapActivity) => void;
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
  activities,
  watched,
  subject,
  watch,
}: GuideProps) {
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
  const place = places.find((p) => p.id === selected);
  const party = activities.find((activity) => activity.id === "parkfest");
  if (place)
    return (
      <section className="place-detail" key={place.id}>
        <button
          type="button"
          className="back"
          onClick={() => {
            returnTo.current = `[data-place="${place.id}"]`;
            browse(section);
          }}
        >
          <ArrowLeft size={16} />
          {section === "food" ? "Alle Lokale" : "Alle Orte"}
        </button>
        <Image
          unoptimized
          src={mapAsset(`${place.id}.webp`)}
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
        {party && (place.id === "palace" || place.id === "park") && (
          <button type="button" className="related-scene" onClick={() => watch(party)}>
            <span>Zum Parkfest</span>
            <ChevronRight size={16} />
          </button>
        )}
      </section>
    );
  return (
    <section className="place-index" ref={index}>
      <h1>Orte entdecken</h1>
      <fieldset className="sections" aria-label="Orte auswählen">
        <button type="button" aria-pressed={section !== "food"} onClick={() => browse("landmark")}>
          <Landmark size={15} /> Sehenswertes
        </button>
        <button type="button" aria-pressed={section === "food"} onClick={() => browse("food")}>
          <Utensils size={15} /> Einkehren
        </button>
      </fieldset>
      {section !== "food" && (
        <fieldset className="discovery-filter" aria-label="Sehenswertes durchstöbern">
          <button
            type="button"
            aria-pressed={section === "landmark"}
            onClick={() => browse("landmark")}
          >
            Orte
          </button>
          <button
            type="button"
            disabled={!activities.length}
            aria-pressed={section === "scenes"}
            onClick={() => browse("scenes")}
          >
            Szenen
          </button>
        </fieldset>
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
      {section === "scenes" ? (
        <ul aria-label="Szenen">
          {activities.map((activity) => (
            <li key={activity.id}>
              <button
                type="button"
                className="place-row scene-row"
                aria-current={watched === activity.id ? "location" : undefined}
                onClick={() => watch(activity)}
              >
                <span className="scene-symbol">
                  <activity.icon size={21} strokeWidth={1.6} />
                </span>
                <span>
                  <strong>{activity.title}</strong>
                  <small>
                    {activity.location}
                    {activity.subjects && watched === activity.id && subject && ` · ${subject}`}
                  </small>
                </span>
                {watched === activity.id ? (
                  <Eye size={16} aria-label="Ausgewählte Szene" />
                ) : (
                  <ChevronRight size={16} />
                )}
              </button>
            </li>
          ))}
        </ul>
      ) : (
        <ul>
          {places
            .filter((p) =>
              section === "food"
                ? p.group === "food" && p.village === village
                : p.group === "landmark" || p.group === "story",
            )
            .map((p) => (
              <li key={p.id}>
                <button
                  type="button"
                  className="place-row"
                  data-place={p.id}
                  onClick={() => pick(p.id)}
                >
                  {section === "landmark" && (
                    <Image
                      unoptimized
                      src={mapAsset(`${p.id}.webp`)}
                      alt=""
                      width={72}
                      height={56}
                    />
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
      )}
    </section>
  );
}
