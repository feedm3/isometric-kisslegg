import {
  ArrowDown,
  ArrowLeft,
  ArrowUpRight,
  Car,
  ChevronDown,
  ChevronRight,
  Clock3,
  LocateFixed,
  MapPin,
  PartyPopper,
  Pause,
  Plane,
  Search,
  Sparkles,
  TrainFront,
  WandSparkles,
} from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { flushSync } from "react-dom";
import type { MapActivity } from "../lib/map-activities";
import { mapAsset } from "../lib/map-asset";
import type { Tracking } from "../lib/map-follow";
import { type PlaceId, places } from "../lib/places";
import { beaverInterview, hiddenChapters } from "../lib/scene-guide";
import { SafariStart } from "./safari";

type GuideProps = {
  activities: MapActivity[];
  waitingTrains: ReadonlySet<string>;
  watched: string | null;
  tracking: Tracking;
  watch: (activity: MapActivity) => void;
  selected: PlaceId | null;
  showScenes: () => void;
  startSafari?: () => void;
};

// Native lazy loading can fetch the entire guide on a fast connection.
// Share one observer per drawer and warm about two rows past either edge.
const previewObservers = new WeakMap<Element, IntersectionObserver>();

function watchPreview(img: HTMLImageElement) {
  const root = img.closest("aside");
  if (!root || typeof IntersectionObserver === "undefined") {
    img.srcset = img.dataset.preview ?? "";
    return;
  }
  let observer = previewObservers.get(root);
  if (!observer) {
    observer = new IntersectionObserver(
      (entries, current) => {
        for (const { target, isIntersecting } of entries) {
          if (!isIntersecting || !(target instanceof HTMLImageElement)) continue;
          current.unobserve(target);
          target.srcset = target.dataset.preview ?? "";
        }
      },
      { root, rootMargin: "144px 0px" },
    );
    previewObservers.set(root, observer);
  }
  observer.observe(img);
  return () => observer.unobserve(img);
}

