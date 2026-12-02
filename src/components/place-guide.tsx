import { ArrowLeft, ArrowUpRight, ChevronRight, Clapperboard, Eye, Landmark } from "lucide-react";
import Image from "next/image";
import { useEffect, useRef } from "react";
import type { MapActivity } from "../lib/map-activities";
import { mapAsset } from "../lib/map-asset";
import { type PlaceId, places, type Section } from "../lib/places";

type GuideProps = {
  activities: MapActivity[];
  watched: string | null;
  watch: (activity: MapActivity) => void;
  section: Section;
  selected: PlaceId | null;
  pick: (id: PlaceId) => void;
  browse: (section: Section) => void;
};
function GuideThumbnail({ id }: { id: string }) {
  const preview = (density: number) => mapAsset(`guide/${id}-${density}.webp`);
  return (
    <picture>
      <source srcSet={[1, 2, 3].map((density) => `${preview(density)} ${density}x`).join(", ")} />
      <Image unoptimized src={preview(1)} alt="" width={68} height={48} />
    </picture>
  );
}

export function PlaceGuide({
  section,
  selected,
  pick,
  browse,
  activities,
  watched,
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
            returnTo.current =
              place.listed === false ? "#places-filter" : `[data-place="${place.id}"]`;
            browse(section);
          }}
        >
          <ArrowLeft size={16} />
          Alle Orte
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
        <p>{place.note}</p>
        <a href={place.url} target="_blank" rel="noreferrer">
          {place.url.startsWith("https://www.kisslegg.de/")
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
      <fieldset className="sections" aria-label="Ortsverzeichnis">
        <button type="button" aria-pressed={section === "scenes"} onClick={() => browse("scenes")}>
          <Clapperboard size={15} /> Szenen
        </button>
        <button
          id="places-filter"
          type="button"
          aria-pressed={section === "landmark"}
          onClick={() => browse("landmark")}
        >
          <Landmark size={15} /> Orte
        </button>
      </fieldset>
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
                <GuideThumbnail id={activity.id} />
                <span>
                  <strong>{activity.title}</strong>
                  <small>{activity.location}</small>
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
        <ul aria-label="Orte">
          {places
            .filter((p) => p.listed !== false)
            .map((p) => (
              <li key={p.id}>
                <button
                  type="button"
                  className="place-row"
                  data-place={p.id}
                  onClick={() => pick(p.id)}
                >
                  <GuideThumbnail id={p.id} />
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
