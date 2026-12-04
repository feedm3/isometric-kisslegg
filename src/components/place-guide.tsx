import {
  ArrowLeft,
  ArrowUpRight,
  ChevronRight,
  LocateFixed,
  MapPin,
  Pause,
  Plane,
  TrainFront,
} from "lucide-react";
import { useEffect, useRef } from "react";
import type { MapActivity } from "../lib/map-activities";
import { mapAsset } from "../lib/map-asset";
import type { Tracking } from "../lib/map-follow";
import { type PlaceId, places, type Section } from "../lib/places";

type GuideProps = {
  activities: MapActivity[];
  watched: string | null;
  tracking: Tracking;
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
        <GuideThumbnail id={activity.id} />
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

function SceneGuide({ activities, ...actions }: SceneProps & { activities: MapActivity[] }) {
  return (
    <>
      <ul className="scene-list" aria-label="Szenen">
        {groups.map(({ id, name, Icon }) => {
          const members = activities.filter((activity) => activity.group === id);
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
        {activities
          .filter((activity) => !activity.group)
          .map((activity) => (
            <SceneRow key={activity.id} activity={activity} {...actions} />
          ))}
      </ul>
      {activities.length > 0 && (
        <p className="scene-hint">
          Mit etwas Glück entdeckst du beim Erkunden noch weitere kleine Szenen. Manche Autos kannst
          du antippen und auf ihrer Fahrt begleiten.
        </p>
      )}
    </>
  );
}

export function PlaceGuide({
  section,
  selected,
  pick,
  browse,
  activities,
  watched,
  tracking,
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
    <section className="place-index" ref={index}>
      <fieldset className="sections" aria-label="Kategorie">
        <button type="button" aria-pressed={section === "scenes"} onClick={() => browse("scenes")}>
          Szenen
        </button>
        <button
          id="places-filter"
          type="button"
          aria-pressed={section === "landmark"}
          onClick={() => browse("landmark")}
        >
          Orte
        </button>
      </fieldset>
      {section === "scenes" ? (
        <SceneGuide
          activities={activities.filter((activity) => activity.section !== "landmark")}
          watched={watched}
          tracking={tracking}
          watch={watch}
        />
      ) : (
        <ul aria-label="Orte">
          {activities
            .filter((activity) => activity.section === "landmark")
            .map((activity) => (
              <SceneRow
                key={activity.id}
                activity={activity}
                watched={watched}
                watch={watch}
                tracking={tracking}
              />
            ))}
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