function GuideThumbnail({ id }: { id: string }) {
  const preview = (density: number) => mapAsset(`guide/${id}-${density}.webp`);
  return (
    <picture>
      <img
        key={id}
        ref={watchPreview}
        decoding="async"
        data-preview={[1, 2, 3].map((density) => `${preview(density)} ${density}x`).join(", ")}
        alt=""
        width={68}
        height={48}
      />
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
  away,
}: SceneProps & {
  activity: MapActivity;
  compact?: boolean;
  away?: boolean;
}) {
  const following = !!activity.pointAt && watched === activity.id && !!tracking;
  const active = activity.pointAt ? following : watched === activity.id;
  const waiting = activity.group === "rail" && (following ? tracking === "waiting" : away);
  const ActionIcon = waiting ? Clock3 : following ? Pause : activity.pointAt ? LocateFixed : MapPin;
  const waitHint = waiting ? "Der Zug wendet gerade am Kartenrand." : undefined;
  const description = waitHint ? `${activity.location}. ${waitHint}` : activity.location;
  const action = activity.pointAt ? "Folgen" : "Zum Ort";
  return (
    <li>
      <button
        type="button"
        className="place-row scene-row"
        ref={active ? revealSelection : undefined}
        aria-current={active ? "location" : undefined}
        aria-pressed={activity.pointAt ? following : undefined}
        aria-description={activity.pointAt ? description : undefined}
        title={following ? "Verfolgung beenden" : waitHint}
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

const chapterIcons = {
  picks: Sparkles,
  tales: WandSparkles,
  play: PartyPopper,
  traffic: Car,
};

// Native disclosures remember manual toggles. Only open ancestors when a
// selected target appears, for example after a dice pick or a shared link.
function revealSelection(button: HTMLButtonElement | null) {
  let group = button?.closest("details");
  while (group) {
    group.open = true;
    group = group.parentElement?.closest("details");
  }
}

function SceneGuide({
  activities,
  startSafari,
  expanded,
  onExpand,
  waitingTrains,
  ...actions
}: SceneProps &
  Pick<GuideProps, "activities" | "waitingTrains" | "startSafari"> & {
    expanded: boolean;
    onExpand: (value: boolean) => void;
  }) {
  const [query, setQuery] = useState("");
  const term = query.trim().toLowerCase().replaceAll("ß", "ss");
  const chapters = useMemo(
    () => (expanded ? hiddenChapters(activities) : []),
    [activities, expanded],
  );

  const picks = useRef<HTMLDetailsElement>(null);
  const includesTerm = (text: string) => text.toLowerCase().replaceAll("ß", "ss").includes(term);
  const matches = (activity: MapActivity) =>
    includesTerm(`${activity.title} ${activity.location} ${activity.id.replaceAll("-", " ")}`);
  const listed = activities.filter((activity) => !activity.ambient && matches(activity));
  const results = chapters.map((chapter) => {
    const scenes = chapter.scenes.filter(matches);
    return { ...chapter, scenes, count: scenes.length };
  });
  const count = listed.length + results.reduce((n, section) => n + section.count, 0);

  function jumpToPicks() {
    const section = picks.current;
    if (!section) return;
    section.open = true;
    section.querySelector("summary")?.focus({ preventScroll: true });
    section.scrollIntoView({ block: "start" });
  }
  function row(activity: MapActivity) {
    return <SceneRow key={activity.id} activity={activity} {...actions} />;
  }
  return (
    <>
      {expanded && (
        <div className="scene-search">
          <Search size={16} aria-hidden="true" />
          <input
            type="search"
            aria-label="Szene suchen"
            placeholder="Szene"
            value={query}
            onChange={(event) => {
              setQuery(event.target.value);
              event.target.closest("aside")?.scrollTo(0, 0);
            }}
          />
          <output aria-label="Treffer">{count}</output>
        </div>
      )}
      {startSafari && !term && <SafariStart start={startSafari} />}
      {expanded && !term && (
        <button type="button" className="jump-picks" onClick={jumpToPicks}>
          <Sparkles size={16} aria-hidden="true" /> Zu den Geheimtipps{" "}
          <ArrowDown size={15} aria-hidden="true" />
        </button>
      )}
      {expanded && !count && <p>Keine Treffer. Versuch einen anderen Suchbegriff.</p>}
      <ul className="scene-list" aria-label="Szenen">
        {listed.filter(({ id }) => id === beaverInterview).map(row)}
        {groups.map(({ id, name, Icon }) => {
          const members = listed.filter((activity) => activity.group === id);
          if (!members.length) return null;
          return (
            <li key={id} className={`scene-group group-${id}`}>
              <h2 className="group-heading">
                <Icon size={16} aria-hidden="true" />
                {name}
              </h2>
              <ul aria-label={name}>
                {members.map((activity) => (
                  <SceneRow
                    key={activity.id}
                    activity={activity}
                    compact
                    away={waitingTrains.has(activity.id)}
                    {...actions}
                  />
                ))}
              </ul>
            </li>
          );
        })}
        {listed.filter((activity) => !activity.group && activity.id !== beaverInterview).map(row)}
        {!term && activities.length > 0 && (
          <li className="scene-hint">
            {!expanded && (
              <>
                <h3>Noch mehr entdecken?</h3>
                <p>
                  Auf der Karte verstecken sich weitere Szenen. Du kannst sie selbst suchen oder dir
                  hier anzeigen lassen.
                </p>
              </>
            )}
            <button
              type="button"
              aria-expanded={expanded}
              onClick={(event) => {
                flushSync(() => onExpand(!expanded));
                event.currentTarget.scrollIntoView({ block: "start" });
              }}
            >
              {expanded ? "Wieder verstecken" : "Versteckte Szenen anzeigen"}
            </button>
          </li>
        )}
        {results.map(({ id, title, count, scenes }) => {
          if (!count) return null;
          const Icon = chapterIcons[id];
          return (
            <li className={`scene-section chapter-${id}`} key={`${id}-${!!term}`}>
              <details ref={id === "picks" ? picks : undefined} open={id === "picks" || !!term}>
                <summary className="chapter-heading">
                  <Icon size={17} aria-hidden="true" />
                  {title}
                  <span className="chapter-count">{count}</span>
                  <ChevronDown className="chapter-chevron" size={16} aria-hidden="true" />
                </summary>
                <ul aria-label={title}>{scenes.map(row)}</ul>
              </details>
            </li>
          );
        })}
      </ul>
    </>
  );
}

const visibilityKey = "isometric-kisslegg.all-scenes";

export function PlaceGuide({
  selected,
  startSafari,
  showScenes,
  activities,
  waitingTrains,
  watched,
  tracking,
  watch,
}: GuideProps) {
  const [expanded, setExpanded] = useState(false);
  useEffect(() => {
    try {
      setExpanded(localStorage.getItem(visibilityKey) === "1");
    } catch {
      // Storage is optional. Keep the preference for this visit.
    }
  }, []);

  function changeVisibility(value: boolean) {
    setExpanded(value);
    try {
      if (value) localStorage.setItem(visibilityKey, "1");
      else localStorage.removeItem(visibilityKey);
    } catch {
      // The guide also works with blocked or full storage.
    }
  }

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
        startSafari={startSafari}
        expanded={expanded}
        onExpand={changeVisibility}
        activities={activities}
        waitingTrains={waitingTrains}
        watched={watched}
        tracking={tracking}
        watch={watch}
      />
    </section>
  );
}
