import {
  ArrowLeft,
  ArrowUpRight,
  ChevronRight,
  LocateFixed,
  MapPin,
  Pause,
  Plane,
  Search,
  Sparkles,
  TrainFront,
} from "lucide-react";
import { useEffect, useRef, useState } from "react";
import type { MapActivity } from "../lib/map-activities";
import { mapAsset } from "../lib/map-asset";
import type { Tracking } from "../lib/map-follow";
import { type PlaceId, places } from "../lib/places";

type GuideProps = {
  activities: MapActivity[];
  unlocked: boolean;
  watched: string | null;
  tracking: Tracking;
  watch: (activity: MapActivity) => void;
  selected: PlaceId | null;
  showScenes: () => void;
};
function GuideThumbnail({ id }: { id: string }) {
  const preview = (density: number) => mapAsset(`guide/${id}-${density}.webp`);
  return (
    <picture>
      <source srcSet={[1, 2, 3].map((density) => `${preview(density)} ${density}x`).join(", ")} />
      <img loading="lazy" decoding="async" src={preview(1)} alt="" width={68} height={48} />
    </picture>
  );
}

type SceneProps = Pick<GuideProps, "watched" | "watch" | "tracking">;

function SceneRow({
  activity,
  watched,
  tracking,
  watch,
  compact,
}: SceneProps & {
  activity: MapActivity;
  compact?: boolean;
}) {
  const following = !!activity.pointAt && watched === activity.id && !!tracking;
  const active = activity.pointAt ? following : watched === activity.id;
  const ActionIcon = following ? Pause : activity.pointAt ? LocateFixed : MapPin;
  const action = activity.pointAt ? "Folgen" : "Zum Ort";
  return (
    <li>
      <button
        type="button"
        className="place-row scene-row"
        aria-current={active ? "location" : undefined}
        aria-pressed={activity.pointAt ? following : undefined}
        aria-description={activity.pointAt ? activity.location : undefined}
        title={following ? "Verfolgung beenden" : undefined}
        onClick={() => watch(activity)}
      >
        <GuideThumbnail id={activity.thumbnail ?? activity.id} />
        <span>
          <strong>{activity.title}</strong>
          {!compact && activity.location !== activity.title && <small>{activity.location}</small>}
        </span>
        <span className="scene-action">
          <ActionIcon size={15} aria-hidden="true" />
          {following ? (tracking === "waiting" ? "Wartet" : "Stopp") : action}
        </span>
      </button>
    </li>
  );
}

const groups = [
  { id: "rail", name: "Bahnhof Kißlegg", Icon: TrainFront },
  { id: "flight", name: "Segelflug Wallmusried", Icon: Plane },
] as const;

function SceneGuide({
  activities,
  unlocked,
  ...actions
}: SceneProps & Pick<GuideProps, "activities" | "unlocked">) {
  const [query, setQuery] = useState("");
  const term = query.trim().toLowerCase().replaceAll("ß", "ss");
  const matches = activities.filter(
    (activity) =>
      (unlocked || !activity.ambient) &&
      (!term ||
        `${activity.title} ${activity.location}`
          .toLowerCase()
          .replaceAll("ß", "ss")
          .includes(term)),
  );
  const secrets = matches.filter((a) => a.ambient && !a.group);
  const residents = matches
    .filter((a) => a.group === "residents")
    .sort((a, b) => a.location.localeCompare(b.location, "de"));
  function row(activity: MapActivity) {
    return <SceneRow key={activity.id} activity={activity} {...actions} />;
  }
  return (
    <>
      {unlocked && (
        <div className="scene-search">
          <Search size={16} aria-hidden="true" />
          <input
            type="search"
            aria-label="Szene oder Ort suchen"
            placeholder="Szene oder Ort"
            value={query}
            onChange={(event) => {
              setQuery(event.target.value);
              event.target.closest("aside")?.scrollTo(0, 0);
            }}
          />
          <output aria-label="Treffer">{matches.length}</output>
        </div>
      )}
      {unlocked && !matches.length && (
        <p>Keine Szene gefunden. Versuch einen anderen Ort oder Suchbegriff.</p>
      )}
      <ul className="scene-list" aria-label="Szenen">
        {secrets.length > 0 && (
          <li className="scene-section">
            <h2 className="group-heading">
              <Sparkles size={16} aria-hidden="true" />
              Geheimtipps
            </h2>
            <ul aria-label="Geheimtipps">{secrets.map(row)}</ul>
          </li>
        )}
        {groups.map(({ id, name, Icon }) => {
          const members = matches.filter((activity) => activity.group === id);
          if (!members.length) return null;
          return (
            <li key={id} className={`scene-group group-${id}`}>
              <h2 className="group-heading">
                <Icon size={16} aria-hidden="true" />
                {name}
              </h2>
              <ul aria-label={name}>
                {members.map((activity) => (
                  <SceneRow key={activity.id} activity={activity} compact {...actions} />
                ))}
              </ul>
            </li>
          );
        })}
        {matches.filter((activity) => !activity.group && !activity.ambient).map(row)}
        {residents.length > 0 && (
          <li className="scene-section">
            <h2 className="group-heading">
              <MapPin size={16} aria-hidden="true" />
              Menschen und Tiere
            </h2>
            <ul aria-label="Menschen und Tiere">{residents.map(row)}</ul>
          </li>
        )}
      </ul>
      {!unlocked && activities.length > 0 && (
        <p className="scene-hint">
          Schau beim Heranzoomen auch in die Gärten, auf die Wiesen und ans Wasser. Tippe auf
          Menschen, Tiere oder Fahrzeuge, um ihnen zu folgen. Der Würfel oben führt dich auch zu
          versteckten Szenen.
        </p>
      )}
    </>
  );
}

export function PlaceGuide({
  selected,
  showScenes,
  activities,
  unlocked,
  watched,
  tracking,
  watch,
}: GuideProps) {
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    if (selected) heading.current?.focus({ preventScroll: true });
  }, [selected]);
  const place = places.find((p) => p.id === selected);
  const party = activities.find((activity) => activity.id === "parkfest");
  if (place)
    return (
      <section className="place-detail" key={place.id}>
        <button type="button" className="back" onClick={showScenes}>
          <ArrowLeft size={16} />
          Zu den Szenen
        </button>
        {/* biome-ignore lint/performance/noImgElement: This thumbnail is generated at its display size for the static export. */}
        <img
          decoding="async"
          src={mapAsset(`${place.id}.webp`)}
          width={340}
          height={240}
          alt={`Kartenausschnitt mit ${place.name}`}
        />
        <p className="category">{place.kind}</p>
        <h2 ref={heading} tabIndex={-1}>
          {place.name}
        </h2>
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
    <section className="place-index">
      <SceneGuide
        unlocked={unlocked}
        activities={activities}
        watched={watched}
        tracking={tracking}
        watch={watch}
      />
    </section>
  );
}
